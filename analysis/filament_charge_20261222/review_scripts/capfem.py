"""Axisymmetric electrostatic FEM-like (finite volume) solver: floating disk above a plane with CTR / phase annulus / ground.
Returns Maxwell capacitance matrix among [rotor, CTR, phases] (ground = everything else) vs gap h. Units mm -> F via eps0*1e-3.
"""
import numpy as np, scipy.sparse as sp, scipy.sparse.linalg as spl
EPS0 = 8.854e-12

def grid(fine_to, d, far, growth=1.12):
    x = list(np.arange(0, fine_to + d/2, d))
    step = d
    while x[-1] < far:
        step *= growth
        x.append(x[-1] + step)
    return np.array(x)

def solve(h, R=1.75, t=0.75, d=0.01, far=25.0, r_ctr=0.58, r_pin=0.69, r_pout=1.95, gap_mode='split', ztop=None):
    r = grid(R + 1.5, d, far)
    z = grid(h + t + 1.0, d, far if ztop is None else ztop)
    nr, nz = len(r), len(z)
    idx = np.arange(nr*nz).reshape(nr, nz)
    # labels: 0 free, 1 rotor, 2 CTR, 3 phases, 4 ground
    lab = np.zeros((nr, nz), int)
    lab[-1, :] = 4; lab[:, -1] = 4
    rr = r[:, None] * np.ones((1, nz)); zz = np.ones((nr, 1)) * z[None, :]
    lab[:, 0] = 4
    rmid = 0.5*(r_ctr + r_pin)
    if gap_mode == 'split':   # the bare ring between CTR and sectors: each electrode extended to the midline
        lab[r <= rmid + 1e-9, 0] = 2
        lab[(r > rmid + 1e-9) & (r <= r_pout + 1e-9), 0] = 3
    elif gap_mode == 'ground':
        lab[r <= r_ctr + 1e-9, 0] = 2
        lab[(r >= r_pin - 1e-9) & (r <= r_pout + 1e-9), 0] = 3
    rot = (rr <= R + 1e-9) & (zz >= h - 1e-9) & (zz <= h + t + 1e-9)
    lab[rot] = 1
    # finite-volume conductances
    rh = 0.5*(r[1:] + r[:-1]); dr = np.diff(r); dz = np.diff(z)
    # cell widths around nodes
    wr = np.zeros(nr); wr[1:-1] = 0.5*(dr[1:] + dr[:-1]); wr[0] = 0.5*dr[0]; wr[-1] = 0.5*dr[-1]
    wz = np.zeros(nz); wz[1:-1] = 0.5*(dz[1:] + dz[:-1]); wz[0] = 0.5*dz[0]; wz[-1] = 0.5*dz[-1]
    # radial links (i,i+1) at each j: g = 2*pi*rh*wz/dr
    gr = (2*np.pi*rh/dr)[:, None] * wz[None, :]
    # axial links (j,j+1) at each i: g = area_ring_i / dz ; ring area = pi*(r_out^2 - r_in^2)
    rin = np.concatenate([[0], rh]); rout = np.concatenate([rh, [r[-1]]])
    ar = np.pi*(rout**2 - rin**2)
    gz = ar[:, None] / dz[None, :]
    I = np.concatenate([idx[:-1, :].ravel(), idx[:, :-1].ravel()])
    J = np.concatenate([idx[1:, :].ravel(), idx[:, 1:].ravel()])
    G = np.concatenate([gr.ravel(), gz.ravel()])
    N = nr*nz
    K = sp.coo_matrix((np.concatenate([-G, -G, G, G]), (np.concatenate([I, J, I, J]), np.concatenate([J, I, I, J]))), shape=(N, N)).tocsr()
    labf = lab.ravel()
    free = labf == 0
    Kff = K[free][:, free].tocsc()
    lu = spl.splu(Kff)
    Kfd = K[free]
    U = []
    for c in (1, 2, 3):
        phi = (labf == c).astype(float)
        rhs = -Kfd @ phi
        phi[free] = lu.solve(rhs)
        U.append(phi)
    U = np.array(U)
    C = U @ (K @ U.T) * EPS0 * 1e-3   # Maxwell capacitance matrix (F); mm->m
    return C

if __name__ == '__main__':
    for d in (0.02, 0.01):
        C = solve(0.37, d=d)
        print(d, C*1e12)
