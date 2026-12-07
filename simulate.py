"""6-DOF simulation of a spinning top on a table.

Rigid body with a spherical tip, unilateral contact (normal force from the contact constraint),
regularised Coulomb sliding friction, pivot (spin) friction over the Hertz patch, rolling resistance
and laminar air drag. Stops when the rim touches the table.
Compiled with numba and integrated with an adaptive Dormand-Prince 5(4) method, so one 200 s spin
takes seconds; evolve.py uses the same code as its reward.

Usage: python simulate.py <props.json | old> <out_name> [spin_rps|-] [tilt0_deg v0_m_s]   (use out_name run_<something>)
Writes <out_name>.bin (rows: t, x, y, z, qw, qx, qy, qz, spin_rps, tilt_deg) and <out_name>.json
while running, so viewer.html can follow it live.
"""
import json, sys
from math import sqrt, pi
import numpy as np
import numba as nb
import design
from design import pivot_torque, FINGER_V, FINGER_E, TIP_R, G, RHO_AIR, NU

# the original top (מקור), measured from its 3MF before it was retired, for comparison
OLD = dict(name='old top', mesh=None, m=9.35e-3, I1=2.58e-6, I3=4.96e-6, l=13.33e-3, touch=20.3,
           k_air=RHO_AIR * sqrt(NU) * (1.935 * 0.0285**4 + 2.354 * 0.0285**3 * 0.008), k_arm=0.0)


@nb.njit(cache=True)
def rhs(Y, P, D):
    m, I1, I3, L, kp, ka, k2, mu, crr, ex, TIP_R = P[0], P[1], P[2], P[3], P[4], P[5], P[6], P[7], P[8], P[9], P[10]
    qw, qx, qy, qz = Y[6], Y[7], Y[8], Y[9]
    n = sqrt(qw * qw + qx * qx + qy * qy + qz * qz); qw /= n; qx /= n; qy /= n; qz /= n
    o0, o1, o2 = Y[10], Y[11], Y[12]                                   # body angular velocity
    r00 = 1 - 2 * (qy * qy + qz * qz); r01 = 2 * (qx * qy - qw * qz); r02 = 2 * (qx * qz + qw * qy)
    r10 = 2 * (qx * qy + qw * qz); r11 = 1 - 2 * (qx * qx + qz * qz); r12 = 2 * (qy * qz - qw * qx)
    r20 = 2 * (qx * qz - qw * qy); r21 = 2 * (qy * qz + qw * qx); r22 = 1 - 2 * (qx * qx + qy * qy)
    wx = r00 * o0 + r01 * o1 + r02 * o2; wy = r10 * o0 + r11 * o1 + r12 * o2; wz = r20 * o0 + r21 * o1 + r22 * o2
    sx, sy, sz = r00 * ex + r02 * L, r10 * ex + r12 * L, r20 * ex + r22 * L   # CM -> tip centre; body z points to the tip, ex = print imbalance
    px, py, pz = sx, sy, sz - TIP_R                                    # CM -> contact point
    vpx = Y[3] + wy * pz - wz * py; vpy = Y[4] + wz * px - wx * pz
    den = sqrt(vpx * vpx + vpy * vpy + 1e-6)
    dx, dy = -mu * vpx / den, -mu * vpy / den                          # contact force per newton of N (z = 1)
    wh = sqrt(wx * wx + wy * wy + 1e-4)
    tx = py - pz * dy - crr * TIP_R * wx / wh
    ty = pz * dx - px - crr * TIP_R * wy / wh
    tz = px * dy - py * dx - kp * np.tanh(wz / 0.05)
    wt = sqrt(sqrt(o0 * o0 + o1 * o1)); w3 = abs(o2)
    h0, h1, h2 = I1 * o0, I1 * o1, I3 * o2
    f0 = (-ka * o0 * wt - (o1 * h2 - o2 * h1)) / I1                   # air drag + gyroscopic, body frame
    f1 = (-ka * o1 * wt - (o2 * h0 - o0 * h2)) / I1
    f2 = (-(ka * sqrt(w3) + k2 * w3) * o2 - (o0 * h1 - o1 * h0)) / I3
    e0 = (r00 * tx + r10 * ty + r20 * tz) / I1; e1 = (r01 * tx + r11 * ty + r21 * tz) / I1
    e2 = (r02 * tx + r12 * ty + r22 * tz) / I3
    Ax = r00 * e0 + r01 * e1 + r02 * e2; Ay = r10 * e0 + r11 * e1 + r12 * e2
    Bx = r00 * f0 + r01 * f1 + r02 * f2; By = r10 * f0 + r11 * f1 + r12 * f2
    cx = wy * sz - wz * sy; cy = wz * sx - wx * sz; cz = wx * sy - wy * sx
    err, errd = Y[2] + sz - TIP_R, Y[5] + cz
    N = (G - (Bx * sy - By * sx) - (wx * cy - wy * cx) - 400 * errd - 4e4 * err) / (1 / m + Ax * sy - Ay * sx)
    N = max(N, 0.0)
    D[0], D[1], D[2] = Y[3], Y[4], Y[5]
    D[3], D[4], D[5] = N * dx / m, N * dy / m, N / m - G
    D[6] = 0.5 * (-qx * o0 - qy * o1 - qz * o2); D[7] = 0.5 * (qw * o0 + qy * o2 - qz * o1)
    D[8] = 0.5 * (qw * o1 - qx * o2 + qz * o0); D[9] = 0.5 * (qw * o2 + qx * o1 - qy * o0)
    D[10], D[11], D[12] = N * e0 + f0, N * e1 + f1, N * e2 + f2


@nb.njit(cache=True)
def tilt_deg(Y):
    n2 = Y[6] ** 2 + Y[7] ** 2 + Y[8] ** 2 + Y[9] ** 2
    return np.degrees(np.arccos(min(1.0, max(-1.0, -(1 - 2 * (Y[7] ** 2 + Y[8] ** 2) / n2)))))


@nb.njit(cache=True)
def integrate(Y, P, t0, t1, touch, fps, rtol=1e-7, atol=1e-9, h=1e-4, hmax=0.05, max_steps=200_000_000):
    """Dormand-Prince 5(4) from t0 to t1, or until the tilt reaches touch (status 1).
    Records a frame every 1/fps s (fps = 0: none). Returns t, Y, status, frames, max tilt in the first 5 s."""
    n = Y.size; Y = Y.copy()
    K = np.empty((9, n)); k1, k2, k3, k4, k5, k6, k7, yt, yn = K[0], K[1], K[2], K[3], K[4], K[5], K[6], K[7], K[8]
    frames = np.empty((int((t1 - t0) * fps) + 3 if fps > 0 else 1, 10))
    nf = 0; kf = np.ceil(t0 * fps + 1e-9) if fps > 0 else 0.0
    t, status, steps, maxtilt = t0, 0, 0, 0.0
    tlp = tilt_deg(Y)
    rhs(Y, P, k1)
    while t < t1 - 1e-12 and steps < max_steps:
        steps += 1
        hh = min(h, hmax, t1 - t)
        if fps > 0: hh = min(hh, kf / fps - t)
        for i in range(n): yt[i] = Y[i] + hh * (k1[i] / 5)
        rhs(yt, P, k2)
        for i in range(n): yt[i] = Y[i] + hh * (3 / 40 * k1[i] + 9 / 40 * k2[i])
        rhs(yt, P, k3)
        for i in range(n): yt[i] = Y[i] + hh * (44 / 45 * k1[i] - 56 / 15 * k2[i] + 32 / 9 * k3[i])
        rhs(yt, P, k4)
        for i in range(n): yt[i] = Y[i] + hh * (19372 / 6561 * k1[i] - 25360 / 2187 * k2[i] + 64448 / 6561 * k3[i] - 212 / 729 * k4[i])
        rhs(yt, P, k5)
        for i in range(n): yt[i] = Y[i] + hh * (9017 / 3168 * k1[i] - 355 / 33 * k2[i] + 46732 / 5247 * k3[i] + 49 / 176 * k4[i] - 5103 / 18656 * k5[i])
        rhs(yt, P, k6)
        for i in range(n): yn[i] = Y[i] + hh * (35 / 384 * k1[i] + 500 / 1113 * k3[i] + 125 / 192 * k4[i] - 2187 / 6784 * k5[i] + 11 / 84 * k6[i])
        rhs(yn, P, k7)
        e = 0.0
        for i in range(n):
            ei = hh * (71 / 57600 * k1[i] - 71 / 16695 * k3[i] + 71 / 1920 * k4[i] - 17253 / 339200 * k5[i] + 22 / 525 * k6[i] - 1 / 40 * k7[i])
            e += (ei / (atol + rtol * max(abs(Y[i]), abs(yn[i])))) ** 2
        e = sqrt(e / n)
        fac = min(5.0, max(0.2, 0.9 * (e + 1e-16) ** -0.2))
        if e > 1.0:
            h = hh * fac
            continue
        h = max(h, hh * fac) if hh < h else hh * fac               # a step cut short for a frame keeps its size
        t += hh; Y[:] = yn; k1[:] = k7
        tl = tilt_deg(Y)
        if t <= 5.0: maxtilt = max(maxtilt, tl)
        if tl >= touch:                                            # fell: interpolate the touch time
            t -= hh * (tl - touch) / max(tl - tlp, 1e-12); status = 1
        if fps > 0 and (status == 1 or t >= kf / fps - 1e-12):
            frames[nf, 0] = t; frames[nf, 1:4] = Y[0:3]; frames[nf, 4:8] = Y[6:10] / sqrt((Y[6:10] ** 2).sum())
            frames[nf, 8] = abs(Y[12]) / (2 * np.pi); frames[nf, 9] = tl; nf += 1; kf += 1
        if status == 1: break
        tlp = tl
    if steps >= max_steps: status = -1
    return t, Y, status, frames[:nf], maxtilt


def rot(q):
    w, x, y, z = q
    return np.array([[1-2*(y*y+z*z), 2*(x*y-w*z), 2*(x*z+w*y)], [2*(x*y+w*z), 1-2*(x*x+z*z), 2*(y*z-w*x)],
                     [2*(x*z-w*y), 2*(y*z+w*x), 1-2*(x*x+y*y)]])


def setup(d, spin_rps=None, mu=0.3, c_rr=0.003, tilt0=4.0, v0=0.03, energy=1.0):
    """Parameter vector and launch state. Finger launch: limited by stem surface speed and by energy
    (energy < 1 = a weaker twist)."""
    tr = d.get('tip_r', TIP_R)                            # printed tip radius (printcheck.py), else the design value
    m, I3, L = d['m'], d['I3'], d['l'] - tr
    e = d.get('e', 0.0)                                   # centre of mass off the axis (imbalance of a real print), m
    P = np.array([m, d['I1'], I3, L, pivot_torque(m, mu, tr) / (m * G), design.AIR_SCALE * d['k_air'], d['k_arm'], mu, c_rr, e, tr])
    w0 = 2 * pi * spin_rps if spin_rps else min(FINGER_V / (design.grip_r(d) * 1e-3), sqrt(2 * FINGER_E * energy / I3))
    th = np.radians(180 - tilt0); q0 = np.array([np.cos(th / 2), np.sin(th / 2), 0, 0])   # tip down, tilted
    return P, np.r_[-rot(q0) @ [e, 0, L] + [0, 0, tr], v0, 0, 0, q0, 0, 0, -w0], w0


def spin_test(d, tilt0=4.0, v0=0.03, energy=1.0, tmax=900.0):
    """Spin time without writing frames (the reward in evolve.py). Returns (t, fall_rps, max tilt first 5 s)."""
    P, Y, _ = setup(d, tilt0=tilt0, v0=v0, energy=energy)
    t, Y, status, _, maxtilt = integrate(Y, P, 0.0, tmax, d['touch'], 0.0)
    return (t if status >= 0 else 0.0), abs(Y[12]) / (2 * pi), maxtilt


def run(d, out, spin_rps=None, tilt0=4.0, v0=0.03, tmax=1800, fps=240):
    P, Y, w0 = setup(d, spin_rps, tilt0=tilt0, v0=v0)
    info = dict(name=d.get('name'), mesh=d.get('mesh'), done=False, t=0.0, touch_deg=d['touch'], w0_rps=w0 / 2 / pi)
    f = open(out + '.bin', 'wb'); t0 = 0.0
    while t0 < tmax:
        t0, Y, status, frames, _ = integrate(Y, P, t0, min(t0 + 0.5, tmax), d['touch'], fps)
        frames.astype(np.float32).tofile(f); f.flush()
        info['t'] = t0; json.dump(info, open(out + '.json', 'w'))
        if status: break
    info['done'] = True; info['fall_rps'] = abs(Y[12]) / 2 / pi
    json.dump(info, open(out + '.json', 'w'))
    return info


if __name__ == '__main__':
    d = OLD if sys.argv[1] == 'old' else json.load(open(sys.argv[1]))
    spin = float(sys.argv[3]) if len(sys.argv) > 3 and sys.argv[3] != '-' else None
    kw = dict(tilt0=float(sys.argv[4]), v0=float(sys.argv[5])) if len(sys.argv) > 5 else {}
    r = run(d, sys.argv[2], spin, **kw)
    print('%s: launched at %.1f rev/s, fell after %.1f s (at %.1f rev/s)' % (sys.argv[2], r['w0_rps'], r['t'], r['fall_rps']))
