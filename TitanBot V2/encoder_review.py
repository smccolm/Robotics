"""Offline comparison of encoder placement using the committed Compact demo."""
import csv
from hashlib import sha256
import json
from math import tau
from pathlib import Path

import numpy as np
import mecanum

OUT = Path(__file__).resolve().parent/"results"
OPTIONS = [
    ("Installed optical, simulated sign", "optical", 20),
    ("hypothetical second optical phase", "shaft", 80),
    ("Lee 4195, assumed zero gear lash", "shaft", 48*3*4),
    ("Pololu 5135, assumed zero gear lash", "shaft", 51.45*12),
    ("FIT0450, published pulse convention, zero gear lash", "shaft", 960),
    ("Nulllab 90:1, x4, assumed zero gear lash", "shaft", 90*12*4),
    ("32-pole Hall ring x4", "hub", 16*4),
    ("higher resolution target", "hub", 256),
]


def delta(a, k):
    return a[k:] - a[:-k]


def quantized_mse(motion, actual, pitch):
    """Integrate squared displacement error over a uniform initial tick phase.

    The difference between two floor-quantized readings is either n counts
    or n+1. With fractional travel f, these occur with probability 1-f and f.
    This holds for either sign and an ideal counter with no missed edges.
    """
    f = (motion/pitch) % 1
    return (motion-actual)**2 + pitch**2*f*(1-f)


def compare():
    raw = (OUT/"compact-demo.json").read_bytes()
    demo = json.loads(raw)
    assert demo["model"] == json.loads((OUT/"af-model.json").read_bytes())["sha256"]
    rows = demo["frames"]
    dt = round(demo["dt"]*1000)
    assert np.all(np.diff([r["ms"] for r in rows]) == dt)
    hub, shaft, ticks = (np.asarray([r[k] for r in rows]) for k in ("hubs","shafts","ticks"))
    assert hub.shape == shaft.shape == ticks.shape == (len(rows), 4)
    assert np.all(np.diff(ticks,axis=0) >= 0)
    span = np.ptp(hub-shaft,axis=0)
    result = dict(replay_sha256=sha256(raw.replace(b"\r\n",b"\n")).hexdigest(),
                  sample_ms=dt, frames=len(rows), radius_mm=mecanum.R,
                  span_deg=dict(zip(mecanum.LABELS,np.degrees(span).round(4).tolist())),
                  span_mm=dict(zip(mecanum.LABELS,(span*mecanum.R).round(4).tolist())),
                  max_abs_rpm=max(abs(x) for r in rows for x in r["rpm"]))
    cases = []
    for ms in (10,100,500,1000):
        assert ms % dt == 0
        k = ms//dt
        s,h,t = [delta(x,k) for x in (shaft,hub,ticks)]
        largest = np.unravel_index(abs(s-h).argmax(),h.shape)
        i,j = map(int,largest)
        result[f"worst_{ms}ms"] = dict(start_ms=i*dt, wheel=mecanum.LABELS[j],
            phase=rows[i]["phase"], shaft_mm=round(s[i,j]*mecanum.R,5),
            hub_mm=round(h[i,j]*mecanum.R,5), difference_mm=round(abs(s[i,j]-h[i,j])*mecanum.R,5))
        for name,site,cpr in OPTIONS:
            pitch = tau/cpr
            if site=="optical":
                # Current unsigned packets have no sign. Give the comparison
                # an artificial sign from net shaft travel for this interval.
                mse = (np.where(s < 0,-t,t)*pitch-h)**2
            else:
                mse = quantized_mse(h if site=="hub" else s,h,pitch)
            cases.append(dict(source=name, interval_ms=ms, samples=h.size,
                              counts_per_rev=round(cpr,4), pitch_mm=round(pitch*mecanum.R,5),
                              rms_hub_error_mm=round(np.sqrt(mse.mean())*mecanum.R,5)))
    return result,cases


def viewer(cases):
    demo = json.loads((OUT/"compact-demo.json").read_bytes())
    frames, phases = [], []
    for i, row in enumerate(demo["frames"]):
        if not i or phases[-1][1] != row["phase"]:
            phases.append([i, row["phase"]])
        frames.append([[round(a*mecanum.R,5),round(b*mecanum.R,5),t]
                       for a,b,t in zip(row["shafts"],row["hubs"],row["ticks"],strict=True)])
    table = []
    for name,site,cpr in OPTIONS:
        rms = [r["rms_hub_error_mm"] for r in cases
               if r["source"]==name and r["interval_ms"] in (100,1000)]
        table.append([name.split(",")[0],round(cpr,4),*rms])
    payload = dict(dt=round(demo["dt"]*1000),frames=frames,phases=phases,cases=table)
    template = (OUT.parent/"bench/encoder-view.html.in").read_text(encoding="utf8")
    return template.replace("__DRIVE_DATA__", json.dumps(payload,separators=(",",":")).replace("</","<\\/"))


if __name__=="__main__":
    report, data = compare()
    (OUT/"encoder-replay.json").write_text(json.dumps(report,indent=2)+"\n",encoding="utf8")
    with (OUT/"encoder-comparison.csv").open("w",newline="",encoding="utf8") as target:
        writer = csv.DictWriter(target,fieldnames=data[0],lineterminator="\n")
        writer.writeheader()
        writer.writerows(data)
    (OUT/"encoder-review.html").write_text(viewer(data),encoding="utf8")
