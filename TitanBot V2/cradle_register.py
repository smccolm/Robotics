"""Measure the effect of gearbox play on both cross bolts in the four exported cradles."""
import cadquery as cq
from deck import FAB,OUT,table
from mechanics import subassembly
from motor_cradle import STATIONS,seats,station


def common_volume(a,b):
    return sum(s.Volume() for s in a.intersect(b).Solids())


def check():
    rows=[]
    for tag,(sx,hand,grade) in STATIONS.items():
        # Use the delivered print in its assembly frame. Preserve handedness
        # of the purchased case at the rear stations.
        path=FAB/(station(tag)+".step")
        mount=cq.importers.importStep(str(path)).val().translate((76.75*sx,0,3))
        motor=(subassembly(3777,[0,5,2,3,4,6,7]).rotate((0,0,0),(0,1,0),-90*sx)
               .translate((60.4*sx,0,15.15+grade*.025))).val()
        for dx in (-.21,-.20,0.,.20,.21):
            case=motor.translate((dx,0,0))
            overlap=common_volume(case,mount)
            if overlap>1.e-6:
                rows.append([tag,dx,round(overlap,8),None,None,None,None,None,"case"])
                continue
            # Actual side displacement in chassis X, with a straight screw.
            # A head can be toward or away from the displaced motor axis.
            for miss in (-.06,0.,.06):
                for j,name in enumerate(("foot","roof")):
                    probe=cq.Solid.makeCylinder(1.25,30.,(81*sx+miss,14.65*hand,seats(grade)[j]),(0,-hand,0))
                    wall,gear=probe.distance(mount),probe.distance(case)
                    clash=common_volume(case,probe) if gear<1.e-6 else 0.
                    rows.append([tag,dx,round(overlap,8),miss,name,round(wall,6),round(gear,6),
                                 round(clash,8),"bore" if clash>1.e-6 else "clear"])
        print(tag,len(rows),flush=True)
    table(OUT/"ah-register.csv",("station case_x_mm case_clash_mm3 screw_x_mm screw "
        "wall_gap_mm motor_gap_mm bore_clash_mm3 result").split(),rows)


if __name__=="__main__":check()
