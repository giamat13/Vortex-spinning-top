"""Fit the model's two uncertain multipliers (air drag, tip friction) to real prints.

Data: spin times measured by hand with a finger launch (normal launch, wooden table).
  old top  (first top, perfectly modelled as an ideal body): 2:22 = 142 s
  Vortex V1 (as printed: mass and balance from the G-code):  2:35 = 155 s
Run: python calibrate.py   -> prints AIR_SCALE and PIVOT_SCALE to put in design.py
"""
import json, os
import numpy as np
from scipy.optimize import least_squares
import design
from simulate import OLD, spin_test
from printcheck import printed_props

REAL = {'old': 142.0, 'V1': 155.0}
CACHE = 'vortex_V1_printed_props.json'


def v1_printed():
    if not os.path.exists(CACHE):
        d, _ = printed_props('Vortex_V1.3mf', json.load(open('vortex_pre1-V2_props.json')))
        json.dump(d, open(CACHE, 'w'), indent=1)
    return json.load(open(CACHE))


def model_times(x):
    design.AIR_SCALE, design.PIVOT_SCALE = np.exp(x)
    return {'old': spin_test(OLD)[0], 'V1': spin_test(v1_printed())[0]}


if __name__ == '__main__':
    v1_printed()
    print('uncalibrated:', {k: round(v, 1) for k, v in model_times([0, 0]).items()}, 'real', REAL)
    f = lambda x: [np.log(model_times(x)[k] / REAL[k]) for k in REAL]
    r = least_squares(f, [0, 0], bounds=(np.log([0.3, 0.3]), np.log([3, 30])), diff_step=0.05)
    a, p = np.exp(r.x)
    print('AIR_SCALE = %.3f, PIVOT_SCALE = %.3f' % (a, p), '| fit', {k: round(v, 1) for k, v in model_times(r.x).items()})
    J = r.jac; print('sensitivity d log t / d log (air, pivot): old', np.round(-J[0], 2), 'V1', np.round(-J[1], 2))
