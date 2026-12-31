"""AH06. Optional drop-in locator for a roof-down AH01, dimensions in mm."""
import math

import cadquery as cq
from deck import FAB, OUT, table
from mechanics import subassembly
from motor_cradle import STATIONS, export, seats, station
from cradle_register import common_volume

# Local origin is the virtual apex of the V. +Z points down toward the
# inverted roof. The handle stays clear even at the taller seat grade.
HALF, THICK, LAND = 2.10, 1.60, .45
ROOT3 = math.sqrt(3)
END = (HALF - LAND) / ROOT3
DEPTH = 4 / ROOT3  # Ø4 cylinder tangent to both 30 degree flanks
TRAVEL = 17.


def locator():
    section = [(-HALF,-14), (-HALF,END), (-HALF+LAND,END), (0,0),
               (HALF-LAND,END), (HALF,END), (HALF,-14)]
    blade = (cq.Workplane("XZ").polyline(section).close().extrude(THICK/2, both=True)
             .edges(cq.selectors.NearestToPointSelector((0,0,0))).fillet(.4))
    handle = (cq.Workplane("XZ").center(0,-22.5).rect(16,18).extrude(2, both=True)
              .edges("|Y").fillet(2).edges("not |Y").fillet(.45))
    for z in (-27,-24,-21,-18):
        bar = cq.Workplane("XY").box(11,4.9,1.2).edges("|Y").fillet(.55)
        handle = handle.union(bar.translate((0,0,z)))
    tool = handle.union(blade)
    assert tool.val().isValid() and len(tool.val().Solids()) == 1
    return tool.val()


def check():
    print(export(locator(), "AH06", True), flush=True)
    tool = cq.importers.importStep(str(FAB/"AH06.step")).val()
    rows = []
    for tag,(sx,hand,grade) in STATIONS.items():
        mount = cq.importers.importStep(str(FAB/(station(tag)+".step"))).val().translate((76.75*sx,0,3))
        height = 15.15 + grade*.025
        motor = (subassembly(3777,list(range(8))).rotate((0,0,0),(0,1,0),-90*sx)
                 .translate((60.4*sx,0,height))).val()
        origin = (71.65*sx,-10.45,height-DEPTH)
        def record(name, a, b):
            gap = a.distance(b)
            overlap = common_volume(a,b) if gap < 1.e-6 else 0.
            rows.append([tag,name,round(gap,6),round(overlap,8)])
        fork = tool.translate(origin)
        # The V is open toward the boss. Union of all lower blade positions
        # equals the seated nose plus a rectangular stem above its apex.
        # Bound the handle including ribs by its full swept box. Both solids
        # cover every height between first presentation and full withdrawal.
        stem = cq.Solid.makeBox(2*HALF,THICK,14+TRAVEL,(-HALF,-THICK/2,-14-TRAVEL))
        grip = cq.Solid.makeBox(16,4.9,18+TRAVEL,(-8,-2.45,-31.5-TRAVEL))
        sweep = cq.Compound.makeCompound([tool,stem,grip]).translate(origin)
        record("sweep_print",sweep,mount)
        record("sweep_gearbox",sweep,motor)
        # Both screws are initially loose. Sweep from 33 mm clear to head
        # contact, covering the return path as well.
        for j,name in enumerate(("foot","roof")):
            start = (81*sx,47.65*hand,seats(grade)[j])
            axis = (0,-hand,0)
            screw = cq.Solid.makeCylinder(1.25,63,start,axis)
            head = cq.Solid.makeCylinder(2.25,35.5,(start[0],hand*50.15,start[2]),axis)
            record(name+"_sweep",sweep,cq.Compound.makeCompound([head,screw]))
        # Sample continuous tangency with the movable case. Moving the fork
        # from one-sided to two-sided contact assumes the boss slides freely.
        for n in (-2,-1,0,1,2):
            dx = n*.1
            case = motor.translate((dx,0,0))
            record("slide_"+str(n),fork.translate((0,0,-abs(dx)/ROOT3)),case)
            if abs(n)==2:
                record("jam_"+str(n),fork,case)
        for sign in (-1,1):
            # Worst lateral play of a square nominal blade. Also check
            # a slightly wider offset, which the printed slot must reject.
            for step in (10,11):
                dx = sign*step*.01
                record("guide_"+str(sign*step),fork.translate((dx,0,0)),mount)
            align = fork.translate((sign*.10,0,0))
            case = motor.translate((sign*.10,0,0))
            record("both_faces_"+str(sign),align,case)
            for j,name in enumerate(("foot","roof")):
                start = (81*sx-sign*.06,14.65*hand,seats(grade)[j])
                screw = cq.Solid.makeCylinder(1.25,30,start,(0,-hand,0))
                record(name+"_motor_"+str(sign),screw,case)
                record(name+"_print_"+str(sign),screw,mount)
        print(tag,rows[-25:-21],flush=True)
    table(OUT/"ah-fork.csv",["station","check","gap_mm","clash_mm3"],rows)
    for tag,name,gap,vol in rows:
        assert (vol>1.e-6) == (name.startswith("jam_") or name in ("guide_-11","guide_11")), (tag,name,gap,vol)


if __name__ == "__main__":
    check()
