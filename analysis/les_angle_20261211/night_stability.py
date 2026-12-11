"""Map stability over the night: per-coast offset fit (own map), then check offsets against a linear clock model.
If the LES map rotated, per-coast offsets would scatter off the line (1 ms = 0.17 deg at 0.48 Hz)."""
import json, numpy as np, les_common as L, fit_offset as F
rows = L.series()
pick = rows[::6] + [rows[-1]]
res = []
for r in pick:
    o = F.run(r['name'])
    th_mid = 0.5 * sum(L.coast_window(r))
    res.append(dict(name=r['name'], dir=int(r['dir']), host=th_mid,
                    off_pit=o['PIT'][0], r2_pit=o['PIT'][1], off_yaw=o['YAW'][0], r2_yaw=o['YAW'][1]))
json.dump(res, open('night_stability.json', 'w'), indent=1)
h = np.array([x['host'] for x in res]); op = np.array([x['off_pit'] for x in res]); oy = np.array([x['off_yaw'] for x in res])
for nm, o in (('PIT', op), ('YAW', oy)):
    p = np.polyfit(h - h[0], o - o[0], 1); resid = (o - o[0]) - np.polyval(p, h - h[0])
    print(f'{nm}: clock rate {p[0]*1e3:+.4f} ms/s; residual rms {resid.std()*1e3:.1f} ms, max {abs(resid).max()*1e3:.1f} ms')
    print('   per coast (ms):', ' '.join(f'{x["name"]}{x["dir"]:+d}:{v*1e3:+.0f}' for x, v in zip(res, resid)))
print('R2 PIT', ' '.join(f'{x["r2_pit"]:.2f}' for x in res)); print('R2 YAW', ' '.join(f'{x["r2_yaw"]:.2f}' for x in res))
