"""One reversible service timeline. Linear distances in mm, angle in turns."""
def ease(v):
    v=min(1,max(0,v))
    return v*v*(3-2*v)

def pose(t):
    cap=6.6*ease(t/.31)
    return dict(gate=90*ease(t/.27),pack=9*ease((t-.27)/.21)+92*ease((t-.48)/.52),
        turn4=cap/.7,cap=cap+45*ease((t-.31)/.31)+43*ease((t-.62)/.38),
        wheel=52*ease((t-.55)/.45))

def frames():
    return [pose(i/1000) for i in range(1001)]

def screen():
    path=frames()
    from math import cos,sin,radians
    from design import CONFIG
    gateGap=wheelGap=1e6
    for p in path:
        angle=radians(p['gate'])
        if p['pack']>0:assert p['gate']==90
        # Capsule centre segment starts at the fixed pivot. When the gate
        # swings outward it can never approach the bank more closely in Y.
        if p['gate']<90:
            d=49.9-3.7-46
        else:d=23.15-3.7-18.4
        gateGap=min(gateGap,d)
        # Lower bound over the whole arm, including the rounded tip. Wheel
        # barrel is inside this conservative full-width swept cylinder.
        dx=53-23.15-3.7-24.03
        dy=59.5-49.9-26*sin(angle)-3.7
        wheelGap=min(wheelGap,max(dx,dy))
        if p['wheel']>0:assert p['cap']-p['wheel']>10
        if p['cap']<=6.6:assert abs(p['cap']-.7*p['turn4'])<1e-7
    assert gateGap>.19 and wheelGap>2 and path[-1]['pack']>86 and path[-1]['wheel']==52
    return dict(samples=len(path),gateToPack=gateGap,gateToWheel=wheelGap,
        railSideGap=19.3-18.4,packToWheel=CONFIG['axle']-24.03-18.4,
        wheelToScrew=min(p['cap']-p['wheel']-10 for p in path if p['wheel']>0))
