"""Screen one X01 digital trace with a contact held closed before startup."""

import argparse
import csv
import hashlib
import io
import json
import math
from pathlib import Path

import numpy as np
from window_study import delay_limits

HEADER = "time_us req delay bad safe power run pwm0 pwm1 pwm2".split()


def screen(path, time_us):
    if not math.isfinite(time_us) or time_us <= 0:
        raise ValueError("Positive channel timing uncertainty required")
    payload = Path(path).read_bytes()
    src = csv.reader(io.StringIO(payload.decode("utf-8-sig")))
    if next(src, []) != HEADER:
        raise ValueError("Use bench/contact-template.csv")
    data = np.asarray(list(src), dtype=float)
    if data.ndim != 2 or data.shape[1] != len(HEADER) or not np.isfinite(data).all():
        raise ValueError("Missing or non-finite samples")
    t, req, delay, bad, safe, power, run, *pwm = data.T
    if not np.isin(data[:,1:], [0,1]).all() or np.any(np.diff(t) <= 0):
        raise ValueError("Expect sampled digital states and increasing time")
    gap = max(np.diff(t),default=math.inf)
    if gap > 2 or time_us > 2:
        raise ValueError("Need 2 us or finer samples and timing budget")
    error = gap + 2 * time_us

    def interval(line):
        edges = np.flatnonzero(np.diff(line)) + 1
        if line[0] or line[-1] or len(edges) != 2:
            raise ValueError("Require a single full interval on REQ, DELAY, POWER and inverted SAFE")
        return t[edges]

    start, reset = interval(req)
    check, clear = interval(delay)
    on, off = interval(power)
    trip, release = interval(1-safe)
    if t[0] > start-1000 or reset-start < 100000 or t[-1] < reset+10000:
        raise ValueError("Record 1 ms baseline, 100 ms request and 10 ms reset")
    limits = delay_limits()
    issues = []
    if not np.all(bad[(t>=start) & (t<reset)]):
        issues.append("BAD not held throughout request")
    if not limits["start_min_ms"]*1000+error <= check-start <= limits["start_max_ms"]*1000-error:
        issues.append("DELAY outside startup screen")
    if abs(start-on)>error or abs(reset-clear)>error:
        issues.append("request timing")
    if min(trip,off)<check-error or max(trip,off)-check+error > 100:
        issues.append("late or premature trip")
    if abs(reset-release)>error:
        issues.append("latch did not hold through REQ")
    if run.any() or any(ch.any() for ch in pwm):
        issues.append("unexpected RUN or PWM")
    return dict(sha256=hashlib.sha256(payload).hexdigest(), samples=len(t),
                trip_after_delay_us=float(off-check), bound_us=float(off-check+error),
                findings=issues)


if __name__ == "__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("csv",type=Path)
    parser.add_argument("--time-us",type=float,required=True)
    args=parser.parse_args()
    result=screen(args.csv,args.time_us)
    print(json.dumps(result,indent=2))
    raise SystemExit(bool(result["findings"]))
