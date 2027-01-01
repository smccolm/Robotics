"""Damper requirements only. No damping credit in the installed gate."""
import numpy as np
import csv
from . import landing as s

def study():
    rows=[]
    for c in (75.,150.,225.,300.,450.):
        for law in (False,True):
            angles=[-90,-80,-70,-65,-50,-40,-28,-20,-12,-4,-2,-.75,-.625,-.5,0,.5,2,5,8,15,45,80,90]
            tests=s.evaluate(angles,[-20,-19,-17.5,-17.25,-17,-15,-4,0,4,17,20],
                   "rib",nonlinear=law,damping=c)
            demand=s.summarize(tests)
            for mode in ("level","corner"):
                row=dict(c_N_s_m=c,nonlinear=law,mode=mode,**{k:a[0] for k,a in demand[mode].items()})
                rows.append(row)
                print(c,law,mode,*[round(row[k],3) for k in
                      ("inside_MPa","outside_MPa","compression","mount_N","stroke_mm")],flush=True)
    with (s.OUT/"isolation.csv").open("w",newline="") as f:
        w=csv.DictWriter(f,fieldnames=rows[0],lineterminator="\n")
        w.writeheader()
        w.writerows(rows)

def sweep(nonlinear):
    name="damped-nonlinear" if nonlinear else "damped-linear"
    s.write(name,s.evaluate(s.angles(),np.arange(-20,20.01,.5),"rib",nonlinear=nonlinear,damping=225.))

if __name__=="__main__":
    import sys
    if "--linear" in sys.argv:sweep(False)
    elif "--nonlinear" in sys.argv:sweep(True)
    else:study()

def axial_stiffness():
    """Could a shorter, stiffer mount keep the existing drive package?
    Keep radial travel independent. Closed-form gross stress assumes
    pure axial compression through the 6.2 mm neck.
    """
    rows=[]
    for k in (300.,3000.,10000.,30000.,120000.):
        for c in (0.,225.):
            for law in (False,True):
                data=s.evaluate([90.],[0.],"rib",mount=k,nonlinear=law,damping=c,
                                dt=.001,dx=.005)
                load=next(d for d in data if d["mode"]=="corner")
                result=dict(k_N_mm=k,c_N_s_m=c,nonlinear=law,
                  gross_compression_MPa=load["mount_N"]/(np.pi*3.1**2),**load)
                result.setdefault("stroke_mm",load["mount_N"]/k)
                rows.append(result)
                print(k,c,law,*[round(result[x],3) for x in ("stroke_mm","mount_N","outside_MPa")],flush=True)
    with (s.OUT/"axial.csv").open("w",newline="") as f:
        w=csv.DictWriter(f,fieldnames=rows[0],lineterminator="\n")
        w.writeheader()
        w.writerows(rows)
