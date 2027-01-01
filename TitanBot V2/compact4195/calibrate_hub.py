"""Fit AX trims from a slow indexed turn, checking the independent return."""
import csv
import sys
import numpy as np
from .hub import COUNTS, sector

# Physical plug order on the front, then rear axle decoder.
ORDER = ("FR", "FL", "RL", "RR")


def fit(station, rows):
    if station not in ORDER or len(rows)<3:
        raise ValueError("Missing station or samples")
    samples=np.asarray(rows,dtype=float)
    if samples.ndim!=2 or samples.shape[1]!=3 or not np.isfinite(samples).all():
        raise ValueError("Expected reference degrees and two signed ADC readings")
    deg=samples[:,0]-samples[0,0]
    raw=samples[:,1:]
    if np.any(abs(raw)>=32767) or np.any(raw!=np.trunc(raw)):
        raise ValueError("Invalid or clipped ADC data")
    peak=int(np.argmax(deg))
    if (abs(deg[peak]-360)>.1 or abs(deg[-1])>.1 or np.max(abs(np.diff(deg)))>5 or
        np.any(np.diff(deg[:peak+1])<0) or np.any(np.diff(deg[peak:])>0)):
        raise ValueError("Index one forward and one reverse turn at <=5 degree steps")

    # The separate index reference allows uneven dwell and arbitrary polar phase.
    angle=np.deg2rad(deg)
    basis=np.column_stack((np.ones_like(angle),np.cos(angle),np.sin(angle)))
    coeff=np.linalg.lstsq(basis[:peak+1],raw[:peak+1],rcond=None)[0]
    offsets=np.rint(coeff[0]).astype(int)
    u,v=coeff[1:].T
    gain=np.linalg.norm(v+u/67)
    scale=np.linalg.norm(u-v/67)
    if min(scale,gain)<1000:
        raise ValueError("Missing field axis")
    ratio=round(256*gain/scale)
    if not 256<=ratio<=1024 or np.any(abs(offsets)>32767):
        raise ValueError("Implausible field ellipse")

    u,v=(raw-offsets).T
    x=np.trunc((u-np.trunc(v/67))*ratio/256).astype(int)
    y=((v+np.trunc(u/67))*(1 if station[1]=="L" else -1)).astype(int)
    mag=np.hypot(x,y)
    if mag.min()<10000 or mag.max()>29000:
        raise ValueError("Outside decoder field range")
    # Remove only the constant phase of the forward calibration. Apply exactly
    # those coefficients to the return stroke, including across angle wrap.
    err=np.arctan2(y,x)-angle
    zero=np.angle(np.exp(1j*err[:peak+1]).mean())
    worst=np.max(abs(np.rad2deg(np.angle(np.exp(1j*(err-zero))))))
    if worst>=180/COUNTS:
        raise ValueError(f"Direction or angle error ({worst:.2f} degrees)")
    sectors=np.array([sector(int(a),int(b)) for a,b in zip(x,y)])
    steps=(np.diff(sectors)+COUNTS//2)%COUNTS-COUNTS//2
    if np.any(steps[:peak]<0) or np.any(steps[peak:]>0) or steps[:peak].sum()!=COUNTS or steps.sum()!=0:
        raise ValueError("Check chatter and endpoint indexing away from sector boundaries")
    return (int(offsets[0]),int(offsets[1]),ratio),float(worst)


def calibrate(path):
    traces={k:[] for k in ORDER}
    with open(path,encoding="utf-8-sig",newline="") as f:
        for r in csv.DictReader(f):
            traces[r["station"]].append((float(r["angle_deg"]),int(r["x"]),int(r["y"])))
    return {k:fit(k,v) for k,v in traces.items()}


if __name__=="__main__":
    results=calibrate(sys.argv[1])
    for station,(values,err) in results.items():
        print(f"{{{values[0]}, {values[1]}, {values[2]}}},  // {station}, max error {err:.3f} deg")
