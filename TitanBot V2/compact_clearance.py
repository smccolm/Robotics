"""Independent tread-to-rim inspection of each assembled STEP half, millimetres."""
from concurrent.futures import ProcessPoolExecutor
from hashlib import sha256
from OCP.BRepExtrema import BRepExtrema_DistShapeShape
from deck import FAB, OUT, save, table
from compact_roller import load
from mecanum_cad import O,Y
from wheel_process import HANDS, spin


def measure(job):
    hand,half=job
    name="Rim-"+half+"-"+HANDS[hand]
    rim=load(name)
    tread=load("O05")
    data=[]
    for i in range(9):
        for shift in ((0.,-.08,.08) if i==0 else (0.,)):
            part=tread.translate((0,0,shift)).rotate(O,Y,45*hand).translate((0,24.8,0))
            dist=BRepExtrema_DistShapeShape(spin(part,i).wrapped,rim.wrapped)
            assert dist.IsDone()
            gap=dist.Value()
            # A rigid translation of length a reduces distance by at most a.
            # Full radial symmetry of the tread exterior also covers spinning.
            bound=gap-(.08 if shift==0 else 0)
            xyz=dist.PointOnShape2(1).Coord()
            print(name,i+1,shift,round(gap,6),round(bound,6),flush=True)
            assert bound>=1.0,(name,i+1,shift,gap,xyz)
            data.append([name,i+1,shift,round(gap,6),round(bound,6),*[round(p,5) for p in xyz]])
    return data


def check():
    jobs=[(h,half) for h in HANDS for half in ("Inner","Outer")]
    with ProcessPoolExecutor(4) as pool:
        rows=[r for part in pool.map(measure,jobs) for r in part]
    table(OUT/"compact-clearance.csv","rim roller shift_mm gap_mm lower_bound_mm x_mm y_mm z_mm".split(),rows)
    files=[FAB/"O05.step",*sorted(FAB.glob("Rim-*.step"))]
    result=dict(files={p.name:sha256(p.read_bytes()).hexdigest() for p in files},
                float_mm=.08,minimum_mm=1.,count=len(rows),nominal_mm=min(r[3] for r in rows if not r[2]),
                lower_bound_mm=min(r[4] for r in rows),csv=sha256((OUT/"compact-clearance.csv").read_bytes()).hexdigest())
    save("compact-clearance.json",result)
    print(result)


if __name__=="__main__":check()
