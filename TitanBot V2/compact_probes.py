"""BE. Compact AF probe heads and paired axial exits, in assembly mm."""
from paired_route import DY
from thermal_route import POINTS

JACKET=.08
PITCH=.28
HALF=1.15
RADIUS=.25
PN="223Fµ5183"


def centre(i):
    """Same lead material, body and bonded height at both driver pickup points."""
    ix=i%5
    x,y,z=POINTS[ix]
    # Share the underside regulator package symmetrically. Its flat
    # spans y=-0.941 to 2.211. The legacy Q4 bond overhung the edge.
    delta=(.68 if i==4 else -.68) if ix==4 else (DY[ix] if i>=5 else 0)
    return x,y+delta,z+(-.0002,-.0002,.8,.8,0.)[ix]


def run(i,channel,x,y):
    cx,cy,z=centre(i)
    side=1 if channel==1 else -1
    a=cx+HALF
    b=cy+side*PITCH/2
    if i%5<2:
        h=53.95 if i<5 else 52.65
        turn=a+2.1
        path=[(turn,b,z),(turn,b,h),(61,y,h),(x,y,h)]
        cuts=[1.3,1.3,1.65,1.65]
    else:
        h=50.45 if i<5 else 49.55
        pitch={2:-21.865,3:23.135,4:.635}[i%5]
        lane=pitch+(2.54 if i<5 else 0)+side*.45
        path=[(a+1.5,b,z),(a+3.2,b+side*.22,h),(-92,lane,h),(-86,lane,h),(x,y,h)]
        cuts=[.86,1.15,1.1,1.6,1.6]
    return [(a,b,z),*path,(x,y,46)],cuts


def link(x,y,fine):
    """Solid tinned through-link with fillets at the two exposed faces."""
    import cadquery as cq
    # Q01 J2-J11 use 30TCW25. The four J1 lines use 26TCW25.
    r,low,high,h=(.127,.365,.370,.22) if fine else (.202,.755,.625,.33)
    stem=cq.Solid.makeCylinder(r,5.6,(x,y,43.85))
    lower=cq.Solid.makeCone(low,r,h,(x,y,44.4),(0,0,-1))
    upper=cq.Solid.makeCone(high,r,h,(x,y,49.035),(0,0,1))
    return stem.fuse(lower,upper).clean()


def bodies():
    """Fitted sensor envelopes and cured epoxy, including the curved interface."""
    import cadquery as cq
    for i in range(10):
        x,y,z=centre(i)
        driver=i%5<2
        bead=cq.Solid.makeCylinder(RADIUS,2*HALF,(x-HALF,y,z),(1,0,0))
        # Leave both ends of the package clear. Keep the adhesive 0.125 mm
        # from the axis so its curved surface supports a 120 degree arc.
        floor=z-RADIUS-.095 if driver else z+.125
        pad=cq.Solid.makeBox(2.,.60,.22 if driver else .225,(x-1.,y-.3,floor))
        bond=pad.cut(bead).clean()
        assert len(bond.Solids())==1 and bond.isValid()
        yield f"Thermal/Bead-{i}",bead,"#36c2be" if i>=5 else "#d08c3c"
        yield f"Thermal/Bond-{i}",bond,"#6b7174"
