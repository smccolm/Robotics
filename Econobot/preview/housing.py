"""One open-bottom cover, in the left motor's local axle frame, dimensions in mm."""
from math import sqrt
from functools import lru_cache
import cadquery as cq

LAND = 5.0                         # shaft height measured from motor flats
BORE = 3.4
LENGTH = 10.
PITCH = .5
NUT_MAJOR, SCREW_MAJOR = 3.04, 2.94   # chosen M3 fit, mm
HEAD = 1.65
NUT_Z, NUT_H = 4., 2.4             # above plate
FLANGE = 7.4
BOLTS = [(x,y) for y in (24.35,47.1) for x in (-14.55,14.55)]
BACK, NOSE = 17.65, 53.8
WINDOW, SLOT = 11., 5.
MARK_Y, MARK_R, MARK_DEPTH = 22.45, 4.5, .30


def round_edges(part, test, radius):
    edges = [e for e in part.Edges() if test(e.Center(),e.BoundingBox())]
    assert edges, 'missing fillet edges'
    return cq.Workplane(obj=part).newObject(edges).fillet(radius).val()


def housing():
    # Start with one swept outline. The tangent roots run the full length of
    # each flange. All Z dimensions here are above the plate surface.
    x, r, w = 9.25, 1.65, 19.75
    u = r/sqrt(2)
    h = FLANGE
    shell = (cq.Workplane('XZ',origin=(0,NOSE,0)).moveTo(-w,0)
             .lineTo(w,0).lineTo(w,h).lineTo(x+r,h)
             .threePointArc((x+r-u,h+r-u),(x,h+r))
             .lineTo(x,16).lineTo(-x,16).lineTo(-x,h+r)
             .threePointArc((-x-r+u,h+r-u),(-x-r,h))
             .lineTo(-w,h).close().extrude(NOSE-BACK).val())
    # The crown follows the encoder and settles into the gearbox roof.
    roof = (cq.Workplane('YZ',origin=(-23,0,0)).moveTo(15,-1)
            .lineTo(15,15.6).lineTo(28,15.6)
            .bezier([(31,15.6),(32,15.6),(35,12.7),(36,12.7),(39,12.7)],includeCurrent=True)
            .lineTo(56,12.7).lineTo(56,-1).close().extrude(46).val())
    shell = shell.intersect(roof)
    shell = round_edges(shell,lambda p,b: abs(abs(p.x)-w)<.001 and b.zlen>7,6.)
    shell = round_edges(shell,lambda p,b: abs(abs(p.x)-x)<.001 and p.z>12 and b.ylen>1,2.0)
    shell = round_edges(shell,lambda p,b: abs(p.z-h)<.001 and abs(p.x)>18 and b.ylen>5,1.05)
    shell = round_edges(shell,lambda p,b: abs(p.z)<.001,.42)

    # Straight-pull tooling. Keep the overhanging board and end cap clear
    # throughout the drop, and bear on the can between the PCB and gears.
    pocket = (cq.Workplane('YZ',origin=(-6.22,0,0)).moveTo(20.18,-1)
              .lineTo(20.18,10.45).lineTo(29.2,10.45).lineTo(30.1,10)
              .lineTo(41.8,10).lineTo(42.7,10.45).lineTo(52.18,10.45)
              .lineTo(52.18,-1).close().extrude(12.44).val())
    rear = (cq.Workplane('XY',origin=(0,24.29,-1)).rect(14.18,8.22).extrude(14.45)
            .edges('|Z').fillet(.32).val())
    # An open rear scallop exposes the plug grip and its straight insertion path.
    access = (cq.Workplane('XY',origin=(0,18.85,7.45)).rect(WINDOW,14.1)
              .extrude(12).edges('|Z').fillet(1.55).val())
    # Inverted U clears the 4 mm stationary boss as well as the moving D-shaft.
    relief = (cq.Workplane('XZ',origin=(0,55,0)).moveTo(-SLOT/2,-1)
              .lineTo(-SLOT/2,LAND).threePointArc((0,LAND+SLOT/2),(SLOT/2,LAND))
              .lineTo(SLOT/2,-1).close().extrude(4).val())
    shell = shell.cut(pocket,rear,access,relief).clean()
    shell = round_edges(shell,lambda p,b: abs(p.y-NOSE)<.001 and
                        abs(p.x)<2.6 and p.z>1 and p.z<8,.38)
    shell = round_edges(shell,lambda p,b: abs(abs(p.x)-WINDOW/2)<.001 and
                        p.z>15 and b.ylen>1,.52)
    shell = round_edges(shell,lambda p,b: abs(p.y-BACK)<.001 and
                        abs(p.x)<5.6 and (abs(p.z-7.45)<.01 or 8<p.z<14),.46)
    for bx,by in BOLTS:
        bore = cq.Solid.makeCylinder(BORE/2,10,(bx,by,-1))
        nut = (cq.Workplane('XY',origin=(bx,by,NUT_Z)).polygon(6,5.85*2/sqrt(3))
               .extrude(5).edges('|Z').fillet(.16).val())
        shell = shell.cut(bore,nut)
    shell = round_edges(shell,lambda p,b: abs(p.z-FLANGE)<.001 and
                        any((p.x-a)**2+(p.y-bb)**2<12 for a,bb in BOLTS),.22)
    # Ease the plug entrance and underside without taking material off the
    # flat clamping land above the motor.
    shell = round_edges(shell,lambda p,b: abs(abs(p.x)-WINDOW/2)<.001 and
                        abs(p.y-20.18)<.001 and b.zlen>3,.42)
    shell = round_edges(shell,lambda p,b: b.zmax<.0001 and
                        abs(p.x)<7.5 and 19<p.y<53,.35)
    assert shell.isValid() and len(shell.Solids()) == 1
    return shell


def button():
    # Socket button head, bearing plane at Z0, shaft grows upwards.
    head = (cq.Workplane('XZ').moveTo(0,0).lineTo(2.85,0).lineTo(2.85,-.25)
            .threePointArc((2.36,-1.1),(1.39,-HEAD)).lineTo(0,-HEAD)
            .close().revolve().val())
    tool = cq.Workplane('XY',origin=(0,0,-2)).polygon(6,4/sqrt(3)).extrude(1.45).val()
    return head.cut(tool)


def thread_tool(profile, z0, height, radius):
    # The Frenet frame keeps the axial section radial on the right-hand helix.
    helix = cq.Wire.makeHelix(PITCH,height,radius,center=(0,0,z0))
    return profile.close().sweep(helix,isFrenet=True).val()


@lru_cache
def nut():
    # M profile. The root flat spans P/8, the internal crest spans P/4.
    root = NUT_MAJOR/2
    crest = root-5*sqrt(3)*PITCH/16
    blank = (cq.Workplane('XY').polygon(6,11/sqrt(3)).extrude(NUT_H)
             .edges('not |Z').chamfer(.23).edges('|Z').fillet(.085).val())
    inner = crest-.045
    half = PITCH/16
    wide = half+(root-inner)/sqrt(3)
    profile = (cq.Workplane('XZ',origin=(0,0,-PITCH))
               .polyline([(root,-half),(root,half),(inner,wide),(inner,-wide)]))
    tool = thread_tool(profile,-PITCH,NUT_H+2*PITCH,root)
    # Start and end the sweep inside extended stock. Cutting a helix across
    # an existing circular edge can leave an uncut cylinder in OpenCascade.
    tap = cq.Solid.makeCylinder(crest,NUT_H+4*PITCH,(0,0,-2*PITCH)).fuse(tool)
    entries = [cq.Solid.makeCone(crest+.4,crest-.05,.45,(0,0,z),(0,0,sign))
               for z,sign in [(-.05,1),(NUT_H+.05,-1)]]
    return blank.cut(tap).cut(*entries).clean()


@lru_cache
def bolt():
    # Same pitch and phase as the nut. Centre the rounded external root
    # half a turn from the internal root, extending the tool past both ends.
    crest = SCREW_MAJOR/2
    blank = cq.Solid.makeCylinder(crest,LENGTH+4*PITCH,(0,0,-2*PITCH))
    sharp = crest-7*sqrt(3)*PITCH/16
    radius = sqrt(3)*PITCH/12
    tangent = sharp+1.5*radius
    outer = crest+.03
    half = (outer-sharp)/sqrt(3)
    start = -PITCH/2
    profile = (cq.Workplane('XZ',origin=(0,0,start)).moveTo(outer,-half)
               .lineTo(tangent,-PITCH/8).threePointArc((sharp+radius,0),(tangent,PITCH/8))
               .lineTo(outer,half))
    tool = thread_tool(profile,start,LENGTH+PITCH,outer)
    trim = (cq.Workplane('XY').circle(crest+.1).extrude(LENGTH)
            .edges('>Z').chamfer(.43).val())
    shank = blank.cut(tool).intersect(trim)
    return button().fuse(shank).clean()
