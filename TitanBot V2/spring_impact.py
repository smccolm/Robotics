"""Independent axial oscillator driven by a recorded, fully seated wheel trajectory."""

from ctypes import c_double as D, c_int as I, c_void_p as P
import numpy as np
import control

fn = control.API.wheel_response
fn.argtypes = [P, I, D, I, D, D, D, D, D, D, P, P]
fn.restype = I
MASS = 48.75  # moving hub, rollers, pins, caps and wheel hardware, grams


def solve(force, k, zeta, gap, p=0.0, rate=0.0, dt=1.0, h=0.01, keep=False, mass=MASS):
    a = np.ascontiguousarray(force, dtype=float)
    n = round(dt / h)
    if a.ndim != 1 or not n or abs(dt - n * h) > 1.0e-9:
        raise ValueError("force or sampling interval")
    out = np.empty(10)
    trace = np.empty((len(a) * n, 8)) if keep else None
    if (
        fn(
            a.ctypes.data,
            len(a),
            dt,
            n,
            mass,
            k,
            zeta,
            p,
            rate,
            gap,
            out.ctypes.data,
            trace.ctypes.data if keep else None,
        )
        != 1
    ):
        raise ValueError("invalid input or integration step")
    return out, trace
