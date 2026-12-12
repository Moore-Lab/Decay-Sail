// govern.c -- y1rds front-end push-map spin governor (DRAFT, branch cgov, 2026-12-12). DECISIONS 2026-12-11.
// RCG cdsFunctionCall, inline form. Block Description:
//   inline GOVERN /opt/rtcds/userapps/mastqg/src/govern.c
// RCG #includes this file INSIDE a { } block of the model's cycle function (FunctionCall.pm frontEndCode), so:
//   - no helper functions (they would be GCC nested functions; 'static' ones do not compile); everything is in GOVERN;
//   - every macro is GOV_-prefixed and #undef'd at the end of the file;
//   - the input-count check (checkInputConnect) only counts argin[0..24]: keep <= 25 inputs (this block: 23);
//   - every argin[k]/argout[k] index is used literally; no 'v o i d' inside the function body; ends at a column-0 brace.
// Called every model cycle (FE_RATE, 2048 Hz for y1rds). Inputs arrive through a MUX, outputs leave through a DEMUX.
//
// What it does: the push-map governor of lab_utils/brake_offsets.py (choose_spin), moved into the model so the
// electrode levels are re-decided every cycle from a predicted rotor angle instead of being held for 125 ms.
// It only HOLDS/RAISES a rate the rotor already has (>= FMIN along DIR); pumping from rest and reversals stay with the
// worker2 governor. Simulation: lab_utils/rcg/test_govern.py, scan_govern.py (D, not reviewed).
//
// Inputs (MUX order; each from a cdsEpicsIn, written by lab_utils/govern_feed.py on worker2):
//   argin[0]  THETA    rotor angle at the camera frame, tracker deg, unwrapped by worker2
//   argin[1]  OMEGA    rotor velocity at that frame, deg/s (worker2's quadratic fit)
//   argin[2]  SEQ      written LAST by worker2: the checksum TFRAME + THETA + OMEGA of the sample (or a counter if
//                      TFRAME is 0). A sample is taken only when SEQ matches the three values present (to GOV_SEQ_TOL):
//                      a burst split by the 8 Hz intake, a late channel or a lost write is skipped, not mixed.
//   argin[3]  TFRAME   frame time (s) on worker2's clock, any origin but > 0 (govern_feed: s since its start + 1000);
//                      written FIRST; 0 = not sent
//   argin[4]  ENABLE   1 = drive. A 0 -> 1 edge clears a latched trip; output stays 0 until a new sample is accepted.
//   argin[5]  DIR      +1 / -1: direction to spin (increasing tracker angle = +1, as brake_offsets --dir)
//   argin[6]  FTARGET  Hz, target mean rate along DIR (must be > 0)
//   argin[7]  LEVEL    counts at full push (clamped to 0..GOV_LEVEL_CAP)
//   argin[8]  PBAND    fraction of FTARGET at which the push is full (sim: 0.12); push (V^2) ~ rate error
//   argin[9]  LEADP    s added to the prediction horizon while OMEGA > 0 (the fixed delay the block cannot see)
//   argin[10] LEADN    s added while OMEGA < 0
//   argin[11] WDOG_S   s without an accepted sample before the output ramps to 0 and latches; not > 0 = refuse to drive
//   argin[12] FMIN     Hz: below this mean rate along DIR the block outputs 0 (not latched); not > 0 = refuse to drive
//   argin[13] WCAP     deg/s: |OMEGA| above this trips and latches (live --w-cap 500); not > 0 = refuse to drive
//   argin[14] MINPUSH  fraction of the map's peak push below which no electrode is switched on (live 0.15)
//   argin[15] MAP_K0   push map, g1 normalisation: F(x) = K0 + C8 cos 8x + S8 sin 8x + C16 cos 16x + S16 sin 16x,
//   argin[16] MAP_C8     x = theta - SHIFT_q, per electrode q = A, B, C (brake_offsets.F, push)
//   argin[17] MAP_S8
//   argin[18] MAP_C16
//   argin[19] MAP_S16
//   argin[20] SHIFT_A  deg
//   argin[21] SHIFT_B  deg
//   argin[22] SHIFT_C  deg
// Outputs (DEMUX order):
//   argout[0] LVL_A    counts -> third input of the V2 sum (Sum1), before the V2 module (OFFSET, GAIN, LIMIT, SW2)
//   argout[1] LVL_B    counts -> V4 sum (Sum3)
//   argout[2] LVL_C    counts -> V3 sum (Sum2)
//   argout[3] THP      predicted angle, deg in [0, 360) (monitor)
//   argout[4] FMEAN    mean rate over the last turn along DIR, Hz (monitor)
//   argout[5] STATE    bits: 1 enabled, 2 tripped (latched), 4 watchdog, 8 speed cap / bad setting, 16 below FMIN,
//                      32 no TFRAME yet, 64 enabled but waiting for a fresh sample (monitor)
//   argout[6] GAIN     0..1 output gain after the enable/trip ramps (monitor)
//   argout[7] NACC     number of samples accepted since the model started (monitor: accept rate, loss)
//   argout[8] AGE      arrival delay of the last accepted sample above the learned floor, s (monitor: 0..0.125 expected)
// Prediction: theta_pred = THETA + OMEGA * (age + LEAD), age = frame age at arrival (from TFRAME and a learned
// worker2->model clock offset) + time since arrival. The offset is the minimum of (t_now - TFRAME) over arrivals, leaking
// upward GOV_TF_LEAK s/s to follow the front-end clock gaining ~1.23 ms/s (commutate.c, 2026-11-03).
// (A trap + own-push model and the ALPHA term were tried, 12-12: no gain in the closed-loop sim; removed to fit 25 inputs.)
// Rate: the time since the predicted angle was 360 deg behind along DIR, from a 256 Hz ring buffer, interpolated.
// Law: e = FTARGET - FMEAN. e > 0: the electrode with the most push along DIR; e < 0: the most push against the
// motion. Level = LEVEL * sqrt(min(1, |e| / (PBAND*FTARGET))), so the push (V^2) is proportional to the error.
#define GOV_LEVEL_CAP 6400.0  /* counts: hard ceiling for LVL_x (V{n}_LIMIT 12800 still applies after) */
#define GOV_TF_LEAK 2.0e-3    /* s per s: the learned clock offset creeps up to follow drift; a fresh minimum resets it */
#define GOV_TF_MAXAGE 0.25    /* s: two 8 Hz intakes; an arrival later than this above the floor restarts the offset */
#define GOV_NBUF 1024         /* ring buffer: 4 s of predicted angle at FE_RATE/8 (256 Hz) for the turn timer */
#define GOV_BUF_DIV 8
#define GOV_SEQ_TOL 1.0e-3    /* checksum match; samples differ by >= 0.02 s in TFRAME alone */
#define GOV_D2R 0.017453292519943295
void GOVERN(double *argin, int nargin, double *argout, int nargout)
{
    static double t_now = 0.0;
    static double seq_prev = -1.0e300;
    static double t_upd = 0.0;
    static double t_seq = 0.0;
    static double en_prev = 0.0;
    static int tripped = 0;
    static int trip_why = 0;
    static int fresh = 0;
    static double gain = 0.0;
    static double tf_off = 0.0;
    static int tf_init = 0;
    static double tf_last = 0.0;
    static double s_th = 0.0;
    static double s_w = 0.0;
    static double age_acc = 0.0;
    static double nacc = 0.0;
    static double buf_t[GOV_NBUF];
    static double buf_a[GOV_NBUF];
    static int nbuf = 0;
    static int ibuf = 0;
    static long ncyc = 0;
    double theta = argin[0];
    double omega = argin[1];
    double seq = argin[2];
    double tframe = argin[3];
    double enable = argin[4];
    double dir = argin[5];
    double ftarget = argin[6];
    double level = argin[7];
    double pband = argin[8];
    double leadp = argin[9];
    double leadn = argin[10];
    double wdog = argin[11];
    double fmin = argin[12];
    double wcap = argin[13];
    double minpush = argin[14];
    double k0 = argin[15];
    double c8 = argin[16];
    double s8 = argin[17];
    double c16 = argin[18];
    double s16 = argin[19];
    double sh[3];
    double raw, dt, tau, th_p, fmean, e, frac, lvl, sgn, target, step, turns, pmax, v[3], x1, x2, tc, best, r, x;
    double sn1, cs1, sn2, cs2;
    int state, j, k, n, q, bq, accept, it;
    sh[0] = argin[20];
    sh[1] = argin[21];
    sh[2] = argin[22];

    t_now += 1.0 / (double) FE_RATE;
    ncyc++;
    if (dir >= 0.0) dir = 1.0; else dir = -1.0;
    state = 0;
    // a new sample: SEQ changed and (with timestamps) matches the checksum, so all channels are from one sample
    accept = 0;
    raw = seq - (tframe + theta + omega);
    if (seq != seq_prev && (tframe <= 0.0 || (raw < GOV_SEQ_TOL && raw > -GOV_SEQ_TOL))) accept = 1;
    if (!(theta == theta) || !(omega == omega)) accept = 0;            // NaN never accepted
    if (accept) {
        seq_prev = seq;
        t_upd = t_now;
        t_seq = t_now;
        tf_last = tframe;
        s_th = theta;
        s_w = omega;
        fresh = 1;
        nacc += 1.0;
        age_acc = 0.0;
        if (tframe > 0.0) {
            raw = t_now - tframe;
            if (tf_init == 0 || raw < tf_off || raw - tf_off > GOV_TF_MAXAGE) {
                tf_off = raw;
                tf_init = 1;
            }
            age_acc = raw - tf_off;
        }
    }
    tf_off += GOV_TF_LEAK / (double) FE_RATE;
    if (enable > 0.5 && en_prev <= 0.5) {                  // ENABLE edge: clear a trip, but wait for a fresh sample
        tripped = 0;
        trip_why = 0;
        t_seq = t_now;
        fresh = 0;
    }
    en_prev = enable;
    // watchdog and settings that must be > 0 (written so that NaN fails safe)
    if (!(wdog > 0.0) || t_now - t_seq > wdog) {
        if (enable > 0.5 && tripped == 0) trip_why = 4;
        if (enable > 0.5) tripped = 1;
    }
    if (!(wcap > 0.0) || !(s_w <= wcap && s_w >= -wcap) || !(ftarget > 0.0) || !(fmin > 0.0) || !(pband > 0.0)) {
        if (enable > 0.5 && tripped == 0) trip_why = 8;
        if (enable > 0.5) tripped = 1;
    }
    // prediction horizon: frame age at arrival (from TFRAME) + time since arrival
    dt = t_now - t_upd;
    if (dt > 1.0) dt = 1.0;
    tau = dt;
    if (tf_last > 0.0 && tf_init == 1) {
        raw = t_upd - tf_last - tf_off;
        if (raw < 0.0) raw = 0.0;
        if (raw > GOV_TF_MAXAGE) raw = GOV_TF_MAXAGE;
        tau = raw + dt;
    } else {
        state |= 32;
    }
    if (s_w >= 0.0) tau += leadp; else tau += leadn;
    if (!(tau == tau)) tau = 0.0;
    th_p = s_th + s_w * tau;
    sgn = (s_w >= 0.0) ? 1.0 : -1.0;
    // ring buffer of the predicted angle (unwrapped) for the turn timer
    if (ncyc % GOV_BUF_DIV == 0) {
        buf_t[ibuf] = t_now;
        buf_a[ibuf] = th_p;
        ibuf = (ibuf + 1) % GOV_NBUF;
        if (nbuf < GOV_NBUF) nbuf++;
    }
    // mean rate over the last turn along dir: newest sample 360 deg behind, crossing interpolated
    fmean = 0.0;
    j = (ibuf - 1 + GOV_NBUF) % GOV_NBUF;
    for (n = 1; n < nbuf; n++) {
        k = (j - n + GOV_NBUF) % GOV_NBUF;
        if (dir * (th_p - buf_a[k]) >= 360.0) {
            q = (k + 1) % GOV_NBUF;
            x1 = dir * (th_p - buf_a[k]);
            x2 = dir * (th_p - buf_a[q]);
            tc = buf_t[k];
            if (x1 != x2) tc = buf_t[k] + (buf_t[q] - buf_t[k]) * (x1 - 360.0) / (x1 - x2);
            if (t_now - tc > 1.0e-3) fmean = 1.0 / (t_now - tc);
            break;
        }
    }
    // governor
    if (!(level >= 0.0)) level = 0.0;
    if (level > GOV_LEVEL_CAP) level = GOV_LEVEL_CAP;
    lvl = 0.0;
    bq = -1;
    if (!(fmean >= fmin) || !(ftarget > 0.0) || !(pband > 0.0)) {
        state |= 16;
    } else {
        e = ftarget - fmean;
        frac = (e >= 0.0 ? e : -e) / (pband * ftarget);
        if (frac > 1.0) frac = 1.0;
        r = 1.0;                                            // sqrt(frac) by Newton (no libm in the front end)
        for (it = 0; it < 30; it++) r = 0.5 * (r + frac / r);
        if (frac <= 0.0) r = 0.0;
        lvl = level * r;
        sgn = (e >= 0.0) ? dir : -sgn;          // along DIR to speed up; against the motion to slow down
        for (q = 0; q < 3; q++) {
            x = th_p - sh[q];
            sincos(8.0 * x * GOV_D2R, &sn1, &cs1);
            sn2 = 2.0 * sn1 * cs1;
            cs2 = cs1 * cs1 - sn1 * sn1;
            v[q] = sgn * (k0 + c8 * cs1 + s8 * sn1 + c16 * cs2 + s16 * sn2);
        }
        best = v[0];
        bq = 0;
        if (v[1] > best) { best = v[1]; bq = 1; }
        if (v[2] > best) { best = v[2]; bq = 2; }
        pmax = (k0 >= 0.0 ? k0 : -k0);                      // peak push: |K0| + |m=8| + |m=16|
        x = c8 * c8 + s8 * s8;
        r = 1.0 + x;
        for (it = 0; it < 30; it++) r = 0.5 * (r + x / r);
        if (x > 0.0) pmax += r;
        x = c16 * c16 + s16 * s16;
        r = 1.0 + x;
        for (it = 0; it < 30; it++) r = 0.5 * (r + x / r);
        if (x > 0.0) pmax += r;
        if (!(best > minpush * pmax)) bq = -1;
    }
    if (!(lvl >= 0.0 && lvl <= GOV_LEVEL_CAP)) lvl = 0.0;   // final guard: never NaN, never above the cap
    // output gain: ramps to 1 in 0.25 s when enabled, not tripped and fed since the enable edge, else to 0
    target = (enable > 0.5 && tripped == 0 && fresh == 1) ? 1.0 : 0.0;
    step = 4.0 / (double) FE_RATE;
    if (gain < target) { gain += step; if (gain > target) gain = target; }
    if (gain > target) { gain -= step; if (gain < target) gain = target; }
    if (enable > 0.5) state |= 1;
    if (enable > 0.5 && fresh == 0) state |= 64;
    if (tripped) state |= 2 | trip_why;
    turns = th_p / 360.0;
    if (!(turns > -1.0e15 && turns < 1.0e15)) turns = 0.0;
    turns = turns - (double) ((long) turns);
    if (turns < 0.0) turns += 1.0;
    argout[0] = (bq == 0) ? gain * lvl : 0.0;
    argout[1] = (bq == 1) ? gain * lvl : 0.0;
    argout[2] = (bq == 2) ? gain * lvl : 0.0;
    argout[3] = 360.0 * turns;
    argout[4] = fmean;
    argout[5] = (double) state;
    argout[6] = gain;
    argout[7] = nacc;
    argout[8] = age_acc;
}
#undef GOV_LEVEL_CAP
#undef GOV_TF_LEAK
#undef GOV_TF_MAXAGE
#undef GOV_NBUF
#undef GOV_BUF_DIV
#undef GOV_SEQ_TOL
#undef GOV_D2R
