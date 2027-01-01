"""Study 01, millimetres. X forward, Y left, floor at Z0. No E2 files are rebuilt."""
from pathlib import Path
import sys
import cadquery as cq
import housing as cover

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
import geometry as g

BASE_RATIO = 2830 / 1600  # Honda Canada, 2025 Accord SE, wheelbase / track
HALF_TRACK = g.CONFIG['track']
AXLE = HALF_TRACK * BASE_RATIO
Z = g.CONFIG['radius']
# Approximate bumper / axle stations read from the supplied side elevation.
# Scale *only* these ratios to the established axle spacing. The drawing's
# projected views have different scales and the purchased wheels stay 48 mm.
FRONT = round(2*AXLE*(172-75)/(459-172))
REAR = round(2*AXLE*(562-459)/(459-172))
WAIST, NECK = 93., 54.
THICK = 3.
TOP = Z - cover.LAND
UNDER = TOP - THICK


def holes():
    return [(a*AXLE+b*x,b*y) for _,a,b in g.STATIONS for x,y in cover.BOLTS]


def plate():
    # Wheel pockets are open at the sides. Every transition into a straight
    # segment is tangent. A broader curve across the nose distinguishes +X.
    h,w = NECK, WAIST
    outline = cq.Workplane('XY', origin=(0, 0, UNDER)).moveTo(0,w)
    for sign,overhang,depth in [(1,FRONT,41),(-1,REAR,29)]:
        def pt(x,y):
            return (sign*x, sign*y)
        def pocket(path, side):
            def xy(x,y):
                return pt(AXLE+side*x,side*y)
            return (path.lineTo(*xy(-44,w))
                .bezier([xy(-32,w),xy(-30,w-4),xy(-30,w-14)],includeCurrent=True)
                .lineTo(*xy(-30,h+9))
                .bezier([xy(-30,h+3),xy(-27,h),xy(-21,h)],includeCurrent=True)
                .lineTo(*xy(21,h))
                .bezier([xy(27,h),xy(30,h+3),xy(30,h+9)],includeCurrent=True)
                .lineTo(*xy(30,w-14))
                .bezier([xy(30,w-4),xy(32,w),xy(44,w)],includeCurrent=True))
        end = AXLE+overhang
        outline = (pocket(outline,1).lineTo(*pt(end-depth,w))
            .bezier([pt(end-.28*depth,w),pt(end,w*.78),pt(end,0)],includeCurrent=True)
            .bezier([pt(end,-w*.78),pt(end-.28*depth,-w),pt(end-depth,-w)],includeCurrent=True))
        outline = pocket(outline,-1).lineTo(*pt(0,-w))
    # The last side returns exactly to the first vertex.
    blank = outline.close().extrude(THICK).edges('not |Z').fillet(.48)
    # Leave the bottom face flat. Only the button screws pass through it.
    # The STEP's raised encoder lettering extends 0.10 below the metal flats.
    markup = [(a*AXLE, b*cover.MARK_Y) for _,a,b in g.STATIONS]
    return (blank.faces('>Z').workplane().pushPoints(holes()).hole(cover.BORE)
            .faces('>Z').workplane().pushPoints(markup)
            .hole(cover.MARK_R*2,cover.MARK_DEPTH).val())


def validate(stock,case):
    assert stock.isValid() and len(stock.Solids()) == 1
    # The other stations use the same motor and coupling on the same axis.
    # Both wheel hands are checked against the coupling below.
    motor = g.supplier('motor').rotate((0,0,0),(1,1,1),120).translate((0,24.5,Z))
    hub = g.coupling().rotate((0,0,0),(0,0,1),180).rotate((0,0,0),(1,0,0),-90).translate((0,HALF_TRACK,Z))
    grub = cq.Solid.makeCylinder(1.23,3.41,(0,HALF_TRACK-15.25,Z+1))
    local = stock.translate((-AXLE,0,0))
    shell = case.translate((0,0,TOP))
    # The mated six-way cable grip lies inside this prism. Sweep it straight
    # back from the connector face, with extra room around the grip.
    grip = cq.Solid.makeBox(8.6,16.4,3.2,(-4.3,4.,Z+4.1))
    pairs = [('plate / motor',local,motor), ('shaft / coupling',motor,hub),
             ('shaft / grub',motor,grub), ('coupling / grub',hub,grub)]
    for label,part in [('plate',local),('coupling',hub),('connector extraction',grip)]:
        pairs.append(('housing / '+label,shell,part))
    for lift in (0,.2,2.5,5,7.5,10,13,16):
        pairs.append((f'housing lifted {lift} / motor',shell.translate((0,0,lift)),motor))
    # Bound the shank against unthreaded parts by its full nominal diameter.
    # At the nut check the actual helical solids instead.
    nut,bolt = cover.nut(),cover.bolt()
    for part in (nut,bolt):
        assert part.isValid() and len(part.Solids()) == 1
    head = cover.button()
    for i,(x,y) in enumerate(cover.BOLTS):
        pin = g.hole(x,y,UNDER,1.5,cover.LENGTH)
        seated = nut.translate((x,y,TOP+cover.NUT_Z))
        pairs.extend([(f'nut {i} / seat',shell,seated),
                      (f'screw {i} / flange',shell,pin),
                      (f'screw {i} / motor',motor,pin),
                      (f'screw {i} / nut',seated,bolt.translate((x,y,UNDER)))])
        assert shell.distance(seated)<1e-5
    for i,(x,y) in enumerate(holes()):
        pairs.extend([(f'screw {i} / plate',stock,g.hole(x,y,UNDER,1.5,cover.LENGTH)),
                      (f'head {i} / plate',stock,head.translate((x,y,UNDER)))])
    for hand in 'LR':
        wheel = g.supplier(hand).Solids()
        bore = next(f._geomAdaptor().Cylinder().Location().Coord() for f in wheel[5].Faces()
                    if f.geomType()=='CYLINDER' and abs(f._geomAdaptor().Cylinder().Radius()-2)<.0001)
        mid = (wheel[1].BoundingBox().xmin + wheel[5].BoundingBox().xmax)/2
        for i in [1,5]:
            cheek = (wheel[i].translate((-mid,-bore[1],-bore[2])).rotate((0,0,0),(0,0,1),90)
                     .translate((0,HALF_TRACK,Z)))
            pairs.append((f'{hand} plate {i} / coupling',cheek,hub))
    for title,left,right in pairs:
        overlap = abs(left.intersect(right).Volume())
        assert overlap < 1e-5, (title,overlap)
    assert motor.distance(grub)<1e-5, 'set screw must seat on shaft flat'
    assert local.distance(motor)<1e-5 and local.distance(shell)<1e-5
    assert shell.distance(motor)<1e-5, 'roof must bear on the motor'
    assert cover.NUT_Z+cover.NUT_H < cover.LENGTH-THICK < cover.FLANGE
    # A single fastener is instanced sixteen times. Check intermediate
    # rotations too, including a half-pitch slide without rotation which
    # MUST interfere. A smooth oversized bore would fail the latter.
    seat = THICK+cover.NUT_Z
    travel = cover.LENGTH-seat
    threaded = nut.translate((0,0,seat))
    blocked = threaded.intersect(bolt.translate((0,0,-cover.PITCH/2))).Volume()
    assert blocked>.5, ('missing engagement',blocked)
    sweep = (0,.125,.25,.375,.625,1.25,1.75,2.375,2.875,3.625,4.375,5.25,5.75,6)
    assert sweep[-1]*cover.PITCH == travel
    for turns in sweep:
        moved = bolt.rotate((0,0,0),(0,0,1),-360*turns).translate((0,0,-turns*cover.PITCH))
        assert abs(threaded.intersect(moved).Volume())<1e-5, ('thread interference',turns)
    return dict(pairs=len(pairs),plugClearance=round(shell.distance(grip),4),
                housingMass=round(case.Volume()*g.CONFIG['density']/1000,2),
                underHead=UNDER-cover.HEAD,seat=round(local.distance(motor),5),
                shaftSlot=cover.SLOT,window=cover.WINDOW,boltCount=len(holes()),
                boltLength=cover.LENGTH,nutSeat=cover.NUT_Z,nutHeight=cover.NUT_H,markDepth=cover.MARK_DEPTH,
                thread=dict(pitch=cover.PITCH,hand='right',travel=travel,turns=travel/cover.PITCH,
                            nutMajor=cover.NUT_MAJOR,boltMajor=cover.SCREW_MAJOR,
                            samples=len(sweep),blockedVolumeMM3=round(blocked,5)))
