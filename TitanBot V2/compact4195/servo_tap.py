"""AK-R inline bypasses. Local X runs along the power pair, positive Y to GND.

Murata RCE dimension W, lead style K1. Model the limiting body dimensions
and nominal leads. See Harness.md for the drawing and the formed dimensions.
"""
from functools import lru_cache

SITES = {"PAN": (118.65, 1., 77.1), "JAW_L": (128.65, 23., 47.1),
         "JAW_R": (128.65, -21., 47.1)}
BODY = (5.5, 7.5, 4.)  # L, W, T maxima
PITCH, DIAMETER = 5., .5
WINDOW = (3.35, 5.95)  # measured from the end of the servo's 4 mm pigtail
CENTRE = sum(WINDOW)/2
FREE_END = 6.6
BOOT = 3.8
INK, DIP, SEAL, TIN = "#ecf1e4", "#1668a1", "#252d36", "#c7ced5"


def attach(w):
    """Make PWM continuous up to the pigtail. Only the power pair has windows."""
    if w["group"] not in SITES:
        return
    if w["net"].startswith("PWM"):
        # The archived part AZ_Wxxx_B used to fill this trim separately.
        w["insulation"] = [*w["insulation"], w["points"][-1]]
        w["cutbacks"] = [w["cutbacks"][0], 0.]
    else:
        assert w["cutbacks"][1] == FREE_END
        w["window_mm"] = list(WINDOW)


def lettering(text, size, x, z):
    import cadquery as cq
    part = cq.Workplane("YZ").text(text, size, .012, font="Arial", kind="bold",
                                    combine=False).val()
    bb = part.BoundingBox()
    return part.translate((x, -(bb.ymin+bb.ymax)/2, z-(bb.zmin+bb.zmax)/2))


@lru_cache(None)
def geometry():
    import cadquery as cq
    L, W, T = BODY
    h = L/2
    foot = 5.8
    # Radius the dipped shoulders and bottom meniscus between the lead roots.
    profile = (cq.Workplane("YZ", origin=(-T/2, 0, foot)).moveTo(-h, 1)
               .threePointArc((-h+.293, .293), (-h+1, 0))
               .spline([(-.95, .12), (0, .36), (.95, .12), (h-1, 0)], includeCurrent=True,
                       tangents=[(1, 0), (1, 0)])
               .threePointArc((h-.293, .293), (h, 1)).lineTo(h, W-1.25)
               .radiusArc((h-1.25, W), -1.25).lineTo(-h+1.25, W)
               .radiusArc((-h, W-1.25), -1.25).close())
    body = profile.extrude(T).edges("not |X").fillet(.82).val()
    parts = [("C1", DIP, body),
             ("mark_226", INK, lettering("226", 1.64, T/2, foot+4.65)),
             ("mark_M2C", INK, lettering("M2C", 1.54, T/2, foot+3.04))]

    # The custom molded seal straddles the two windows. A flared neck follows
    # the splayed leads. The lower edge has two separate jacket entries.
    boot = (cq.Workplane("YZ", origin=(-BOOT/2, 0, 0)).moveTo(-1.93, 0)
            .threePointArc((-1, -.93), (-.22, -.506))
            .threePointArc((0, -.39), (.22, -.506))
            .threePointArc((1, -.93), (1.93, 0))
            .lineTo(1.93, .44).lineTo(3.06, 2.94).lineTo(3.06, 3.16)
            .radiusArc((2.55, 3.67), -.51).lineTo(-2.55, 3.67)
            .radiusArc((-3.06, 3.16), -.51).lineTo(-3.06, 2.94)
            .lineTo(-1.93, .44).close().extrude(BOOT)
            .edges("|X").fillet(.12).edges("not |X").fillet(.22).val())

    def cylinder(r, a, b, y):
        return cq.Solid.makeCylinder(r, b-a, (a, y, 0), (1, 0, 0))

    half = (WINDOW[1]-WINDOW[0])/2
    for sign, net, color in ((-1, "VS", "#c64023"), (1, "GND", "#252b33")):
        # Outside the encapsulation, retain the K1 inside crimp. Below that,
        # a smooth second offset brings the leads onto the 2 mm pair.
        points = [(1, .26), (1.12, .97), (2.32, 2.59), (PITCH/2, 3.34),
                  (PITCH/2, 4.15), (2.11, 4.93), (1.82, 5.48), (1.82, 6.1)]
        curve = cq.Edge.makeSpline([cq.Vector(0, sign*y, z) for y,z in points],
                                   tangents=(cq.Vector(0,0,1), cq.Vector(0,0,1)))
        lead = (cq.Workplane("XY", origin=(0, sign, points[0][1])).circle(DIAMETER/2)
                .sweep(cq.Wire.assembleEdges([curve])).val())
        # A tinned window with a solder meniscus at the lead, trimmed to the
        # actual wire. Keep both through conductors separate inside the seal.
        fillet = (cq.Workplane("XZ", origin=(0, sign, 0)).moveTo(-half, 0)
                  .lineTo(-half, .32).spline([(-.93,.35), (0,.48), (.93,.35), (half,.32)],
                  includeCurrent=True).lineTo(half, 0).close().revolve(360,(0,0),(1,0)).val())
        joint = fillet.cut(lead)
        boot = boot.cut(cylinder(.55, -2.1, 2.1, sign)).cut(lead)
        # Restore potting around the tinned portion where the jacket is absent.
        ring = cylinder(.55, -half, half, sign).cut(fillet).cut(lead)
        boot = boot.fuse(ring)
        parts.extend([("lead_"+net, TIN, lead.cut(body)), ("joint_"+net, TIN, joint),
                      ("tail_"+net, color, cylinder(.55, -CENTRE, -half, sign)),
                      ("exit_"+net, color, cylinder(.55, half, FREE_END-CENTRE, sign))])
    parts.append(("seal", SEAL, boot.clean()))
    for name, _, shape in parts:
        if not shape.isValid():
            raise ValueError("Invalid servo tap solid "+name)
    return parts


def hardware(add):
    for channel, (site, origin) in enumerate(SITES.items()):
        tag = "CH"+str(channel)
        for suffix,color,shape in [*geometry(), (tag+"_seal", "#c2ccd1", lettering(tag,1.36,BOOT/2,1.97))]:
            add("AK_"+site+"_"+suffix, "electronics", color, shape.translate(origin))
