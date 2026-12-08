"""Fit the model's two uncertain multipliers (air drag, tip friction) to real prints.

Data: spin times measured by hand with a finger launch (normal launch, wooden table).
  old top  (first top, perfectly modelled as an ideal body): 2:22 = 142 s
  Vortex V1 (as printed: mass and balance from the G-code):  2:35 = 155 s
  Vortex pre4-V2 (as printed, rough wooden table, another launcher): 2:30 = 150 s  (smooth marble 2:43; same launcher: V1 2:20 on marble)
  Vortex V2 (printed as pre5-V2; user's launches, a different wooden table; not in the fit): wood 1:58, 1:57 (tilted), 2:06;
      smooth marble (type 1) 2:08, 2:18, 2:31, 1:59, 2:37, 2:42 (clean); rougher marble (type 2) 1:40, 1:39 (dirtier spot); smooth clean metal 2:20
Run: python calibrate.py   -> prints AIR_SCALE and PIVOT_SCALE to put in design.py
"""
import numpy as np
from scipy.optimize import least_squares
import design
from simulate import OLD, spin_test

REAL = {'old': 142.0, 'V1': 155.0, 'pre4-V2': 150.0}
# Fit on the two tops launched the reference way. pre4-V2 was launched by a less practised hand (the same hand got
# V1 only 140 s on smooth marble, pre4-V2 163 s), so it is a check, not part of the fit.
FIT = ['old', 'V1']
# printed models from the sliced P1S G-code (printcheck.py): beads, layer steps, printed tip, full inertia
V1_PRINTED = {"m": 0.0218875, "I1": 6.74648e-06, "I3": 1.30232e-05, "l": 0.00857672, "e": 1.60489e-05, "k_air": 1.06769e-08, "k_arm": 0.0, "touch": 10.2322, "r_stem": 2.50756, "tip_r": 0.000581587}
PRE4_V2 = {"m": 0.0126386, "I1": 3.74679e-06, "I3": 7.26184e-06, "l": 0.00838418, "e": 5.49092e-06, "k_air": 8.87007e-09, "k_arm": 0.0, "touch": 12.326, "r_stem": 1.41367, "r_grip": 3.5, "tip_r": 0.000275446}


def model_times(x):
    design.AIR_SCALE, design.PIVOT_SCALE = np.exp(x)
    return {'old': spin_test(OLD)[0], 'V1': spin_test(V1_PRINTED)[0], 'pre4-V2': spin_test(PRE4_V2)[0]}


if __name__ == '__main__':
    print('uncalibrated:', {k: round(v, 1) for k, v in model_times([0, 0]).items()}, 'real', REAL)
    f = lambda x: [np.log(model_times(x)[k] / REAL[k]) for k in FIT]
    r = least_squares(f, [0, 0], bounds=(np.log([0.3, 0.3]), np.log([3, 30])), diff_step=0.05)
    a, p = np.exp(r.x)
    print('AIR_SCALE = %.3f, PIVOT_SCALE = %.3f' % (a, p), '| fit', {k: round(v, 1) for k, v in model_times(r.x).items()})
    J = r.jac; print('sensitivity d log t / d log (air, pivot): old', np.round(-J[0], 2), 'V1', np.round(-J[1], 2))
