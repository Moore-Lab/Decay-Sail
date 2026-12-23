import numpy as np
from capfem import solve
m = 7e-6; f0 = 33.31; k = m*(2*np.pi*f0)**2; g = 0.0125
print('k = %.4f N/m' % k)
for h in (0.25, 0.37, 0.50, 0.70):
    dh = 0.02
    vals = []
    for hh in (h-dh, h, h+dh):
        C = solve(hh)
        vals.append((C[1,1] - C[0,1]**2/C[0,0], C[0,1]/C[0,0], 1/C[0,0]))
    vals = np.array(vals)
    d1 = (vals[2] - vals[0])/(2*dh*1e-3); d2 = (vals[2] - 2*vals[1] + vals[0])/(dh*1e-3)**2
    # potential energy U~ = -(1/2) Ceff V1^2 + q V1 (-cr1/crr)... ; stiffness dk = d2U/dz2
    dk = -0.5*d2[0]*((4000*g)**2 - (1000*g)**2)
    Fw = 400*g*4000*g*abs(d1[0])
    print('h %.2f: dCeff/dz %.3e F/m, d2Ceff/dz2 %.3e F/m^2 -> f0(4000)-f0(1000) = %.1f mHz ; phase split at Q=250: %.1f deg ; F_w(4000, V*=0) = %.2e N -> z amp %.1f um (Q 250); static F(50 V) = %.2e N (weight %.2e)' % (
        h, d1[0], d2[0], 1e3*f0*dk/(2*k), np.degrees(np.arctan(2*250*abs(dk/(2*k)))), Fw, Fw*250/k*1e6, 0.5*abs(d1[0])*50**2, m*9.81))
