"""AT01. Straight tinned links through a carrier and two independently drilled boards."""
from itertools import product
import json
import cadquery as cq
import numpy as np
from ag_heat import layout,path
from deck import OUT,FAB,ROOT,PADS,table,layout as deck_layout


def check():
    deck_layout()
    carrier=cq.importers.importStep(str(FAB/"AF07.step")).val().translate((-102,0,46))
    mesh=json.loads((OUT/"af-model.json").read_bytes())["parts"]
    data=(FAB/"compact.bin").read_bytes()
    rows=[]
    for variant,y0 in (("L",-22.5),("S",22.5)):
        _,_,pads,holes,*_=layout(path(variant))
        card=cq.importers.importStep(str(FAB/"AG01.step")).val().translate((-98,y0,53))
        for j in range(2,6):
            pin=variant+"."+str(j)
            x,y=PADS[pin][1:3]
            o=pads["J1."+str(j)][0]
            np.testing.assert_allclose([x,y],[-98+o[0],y0-o[1]],atol=1.e-6)
            assert holes[o]==(1.05,True) and PADS[pin][4]==1.05
            n,=[p for p in mesh if p[0]=="Link_"+pin]
            v=np.frombuffer(data,"<u2",n[3]*3,n[7]).reshape(-1,3)*n[6]+n[5]
            np.testing.assert_allclose(np.linalg.norm(v[:,:2]-[x,y],axis=1),.405,atol=.0001)
            np.testing.assert_allclose([v[:,2].min(),v[:,2].max()],[43.6,55.2],atol=.0001)
            rod=cq.Solid.makeCylinder(.405,11.6,(x,y,43.6))
            a=carrier.distance(rod)
            b=card.distance(rod)
            assert min(a,b)>.11 and a>.70
            rows.append([pin,x,y,1.05,11.60,round(a,5),round(b,5),.8,round(55.2-53-1.5748,6)])
    table(OUT/"at-links.csv",("pin x y bore length support_gap card_gap deck_tail card_tail").split(),rows)


def align():
    """Bounded perturbations for a four-link row. Same samples at both diameters."""
    rng=np.random.default_rng(8020)
    n=2400
    row=np.array([[8.89,.635-2.54*j] for j in range(4)])
    seats=np.array([[8.001,6.731],[-8.001,-6.731]])
    xy=rng.uniform(-1,1,(n,1,2))
    # Residual yaw after seating the board flat. Separate cutter errors
    # at the two link patterns, screws and carrier threads.
    theta=rng.uniform(-1,1,(n,1))*np.deg2rad(.30)
    noise=rng.uniform(-1,1,(n,2,6,2))
    def rotated(a):
        return (np.cos(theta)[:,:,None]-1)*a+np.sin(theta)[:,:,None]*(a[:,::-1]*[-1,1])
    cases=[]
    for offset,drift,hole in product((.05,.12,.20),(.025,.050,.10),(1.05,1.00)):
        errors=xy*offset+rotated(np.vstack((row,seats)))+drift*(noise[:,0]-noise[:,1])
        delta=errors[:,:4]
        # Align by splitting the extremes on each axis. This is a measurable
        # assembly strategy, with no individual movement of the four holes.
        move=-(delta.max(1)+delta.min(1))*.5
        for d in (.68,.81):
            for method in ("fixed","loose","centered"):
                correction=move if method=="centered" else np.zeros_like(move)
                upper=errors+correction[:,None,:]
                radius=(hole-d)/2
                # Pre-soldered links are centered in the deck. Loose straight
                # links can instead split the mismatch between the two holes.
                factor=1. if method=="fixed" else .5
                wire=radius-factor*np.linalg.norm(upper[:,:4],axis=2).max(1)
                screw=(2.1844-1.6)/2-np.linalg.norm(upper[:,4:],axis=2).max(1)
                # 2.25 x 10.40 slot. Check flat sides and rounded ends.
                loc=row[None,:,:]+noise[:,1,:4,:]*drift+(1-factor)*upper[:,:4]
                edge=np.maximum(abs(loc-[8.89,-3.175])-[1.125-.65,5.2-.65],0.)
                gap=.65-d*.5-np.linalg.norm(edge,axis=2).max(1)
                margin=np.minimum(np.minimum(wire,screw),gap)
                cases.append([offset,drift,hole,d,method,n,int((margin>0).sum()),
                              int((wire<=0).sum()),int((screw<=0).sum()),int((gap<=0).sum()),
                              round(float(margin.min()),6)])
    table(OUT/"at-align.csv",("placement_xy drill_xy finished_d link_d method cases clear "
                              "wire_conflict screw_conflict slot_conflict worst_gap").split(),cases)


if __name__=="__main__":
    align()
    check()
