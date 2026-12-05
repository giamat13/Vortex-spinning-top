"""6-DOF simulation of a spinning top on a table.

Rigid body with a spherical tip, unilateral contact (normal force from the contact constraint),
regularised Coulomb sliding friction, pivot (spin) friction over the Hertz patch, rolling resistance
and laminar air drag. Stops when the rim touches the table.

Usage: python simulate.py <props.json | old> <out_name> [spin_rps|-] [tilt0_deg v0_m_s]   (use out_name run_<something>)
Writes <out_name>.bin (rows: t, x, y, z, qw, qx, qy, qz, spin_rps, tilt_deg) and <out_name>.json
while running, so viewer.html can follow it live.
"""
import json, sys
from math import sqrt, tanh, pi, acos, degrees
import numpy as np
from scipy.integrate import solve_ivp
from design import pivot_torque, FINGER_V, FINGER_E, R_STEM, TIP_R, G, RHO_AIR, NU

# the original top (מקור), measured from its 3MF before it was retired, for comparison
OLD = dict(name='old top', mesh=None, m=9.35e-3, I1=2.58e-6, I3=4.96e-6, l=13.33e-3, touch=20.3,
           k_air=RHO_AIR * sqrt(NU) * (1.935 * 0.0285**4 + 2.354 * 0.0285**3 * 0.008), k_arm=0.0)


def run(d, out, spin_rps=None, mu=0.3, c_rr=0.003, tilt0=4.0, v0=0.03, tmax=1800, fps=240):
    m, I1, I3, l = d['m'], d['I1'], d['I3'], d['l']
    L = l - TIP_R
    kp = pivot_torque(m, mu) / (m * G)                    # pivot torque per newton of normal force
    w0 = 2 * pi * spin_rps if spin_rps else min(FINGER_V / (R_STEM * 1e-3), sqrt(2 * FINGER_E / I3))
    Iinv, Ib = np.array([1 / I1, 1 / I1, 1 / I3]), np.array([I1, I1, I3])
    ka, k2 = d['k_air'], d['k_arm']

    def rot(q):
        w, x, y, z = q
        return np.array([[1-2*(y*y+z*z), 2*(x*y-w*z), 2*(x*z+w*y)], [2*(x*y+w*z), 1-2*(x*x+z*z), 2*(y*z-w*x)],
                         [2*(x*z-w*y), 2*(y*z+w*x), 1-2*(x*x+y*y)]])

    def rhs(t, Y):
        q = Y[6:10] / np.linalg.norm(Y[6:10]); wb = Y[10:13]; R = rot(q); w = R @ wb; vG = Y[3:6]
        s = R[:, 2] * L; rho = s - np.array([0, 0, TIP_R])          # body z points from CM to the tip
        vP = vG + np.cross(w, rho); den = sqrt(vP[0]**2 + vP[1]**2 + 1e-6)
        dvec = np.array([-mu * vP[0] / den, -mu * vP[1] / den, 1.0])
        wh = sqrt(w[0]**2 + w[1]**2 + 1e-4)
        tN = np.cross(rho, dvec) - np.array([c_rr * TIP_R * w[0] / wh, c_rr * TIP_R * w[1] / wh, kp * tanh(w[2] / 0.05)])
        wt, w3 = sqrt(wb[0]**2 + wb[1]**2), abs(wb[2])
        tair = -np.array([ka * wb[0] * sqrt(wt), ka * wb[1] * sqrt(wt), (ka * sqrt(w3) + k2 * w3) * wb[2]])
        gyro = -np.cross(wb, Ib * wb)
        A = R @ (Iinv * (R.T @ tN)); B = R @ (Iinv * (tair + gyro))
        wxs = np.cross(w, s); wwxs = np.cross(w, wxs)
        err, errd = Y[2] + s[2] - TIP_R, vG[2] + wxs[2]
        N = (G - (B[0]*s[1] - B[1]*s[0]) - wwxs[2] - 400 * errd - 4e4 * err) / (1 / m + A[0]*s[1] - A[1]*s[0])
        N = max(N, 0.0)
        wbd = Iinv * (R.T @ (N * tN)) + Iinv * (tair + gyro)
        qw, qx, qy, qz = q; ox, oy, oz = wb
        qd = 0.5 * np.array([-qx*ox - qy*oy - qz*oz, qw*ox + qy*oz - qz*oy, qw*oy - qx*oz + qz*ox, qw*oz + qx*oy - qy*ox])
        return np.r_[vG, N * dvec[0] / m, N * dvec[1] / m, N / m - G, qd, wbd]

    th = np.radians(180 - tilt0); q0 = np.array([np.cos(th / 2), np.sin(th / 2), 0, 0])   # tip down, tilted
    Y = np.r_[-rot(q0)[:, 2] * L + [0, 0, TIP_R], v0, 0, 0, q0, 0, 0, -w0]
    tilt_of = lambda q: degrees(acos(min(1, max(-1, -rot(q / np.linalg.norm(q))[2, 2]))))
    fell = lambda t, Y: tilt_of(Y[6:10]) - d['touch']
    fell.terminal = True
    info = dict(name=d.get('name'), mesh=d.get('mesh'), done=False, t=0.0, touch_deg=d['touch'], w0_rps=w0 / 2 / pi)
    f = open(out + '.bin', 'wb'); t0 = 0.0
    while t0 < tmax:
        t1 = min(t0 + 0.5, tmax)
        te = np.r_[np.arange(np.ceil(t0 * fps + 1e-9) / fps, t1 - 1e-9, 1 / fps), t1]
        sol = solve_ivp(rhs, (t0, t1), Y, method='DOP853', rtol=1e-7, atol=1e-9, events=fell, max_step=0.05, t_eval=te)
        tt, yy = sol.t, sol.y
        if sol.status == 1: tt, yy = np.r_[tt, sol.t_events[0]], np.c_[yy, sol.y_events[0].T]
        q = yy[6:10] / np.linalg.norm(yy[6:10], axis=0)
        np.c_[tt, yy[0:3].T, q.T, np.abs(yy[12]) / (2 * pi), [tilt_of(qi) for qi in q.T]].astype(np.float32).tofile(f); f.flush()
        t0, Y = tt[-1], yy[:, -1]; info['t'] = t0
        json.dump(info, open(out + '.json', 'w'))
        if sol.status == 1: break
    info['done'] = True; info['fall_rps'] = abs(Y[12]) / 2 / pi
    json.dump(info, open(out + '.json', 'w'))
    return info


if __name__ == '__main__':
    d = OLD if sys.argv[1] == 'old' else json.load(open(sys.argv[1]))
    spin = float(sys.argv[3]) if len(sys.argv) > 3 and sys.argv[3] != '-' else None
    kw = dict(tilt0=float(sys.argv[4]), v0=float(sys.argv[5])) if len(sys.argv) > 5 else {}
    r = run(d, sys.argv[2], spin, **kw)
    print('%s: launched at %.1f rev/s, fell after %.1f s (at %.1f rev/s)' % (sys.argv[2], r['w0_rps'], r['t'], r['fall_rps']))
