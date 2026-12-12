#!/usr/bin/env python3
"""Read-only snapshot of the y1rds settings, to check and restore them after a model restart.

    python3 y1rds_snapshot.py find                 # which channel list it found (reads files only)
    python3 y1rds_snapshot.py save                 # caget every setting -> ~/y1rds_snapshots/<time>.json
    python3 y1rds_snapshot.py compare <file.json>  # what changed since; prints restore commands, runs none
    python3 y1rds_snapshot.py selftest             # Mac: parsing and compare logic, no EPICS

It never writes a channel. For each difference, `compare` prints the caput that would restore it; Molly picks which to
run. Switch words (SW1/SW2) are restored by bit, as brake_offsets.py does: the printed SW*S value is the *current* word
with only the differing bits put back, so the LIMIT and DECIMATION bits are never written blind (lab_utils/README.md).

Channel list: every settings record of y1rds, read from the model's own files under /opt/rtcds/yqg/y1 (autoBurt.req,
else the EPICS .db files), plus a fixed core list (V1-V4, LES, MON, DRV) that is always read. Why it exists: on
2026-09-08 a restart brought V1 and V2 back with SW1R 8, not 12 (y1rds_model_change_muxmatrix.md).
"""
import glob
import json
import os
import re
import socket
import sys
import time

PREFIX = 'Y1:RDS-'
ROOT = '/opt/rtcds/yqg/y1'
OUTDIR = os.path.expanduser('~/y1rds_snapshots')
SETTING_TYPES = {'ao', 'bo', 'mbbo', 'longout', 'stringout', 'mbboDirect'}

CORE = []
for n in (1, 2, 3, 4):
    CORE += [f'{PREFIX}OUTS_V{n}_{f}' for f in ('SW1R', 'SW2R', 'OFFSET', 'GAIN', 'LIMIT', 'TRAMP')]
for m in ('LES_PIT', 'LES_YAW', 'LES_SUM', 'MON'):
    CORE += [f'{PREFIX}OUTS_{m}_{f}' for f in ('SW1R', 'SW2R', 'GAIN', 'OFFSET', 'LIMIT', 'TRAMP')]
CORE += [f'{PREFIX}OUTS_DRVON', f'{PREFIX}OUTS_DRV_FREQ', f'{PREFIX}OUTS_DRV_SINGAIN', f'{PREFIX}OUTS_DRV_COSGAIN']


# ------------------------------------------------------------------------------------------- channel list
def parse_req(text):
    out = []
    for line in text.splitlines():
        line = line.split('#', 1)[0].strip()
        if line.startswith(PREFIX):
            out.append(line.split()[0])
    return out


def parse_db(text):
    return [name for typ, name in re.findall(r'record\s*\(\s*(\w+)\s*,\s*"([^"]+)"', text)
            if typ in SETTING_TYPES and name.startswith(PREFIX)]


def find_sources(root=ROOT):
    reqs = sorted(glob.glob(f'{root}/target/y1rds/**/autoBurt.req', recursive=True))
    dbs = sorted(glob.glob(f'{root}/target/y1rds/**/*.db', recursive=True))
    return reqs, dbs


def channel_list(root=ROOT):
    reqs, dbs = find_sources(root)
    names, src = [], 'core list only'
    if reqs:
        for p in reqs:
            names += parse_req(open(p).read())
        src = 'autoBurt.req: ' + ', '.join(reqs)
    elif dbs:
        for p in dbs:
            names += parse_db(open(p).read())
        src = '.db: ' + ', '.join(dbs)
    seen, out = set(), []
    for c in CORE + names:
        if c not in seen:
            seen.add(c)
            out.append(c)
    return out, src


# ------------------------------------------------------------------------------------------- compare
def same(a, b):
    if isinstance(a, (int, float)) and isinstance(b, (int, float)):
        return abs(a - b) <= 1e-9 * max(1.0, abs(a), abs(b))
    return a == b


def restore_lines(saved, now):
    """Returns (lines, n_diff). Pure function of the two value dicts, so the selftest can check it."""
    lines, nd = [], 0
    for ch in sorted(set(saved) | set(now)):
        a, b = saved.get(ch), now.get(ch)
        if ch not in now:
            lines.append(f'  gone      {ch}  (was {a})')
            nd += 1
            continue
        if ch not in saved:
            if b not in (0, 0.0, None, ''):
                lines.append(f'  new       {ch} = {b}')
            continue
        if a is None or b is None or same(a, b):
            if (a is None) != (b is None):
                lines.append(f'  unread    {ch}  saved {a}, now {b}')
                nd += 1
            continue
        nd += 1
        m = re.match(r'(.*_SW[12])R$', ch)
        if m and isinstance(a, (int, float)) and isinstance(b, (int, float)):
            a, b = int(a), int(b)
            diff = a ^ b
            want = (b & ~diff) | (a & diff)            # current word, only the differing bits put back
            bits = ', '.join(f'{1 << k}:{"on" if a >> k & 1 else "off"}' for k in range(16) if diff >> k & 1)
            lines.append(f'  switch    {ch}  saved {a}, now {b}  (bits to restore {bits})')
            lines.append(f'            caput {m.group(1)}S {want}')
        else:
            lines.append(f'  changed   {ch}  saved {a}, now {b}')
            lines.append(f'            caput {ch} {a}')
    return lines, nd


# ------------------------------------------------------------------------------------------- EPICS (read only)
def read_all(chans):
    import epics
    vals = epics.caget_many(chans, timeout=3.0)
    out = {}
    for c, v in zip(chans, vals):
        if v is None:
            out[c] = None
        elif hasattr(v, 'tolist'):
            out[c] = v.tolist()
        else:
            out[c] = v
    return out


def cmd_find():
    reqs, dbs = find_sources()
    chans, src = channel_list()
    print(f'autoBurt.req files: {reqs or "none"}')
    print(f'.db files: {len(dbs)} found')
    print(f'source used: {src}')
    print(f'{len(chans)} channels ({len(CORE)} from the core list)')
    return 0


def cmd_save():
    chans, src = channel_list()
    vals = read_all(chans)
    bad = [c for c, v in vals.items() if v is None]
    os.makedirs(OUTDIR, exist_ok=True)
    stamp = time.strftime('%Y%m%d_%H%M%S')
    path = os.path.join(OUTDIR, f'y1rds_{stamp}.json')
    with open(path, 'w') as f:
        json.dump({'time': stamp, 'unix': time.time(), 'host': socket.gethostname(), 'source': src,
                   'values': vals}, f, indent=1, sort_keys=True)
    print(f'saved {len(vals) - len(bad)}/{len(vals)} channels to {path}')
    print(f'source: {src}')
    if bad:
        print(f'{len(bad)} did not answer (first 10): {bad[:10]}')
    for n in (1, 2, 3, 4):
        print(f'  V{n}: SW1R {vals.get(f"{PREFIX}OUTS_V{n}_SW1R")}  SW2R {vals.get(f"{PREFIX}OUTS_V{n}_SW2R")}  '
              f'OFFSET {vals.get(f"{PREFIX}OUTS_V{n}_OFFSET")}  LIMIT {vals.get(f"{PREFIX}OUTS_V{n}_LIMIT")}')
    return 0


def cmd_compare(path):
    snap = json.load(open(path))
    saved = snap['values']
    chans, src = channel_list()
    chans += [c for c in saved if c not in chans]
    now = read_all(chans)
    lines, nd = restore_lines(saved, now)
    print(f'snapshot {path} ({snap["time"]}, {snap["host"]}), {len(saved)} channels; now {len(now)} channels')
    print(f'{nd} differences' + (':' if nd else '. Nothing to restore.'))
    for line in lines:
        print(line)
    if nd:
        print('Nothing was written. Run only the caput lines you want; check TRAMP before OFFSET/GAIN (README).')
    return 0


# ------------------------------------------------------------------------------------------- selftest
def cmd_selftest():
    ok = True

    def check(name, cond):
        nonlocal ok
        ok &= bool(cond)
        print(f'  {"PASS" if cond else "FAIL"}  {name}')

    req = f'# comment\n{PREFIX}OUTS_V2_OFFSET\n\n{PREFIX}OUTS_GOV_ENABLE  # new\nOTHER:X\n'
    check('autoBurt.req parse', parse_req(req) == [f'{PREFIX}OUTS_V2_OFFSET', f'{PREFIX}OUTS_GOV_ENABLE'])
    db = (f'record(ao, "{PREFIX}OUTS_V2_OFFSET") {{\n}}\nrecord(ai,"{PREFIX}OUTS_V2_OUTMON")\n'
          f'record( bo , "{PREFIX}OUTS_DRVON")\n')
    check('.db parse keeps settings only', parse_db(db) == [f'{PREFIX}OUTS_V2_OFFSET', f'{PREFIX}OUTS_DRVON'])

    sw1, sw2 = f'{PREFIX}OUTS_V1_SW1R', f'{PREFIX}OUTS_V2_SW2R'
    saved = {sw1: 12, sw2: 768, f'{PREFIX}OUTS_V2_GAIN': 1.0, f'{PREFIX}OUTS_V3_TRAMP': 1.0, 'gone': 5}
    now = {sw1: 8, sw2: 768 | 1024, f'{PREFIX}OUTS_V2_GAIN': 1.0, f'{PREFIX}OUTS_V3_TRAMP': 0.0,
           f'{PREFIX}OUTS_GOV_STATE': 48}
    lines, nd = restore_lines(saved, now)
    text = '\n'.join(lines)
    print(text)
    check('SW1R 12 -> 8 restored by bit to 12', f'caput {PREFIX}OUTS_V1_SW1S 12' in text)
    check('SW2R output bit put back off, LIMIT/DECIMATION kept', f'caput {PREFIX}OUTS_V2_SW2S 768' in text)
    check('TRAMP change listed', f'caput {PREFIX}OUTS_V3_TRAMP 1.0' in text)
    check('unchanged GAIN not listed', 'V2_GAIN' not in text)
    check('gone channel listed', 'gone      gone' in text)
    check('new GOV channel listed', 'GOV_STATE = 48' in text)
    check('difference count 4', nd == 4)
    check('no write call in this file', 'caput(' not in open(__file__).read().replace("'caput('", ''))
    print('ALL PASS' if ok else 'FAILED')
    return 0 if ok else 1


def main(argv):
    if len(argv) < 2 or argv[1] not in ('find', 'save', 'compare', 'selftest'):
        print(__doc__)
        return 2
    if argv[1] == 'compare':
        if len(argv) < 3:
            print('compare needs the snapshot file')
            return 2
        return cmd_compare(argv[2])
    return {'find': cmd_find, 'save': cmd_save, 'selftest': cmd_selftest}[argv[1]]()


if __name__ == '__main__':
    sys.exit(main(sys.argv))
