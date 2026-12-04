"""Compare my 11-11 per-pulse a with the published table; sensitivity; night-to-night ratios with bootstrap."""
import re; from integ import *
pub = []
for l in open('../g1_summary.txt'):
    m = re.match(r'\s+(\d+) ([ABC])\s+(\d+) t=\s*([\d.]+) th\s+([\d.]+) w ([+-][\d.]+) a ([+-][\d.]+) raw ([+-][\d.]+) joint ([+-][\d.]+)', l)
    if m: pub.append(dict(i=int(m[1]), el=m[2], lvl=int(m[3]), th=float(m[5]), a_traj=float(m[7]), a_raw=float(m[8]), a_joint=float(m[9])))
pub = pd.DataFrame(pub); assert len(pub) == 50
P = pd.read_csv('pulses_1111.csv'); assert (P.el == pub.el).all() and (P.lvl == pub.lvl).all()
print('11-11 reproduction (mine vs published), n=50')
for c in ['a_joint', 'a_raw']:
    d = P.a - pub[c]; sl = np.polyfit(pub[c], P.a, 1)[0]
    print('  vs %-8s corr %.3f  slope %.3f  rms diff %.3f  sign agreement (|pub|>0.1) %d/%d  rms mine %.3f pub %.3f' % (c, np.corrcoef(P.a, pub[c])[0, 1], sl, np.sqrt((d ** 2).mean()),
          (np.sign(P.a) == np.sign(pub[c]))[pub[c].abs() > 0.1].sum(), (pub[c].abs() > 0.1).sum(), np.sqrt((P.a**2).mean()), np.sqrt((pub[c]**2).mean())))
print('  published joint vs published traj: corr %.3f rms diff %.3f' % (np.corrcoef(pub.a_joint, pub.a_raw)[0, 1], np.sqrt(((pub.a_joint - pub.a_raw) ** 2).mean())))
print('  theta_mid diff (mine - pub) median %.2f deg' % np.median(P.th_mid - pub.th))
pub.to_csv('published_1111_table.csv', index=False)

print('\nsensitivity (rms over all 50 pulses by level; null rms in-run):')
base = {}
for n in NIGHTS:
    for lab, kw in [('base', {}), ('shift+20ms', dict(shift=0.02)), ('shift-20ms', dict(shift=-0.02)), ('W=1.5', dict(W=1.5)), ('W=0.6', dict(W=0.6)), ('knots 1.0deg', dict(dk_deg=1.0)), ('knots 2.5deg', dict(dk_deg=2.5)), ('lam x100', dict(lam=1e-2))]:
        Pq, Nq, info = analyse(n, **kw)
        if lab == 'base': base[n] = Pq
        r = lambda g: np.sqrt((g.a ** 2).mean())
        print('  %s %-13s rms800 %.4f rms1600 %.4f  null(in) %.4f null(out) %.4f  rms change vs base %.4f corr %.3f' % (n, lab, r(Pq[Pq.lvl == 800]), r(Pq[Pq.lvl == 1600]), r(Nq[Nq.kind == 'in']), r(Nq[Nq.kind == 'out']), np.sqrt(((Pq.a - base[n].a) ** 2).mean()), np.corrcoef(Pq.a, base[n].a)[0, 1]))
