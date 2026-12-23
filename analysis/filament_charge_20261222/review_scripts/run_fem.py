import numpy as np, sys
from capfem import solve, EPS0
E = 1.602e-19
# --- validation 1: isolated thin disk, C -> 8 eps0 R (far walls at 60 mm)
C = solve(30.0, R=1.75, t=0.02, d=0.02, far=80.0, ztop=80.0)
print('isolated thin disk: C = %.4f pF ; 8 eps0 R = %.4f pF ; ratio %.3f' % (C[0,0]*1e12, 8*EPS0*1.75e-3*1e12, C[0,0]/(8*EPS0*1.75e-3)))
# --- validation 2: CTR mutual vs parallel plate at small gap
C = solve(0.05, d=0.005, far=10.0)
print('h=0.05: C_1 = %.4f pF ; eps0 pi r^2/h (r=0.635 midline) = %.4f' % (-C[0,1]*1e12, EPS0*np.pi*0.635e-3**2/0.05e-3*1e12))

def derived(h, dh=0.02, **kw):
    Cm, C0, Cp = solve(h-dh, **kw), solve(h, **kw), solve(h+dh, **kw)
    def f(C):
        crr, cr1, crp, c11, c1p, cpp = C[0,0], C[0,1], C[0,2], C[1,1], C[1,2], C[2,2]
        return dict(aq=cr1/crr, a1=c11-cr1**2/crr, ap=c1p-cr1*crp/crr,
                    cq=(cr1+crp)/crr, cc=c11+2*c1p+cpp-(cr1+crp)**2/crr,
                    pq=crp/crr, pp=cpp-crp**2/crr, crr=crr, inv=1/crr)
    fm, f0, fp = f(Cm), f(C0), f(Cp)
    D = {k: (fp[k]-fm[k])/(2*dh*1e-3) for k in f0}       # per metre
    D2inv = (fp['inv'] - 2*f0['inv'] + fm['inv'])/(dh*1e-3)**2
    crr = C0[0,0]; C1 = -C0[0,1]; Cph = -C0[0,2]; Cs = crr - C1 - Cph
    out = dict(h=h, Csum=crr, C1=C1, Cp=Cph, Cs=Cs, s=Cs/crr, alpha1=C1/crr,
               kappa=-crr*D['aq']/D['a1'],            # dV*/dphi_q, CTR-only drive (V_p = 0)
               eta_p=-D['ap']/D['a1'],                # dV*/dV_p
               a1=D['a1'], aq=D['aq'],
               kappa_cm=-crr*D['cq']/D['cc'], cc=D['cc'], cq=D['cq'],   # common-mode AC+DC on all four
               kappa_ph=-crr*D['pq']/D['pp'], pp=D['pp'], pq=D['pq'],   # AC+DC on phases only, CTR at 0
               kappa_dccm=-crr*D['aq']/(D['a1']+D['ap']),              # AC on CTR, DC on all four
               d2inv=D2inv,
               n1=-(h*1e-3)*((-Cp[0,1])-(-Cm[0,1]))/(2*dh*1e-3)/C1, nS=-(h*1e-3)*D['crr']/crr)
    return out

cases = [('nominal h0.37 t0.75 R1.75', dict(h=0.37)),
         ('h0.25', dict(h=0.25)), ('h0.50', dict(h=0.50)), ('h0.70', dict(h=0.70)), ('h1.00', dict(h=1.00)),
         ('t0.50', dict(h=0.37, t=0.5)), ('R1.88', dict(h=0.37, R=1.88)),
         ('gap ring grounded', dict(h=0.37, gap_mode='ground')),
         ('phases out to r=3.2', dict(h=0.37, r_pout=3.2)),
         ('grounded lid 3 mm above board', dict(h=0.37, ztop=3.0)),
         ('grid d=0.02', dict(h=0.37, d=0.02)),
         ]
rows = {}
for name, kw in cases:
    h = kw.pop('h')
    o = derived(h, **kw); rows[name] = o
    print('\n== %s' % name)
    print('  C_sum %.3f pF  C_1 %.4f  C_p %.3f  C_s %.3f  s=C_s/C_sum %.3f  alpha1 %.3f  n1 %.2f nSum %.2f' % (o['Csum']*1e12, o['C1']*1e12, o['Cp']*1e12, o['Cs']*1e12, o['s'], o['alpha1'], o['n1'], o['nS']))
    claim = o['s']
    print('  CTR-only: kappa = dV*/dphi_q = %.3f  (claim s = %.3f, ratio %.2f; uniform-gap formula s/(1-a1(1+s)) = %.3f)' % (o['kappa'], claim, o['kappa']/claim, o['s']/(1-o['alpha1']*(1+o['s']))))
    print('  dV*/dV_p (phase DC) = %.3f' % o['eta_p'])
    print('  dF_w/(v dV_dc) = %.3e N/V^2 ; q-force/(q v) = %.2f 1/m' % (o['a1'], o['aq']))
    print('  common-mode (AC+DC all four): kappa_cm = %.2f ; dF/(v dV) = %.3e ; q-force/(q v) = %.1f 1/m' % (o['kappa_cm'], o['cc'], o['cq']))
    print('  phases-only: kappa_ph = %.2f ; dF/(v dV) = %.3e ; q-force/(q v) = %.1f' % (o['kappa_ph'], o['pp'], o['pq']))
    print('  AC on CTR, DC on all four: kappa = %.2f ; dF/(v dV) = %.3e' % (o['kappa_dccm'], o['a1']+(-o['eta_p']*o['a1'])))
    # numbers
    g = 0.0125; Vs = -500*g   # baseline null ~ -500 counts
    drho_dVs = (4000-1000)*g/((1000*g - Vs)**2)
    dV = 0.1/drho_dVs
    for lab, k in (('CTR-only', o['kappa']), ('common-mode', o['kappa_cm'])):
        dphi = dV/abs(k)
        print('  %s: drho=0.1 <-> dV* %.2f V <-> dphi_q %.2f V <-> %.2e e' % (lab, dV, dphi, dphi*o['Csum']/E))
    m = 7e-6; k = m*(2*np.pi*33.31)**2
    print('  f0 shift from q^2: %.2f mHz at phi_q=10 V ; from V_dc 12.5->50 V: %.1f mHz' % (
        1e3*33.31*(0.5*(10*o['Csum'])**2*o['d2inv'])/(2*k), 0))
np.save('fem_rows.npy', rows, allow_pickle=True)
