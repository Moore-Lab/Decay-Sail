// govern.c -- y1rds front-end push-map spin governor (DRAFT, branch cgov, 2026-12-11). DECISIONS 2026-12-11.
// RCG cdsFunctionCall, inline form. Block Description:
//   inline GOVERN /opt/rtcds/userapps/mastqg/src/govern.c
// Called every model cycle (FE_RATE, 2048 Hz for y1rds). Inputs arrive through a MUX, outputs leave through a DEMUX,
// in the index order below. The RCG build counts argin[k]/argout[k] uses with literal indices (FunctionCall.pm),
// so every input and output index is used literally, exactly once, in order. No 'v o i d' inside the function body.
//
// What it does: the push-map governor of lab_utils/brake_offsets.py (choose_spin), moved into the model so the
// electrode levels are re-decided every cycle from a predicted rotor angle instead of being held for 125 ms.
// It only HOLDS/RAISES a rate the rotor already has (handover at >= FMIN along DIR); pumping from rest and
// reversals stay with the worker2 governor. Simulation basis: analysis/spin1hz_g0g1_20261211/README.md (D).
//
// Inputs (MUX order; each from a cdsEpicsIn, written by worker2 or set by hand):
//   argin[0]  THETA    rotor angle at the camera frame, tracker deg, unwrapped by worker2
//   argin[1]  OMEGA    rotor velocity at that frame, deg/s (worker2's quadratic fit)
//   argin[2]  ALPHA    rotor acceleration at that frame, deg/s^2
//   argin[3]  SEQ      written LAST by worker2: the checksum TFRAME + THETA + OMEGA + ALPHA of the sample (or a counter if
//                      TFRAME is 0); a new consistent sample feeds the watchdog
//   argin[4]  TFRAME   frame time (s) on worker2's clock, any origin but > 0 (govern_feed: s since its start + 1000);
//                      written FIRST by worker2; 0 = not sent.
//                      Consistency: a sample is taken only when SEQ matches the checksum of the four values present (to
//                      SEQ_TOL). A burst split by an intake, a channel landing late, or a lost write is skipped, not mixed.
//   argin[5]  ENABLE   1 = drive; a 0 -> 1 edge clears a latched trip
//   argin[6]  DIR      +1 / -1: direction to spin (increasing tracker angle = +1, as brake_offsets --dir)
//   argin[7]  FTARGET  Hz, target mean rate along DIR
//   argin[8]  LEVEL    counts at full push (clamped to 0..LEVEL_CAP)
//   argin[9]  PBAND    fraction of FTARGET at which the push is full (sim: 0.12); push (V^2) ~ rate error
//   argin[10] LEADP    s added to the prediction horizon while the predicted velocity is > 0 (per-direction timing)
//   argin[11] LEADN    s added while the predicted velocity is < 0
//   argin[12] WDOG_S   s without a new SEQ before the output ramps to 0 and latches; <= 0 = refuse to drive
//   argin[13] FMIN     Hz: below this mean rate along DIR the block outputs 0 (not latched)
//   argin[14] WCAP     deg/s: |predicted velocity| above this trips and latches (live --w-cap 500); <= 0 = refuse to drive
//   argin[15] MINPUSH  fraction of the map's peak push below which no electrode is switched on (live 0.15 in g1 units)
//   argin[16] MAP_K0   push map, g1 normalisation: F(x) = K0 + C8 cos 8x + S8 sin 8x + C16 cos 16x + S16 sin 16x,
//   argin[17] MAP_C8     x = theta - SHIFT_q, per electrode q = A, B, C (brake_offsets.F, push)
//   argin[18] MAP_S8
//   argin[19] MAP_C16
//   argin[20] MAP_S16
//   argin[21] SHIFT_A  deg
//   argin[22] SHIFT_B  deg
//   argin[23] SHIFT_C  deg
//   argin[24] MODEL_ON 1 = predict with the rotor model below; 0 = quadratic THETA + OMEGA t + ALPHA t^2/2 (fallback)
//   argin[25] KPUSH    rad/s^2 per g1 map unit at level 1600 (the block's own push, scaled (level/1600)^2); g2: 0.612 x k
//   argin[26] TRAP_C1  trap (angular acceleration of the coasting rotor), rad/s^2:
//   argin[27] TRAP_S1    a(theta) = sum_n TRAP_Cn cos(n theta) + TRAP_Sn sin(n theta), n = 1..4, theta = tracker deg
//   argin[28] TRAP_C2
//   argin[29] TRAP_S2
//   argin[30] TRAP_C3
//   argin[31] TRAP_S3
//   argin[32] TRAP_C4
//   argin[33] TRAP_S4
// Outputs (DEMUX order):
//   argout[0] LVL_A    counts -> third input of the V2 sum (Sum1), before the V2 module (OFFSET, GAIN, LIMIT, SW2)
//   argout[1] LVL_B    counts -> V4 sum (Sum3)
//   argout[2] LVL_C    counts -> V3 sum (Sum2)
//   argout[3] THP      predicted angle, deg in [0, 360) (monitor)
//   argout[4] FMEAN    mean rate over the last turn along DIR, Hz (monitor)
//   argout[5] STATE    bits: 1 enabled, 2 tripped (latched), 4 watchdog, 8 speed cap, 16 below FMIN, 32 timing init (monitor)
//   argout[6] GAIN     0..1 output gain after the enable/trip ramps (monitor)
// Prediction, MODEL_ON 0: theta_pred = THETA + OMEGA*tau + ALPHA*tau^2/2, tau = frame age + LEAD (per sign of motion).
// MODEL_ON 1: on each accepted sample the model restarts at (THETA, OMEGA) at the frame time and is integrated to now
// (steps of 1/256 s, at most MAXSTEP) with a = trap(theta) + the block's own applied push (from its history buffer);
// then it advances one step per cycle; theta_pred = model + w*LEAD + a*LEAD^2/2. ALPHA is not used (it is the noisiest).
// Frame age from TFRAME and a learned worker2->model clock offset: the minimum of (t_now - TFRAME) over arrivals,
// leaking upward TF_LEAK s/s so it follows the front-end clock gaining ~1.23 ms/s (commutate.c, 2026-11-03).
// EPICS values land on 8 Hz intakes (DECISIONS 2026-11-10), so arrivals are late by 0..125 ms above the floor.
// Rate: the time since the predicted angle was 360 deg behind along DIR, from a 256 Hz ring buffer, interpolated.
// Law: e = FTARGET - FMEAN. e > 0: the electrode with the most push along DIR; e < 0: the most push against the
// motion. Level = LEVEL * sqrt(min(1, |e| / (PBAND*FTARGET))), so the push (V^2) is proportional to the error.
#define LEVEL_CAP 6400.0  /* counts: hard ceiling for LVL_x, whatever LEVEL says (V{n}_LIMIT 12800 still applies after) */
#define TF_LEAK 2.0e-3    /* s per s: the learned clock offset creeps up to follow drift; a fresh minimum resets it */
#define TF_MAXAGE 0.25    /* s: two 8 Hz intakes; an arrival later than this above the floor restarts the offset */
#define NBUF 1024         /* ring buffer: 4 s of predicted angle at FE_RATE/8 (256 Hz) for the turn timer */
#define BUF_DIV 8
#define MAXSTEP 160        /* catch-up steps of BUF_DIV/FE_RATE s on a new sample: covers 0.6 s */
#define D2R 0.017453292519943295
#define SEQ_TOL 1.0e-3   /* checksum match tolerance; samples differ by >= 0.02 s in TFRAME alone */
static double gov_sqrt(double x)
{
    double r = 1.0;
    int k;
    if (x <= 0.0) return 0.0;
    if (x > 1.0) r = x;
    for (k = 0; k < 30; k++) r = 0.5 * (r + x / r);
    return r;
}
static double gov_push(double th_deg, double k0, double c8, double s8, double c16, double s16)
{
    double s1, c1, s2, c2;
    sincos(8.0 * th_deg * 0.017453292519943295, &s1, &c1);
    s2 = 2.0 * s1 * c1;
    c2 = c1 * c1 - s1 * s1;
    return k0 + c8 * c1 + s8 * s1 + c16 * c2 + s16 * s2;
}
static double gov_trap(double th_deg, double *tr)
{
    double s1, c1, sn, cn, t, a;
    int n;
    sincos(th_deg * D2R, &s1, &c1);
    sn = s1;
    cn = c1;
    a = 0.0;
    for (n = 0; n < 4; n++) {
        a += tr[2 * n] * cn + tr[2 * n + 1] * sn;
        t = cn * c1 - sn * s1;
        sn = sn * c1 + cn * s1;
        cn = t;
    }
    return a;
}
void GOVERN(double *argin, int nargin, double *argout, int nargout)
{
    static double t_now = 0.0;
    static double seq_prev = -1.0e300;
    static double s_th = 0.0;
    static double s_w = 0.0;
    static double s_al = 0.0;
    static double t_upd = 0.0;
    static double t_seq = 0.0;
    static double en_prev = 0.0;
    static int tripped = 0;
    static int trip_why = 0;
    static double gain = 0.0;
    static double tf_off = 0.0;
    static int tf_init = 0;
    static double tf_last = 0.0;
    static double buf_t[NBUF];
    static double buf_a[NBUF];
    static int nbuf = 0;
    static int ibuf = 0;
    static long ncyc = 0;
    static int buf_q[NBUF];
    static double buf_l[NBUF];
    static double mx = 0.0;
    static double mv = 0.0;
    static double ma = 0.0;
    static int have_m = 0;
    static int q_out = -1;
    static double l_out = 0.0;
    double theta = argin[0];
    double omega = argin[1];
    double alpha = argin[2];
    double seq = argin[3];
    double tframe = argin[4];
    double enable = argin[5];
    double dir = argin[6];
    double ftarget = argin[7];
    double level = argin[8];
    double pband = argin[9];
    double leadp = argin[10];
    double leadn = argin[11];
    double wdog = argin[12];
    double fmin = argin[13];
    double wcap = argin[14];
    double minpush = argin[15];
    double k0 = argin[16];
    double c8 = argin[17];
    double s8 = argin[18];
    double c16 = argin[19];
    double s16 = argin[20];
    double sh0 = argin[21];
    double sh1 = argin[22];
    double sh2 = argin[23];
    double model_on = argin[24];
    double kpush = argin[25];
    double tr[8];
    double raw, dt, tau, w_p, th_p, fmean, e, frac, lvl, sgn, target, step, turns, pmax, v[3], x1, x2, tc, best;
    double h, tfe, pa, mvd;
    int state, j, k, n, q, bq, accept, ns;
    tr[0] = argin[26];
    tr[1] = argin[27];
    tr[2] = argin[28];
    tr[3] = argin[29];
    tr[4] = argin[30];
    tr[5] = argin[31];
    tr[6] = argin[32];
    tr[7] = argin[33];

    t_now += 1.0 / (double) FE_RATE;
    ncyc++;
    if (dir >= 0.0) dir = 1.0; else dir = -1.0;
    // a new camera update: SEQ changed and (with timestamps) matches the checksum, so all channels are from one sample.
    // A mixed intake is skipped; the sample is taken at the intake where all channels agree.
    accept = 0;
    raw = seq - (tframe + theta + omega + alpha);
    if (seq != seq_prev && (tframe <= 0.0 || (raw < SEQ_TOL && raw > -SEQ_TOL))) accept = 1;
    if (accept) {
        seq_prev = seq;
        t_upd = t_now;
        t_seq = t_now;
        tf_last = tframe;
        s_th = theta;
        s_w = omega;
        s_al = alpha;
        if (tframe > 0.0) {
            raw = t_now - tframe;
            if (tf_init == 0 || raw < tf_off || raw - tf_off > TF_MAXAGE) {
                tf_off = raw;
                tf_init = 1;
            }
        }
    }
    tf_off += TF_LEAK / (double) FE_RATE;
    if (enable > 0.5 && en_prev <= 0.5) {
        tripped = 0;
        trip_why = 0;
        t_seq = t_now;
    }
    en_prev = enable;
    state = 0;
    if (wdog <= 0.0 || t_now - t_seq > wdog) {
        if (enable > 0.5 && tripped == 0) trip_why = 4;
        if (enable > 0.5) tripped = 1;
    }
    // age of the sample: frame age at arrival (from TFRAME) + time since arrival, or time since arrival only
    dt = t_now - t_upd;
    if (wdog > 0.0 && dt > wdog) dt = wdog;
    tau = dt;
    if (tf_last > 0.0 && tf_init == 1) {
        raw = t_upd - tf_last - tf_off;
        if (raw < 0.0) raw = 0.0;
        if (raw > TF_MAXAGE) raw = TF_MAXAGE;
        tau = raw + dt;
    } else {
        state |= 32;
    }
    // rotor model: restart at the sample's frame time and catch up to now; else one step per cycle
    if (model_on > 0.5 && accept) {
        mx = s_th;
        mv = s_w;
        ns = (int) (tau * (double) FE_RATE / (double) BUF_DIV) + 1;
        if (ns > MAXSTEP) ns = MAXSTEP;
        h = tau / (double) ns;
        tfe = t_now - tau;
        j = (ibuf - 1 + NBUF) % NBUF;
        k = j;
        for (n = 1; n < nbuf && buf_t[k] > tfe; n++) k = (j - n + NBUF) % NBUF;
        for (n = 0; n < ns; n++) {
            while (k != j && buf_t[(k + 1) % NBUF] <= tfe) k = (k + 1) % NBUF;
            pa = 0.0;
            if (nbuf > 0 && buf_l[k] > 0.0 && buf_q[k] >= 0) {
                pa = buf_l[k] / 1600.0;
                pa = kpush * pa * pa * gov_push(mx - (buf_q[k] == 0 ? sh0 : (buf_q[k] == 1 ? sh1 : sh2)), k0, c8, s8, c16, s16);
            }
            ma = (gov_trap(mx, tr) + pa) / D2R;
            mv += ma * h;
            mx += mv * h;
            tfe += h;
        }
        have_m = 1;
    } else if (model_on > 0.5 && have_m) {
        h = 1.0 / (double) FE_RATE;
        pa = 0.0;
        if (l_out > 0.0 && q_out >= 0) {
            pa = l_out / 1600.0;
            pa = kpush * pa * pa * gov_push(mx - (q_out == 0 ? sh0 : (q_out == 1 ? sh1 : sh2)), k0, c8, s8, c16, s16);
        }
        ma = (gov_trap(mx, tr) + pa) / D2R;
        mv += ma * h;
        mx += mv * h;
    }
    if (model_on <= 0.5) have_m = 0;
    if (have_m) {
        mvd = (mv >= 0.0) ? leadp : leadn;
        w_p = mv + ma * mvd;
        th_p = mx + mv * mvd + 0.5 * ma * mvd * mvd;
    } else {
        w_p = s_w + s_al * tau;
        if (w_p >= 0.0) tau += leadp; else tau += leadn;
        w_p = s_w + s_al * tau;
        th_p = s_th + s_w * tau + 0.5 * s_al * tau * tau;
    }
    sgn = (w_p >= 0.0) ? 1.0 : -1.0;
    if ((wcap <= 0.0 || w_p > wcap || w_p < -wcap) && enable > 0.5) {      // WCAP <= 0: refuse to drive
        if (tripped == 0) trip_why = 8;
        tripped = 1;
    }
    // ring buffer of the predicted angle (unwrapped) for the turn timer
    if (ncyc % BUF_DIV == 0) {
        buf_t[ibuf] = t_now;
        buf_a[ibuf] = th_p;
        ibuf = (ibuf + 1) % NBUF;
        if (nbuf < NBUF) nbuf++;
    }
    // mean rate over the last turn along dir: newest sample 360 deg behind, crossing interpolated
    fmean = 0.0;
    j = (ibuf - 1 + NBUF) % NBUF;
    for (n = 1; n < nbuf; n++) {
        k = (j - n + NBUF) % NBUF;
        if (dir * (th_p - buf_a[k]) >= 360.0) {
            q = (k + 1) % NBUF;
            x1 = dir * (th_p - buf_a[k]);
            x2 = dir * (th_p - buf_a[q]);
            tc = buf_t[k];
            if (x1 != x2) tc = buf_t[k] + (buf_t[q] - buf_t[k]) * (x1 - 360.0) / (x1 - x2);
            if (t_now - tc > 1.0e-3) fmean = 1.0 / (t_now - tc);
            break;
        }
    }
    // governor
    if (level > LEVEL_CAP) level = LEVEL_CAP;
    if (level < 0.0 || level != level) level = 0.0;
    if (pband < 0.01) pband = 0.01;
    lvl = 0.0;
    bq = -1;
    if (fmean < fmin || ftarget <= 0.0) {
        state |= 16;
    } else {
        e = ftarget - fmean;
        frac = (e >= 0.0 ? e : -e) / (pband * ftarget);
        if (frac > 1.0) frac = 1.0;
        lvl = level * gov_sqrt(frac);
        sgn = (e >= 0.0) ? dir : -sgn;          // along DIR to speed up; against the motion to slow down
        v[0] = sgn * gov_push(th_p - sh0, k0, c8, s8, c16, s16);
        v[1] = sgn * gov_push(th_p - sh1, k0, c8, s8, c16, s16);
        v[2] = sgn * gov_push(th_p - sh2, k0, c8, s8, c16, s16);
        best = v[0];
        bq = 0;
        if (v[1] > best) { best = v[1]; bq = 1; }
        if (v[2] > best) { best = v[2]; bq = 2; }
        pmax = (k0 >= 0.0 ? k0 : -k0) + gov_sqrt(c8 * c8 + s8 * s8) + gov_sqrt(c16 * c16 + s16 * s16);
        if (best <= minpush * pmax) bq = -1;
    }
    // output gain: ramps to 1 in 0.25 s when enabled and not tripped, else to 0
    target = (enable > 0.5 && tripped == 0) ? 1.0 : 0.0;
    step = 4.0 / (double) FE_RATE;
    if (gain < target) { gain += step; if (gain > target) gain = target; }
    if (gain > target) { gain -= step; if (gain < target) gain = target; }
    if (enable > 0.5) state |= 1;
    if (tripped) state |= 2 | trip_why;
    turns = th_p / 360.0;
    turns = turns - (double) ((long) turns);
    if (turns < 0.0) turns += 1.0;
    // own-command history for the model (the level actually applied)
    q_out = (gain * lvl > 0.0) ? bq : -1;
    l_out = (q_out >= 0) ? gain * lvl : 0.0;
    if (ncyc % BUF_DIV == 0) {
        buf_q[(ibuf - 1 + NBUF) % NBUF] = q_out;
        buf_l[(ibuf - 1 + NBUF) % NBUF] = l_out;
    }
    argout[0] = (bq == 0) ? gain * lvl : 0.0;
    argout[1] = (bq == 1) ? gain * lvl : 0.0;
    argout[2] = (bq == 2) ? gain * lvl : 0.0;
    argout[3] = 360.0 * turns;
    argout[4] = fmean;
    argout[5] = (double) state;
    argout[6] = gain;
}
