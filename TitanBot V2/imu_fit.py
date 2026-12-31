"""Check supplied and exported 2862 bores, fasteners and service approach."""
import json
import math
import cadquery as cq
import numpy as np
from deck import FAB,OUT,layout,save,table
from imu_mount import AXIS,PINS,TOP,ORIGIN,SOURCE
from compact_plane import artwork


def circular_bores(body,low,high):
    holes={}
    for f in body.Faces():
        if f.geomType()!="CYLINDER":continue
        b=f.BoundingBox()
        cyl=f._geomAdaptor().Cylinder()
        if abs(cyl.Axis().Direction().Z())<.999 or abs(low-b.zmin)>.001 or abs(high-b.zmax)>.001:continue
        # The supplier splits each bore into two semicylinders.
        p=cyl.Location()
        k=round(p.X(),4),round(p.Y(),4),round(cyl.Radius()*2,4)
        holes[k]=holes.get(k,0.)+f.Area()
    return {(x,y):d for (x,y,d),area in holes.items()
            if abs(area-math.pi*d*(high-low))<.0001}


def check():
    layout()
    raw=cq.importers.importStep(str(SOURCE)).val()
    bores=circular_bores(raw,0,1.016)
    assert len(bores)==7,bores
    _,pads,_=artwork()
    assembled={path.split("/")[-1]:p.moved(loc) for p,path,loc,_ in cq.Assembly.load(str(FAB/"Deck.step"))
               if path.split("/")[-1].startswith("AV") or path.endswith("/AF01")}
    board=assembled["AV_board"]
    spacer=assembled["AV01"]
    deck=assembled["AF01"]
    holes=circular_bores(board,48.5,TOP)
    substrate=circular_bores(deck,44.4,46.)
    support=circular_bores(spacer,46,48.5)
    assert len(assembled)==42 and len(holes)==7
    pins=[]
    for i,(name,sy) in enumerate(PINS.items(),1):
        sx=3.81 if name=="SA0" else 1.27
        xy=round(sy+ORIGIN[0],4),round(ORIGIN[1]-sx,4)
        assert holes[xy]==bores[sx,sy]==1.016
        if i>4:
            assert xy not in substrate and "AV_link_"+name not in assembled
            pins.append([name,*xy,"open","",None,None,None,None])
            continue
        key="IMU."+str(i)
        net,pos,r=pads[key]
        assert xy==pos and net==("V33" if name=="VIN" else name)
        assert substrate[xy]==2*r==1.05 and support[xy]==1.52
        link=assembled["AV_link_"+name]
        b=link.BoundingBox()
        assert abs(b.zmin-43.65)<.0001 and abs(b.zmax-50.25)<.0001
        gap=[link.distance(p) for p in (deck,spacer,board)]
        np.testing.assert_allclose(gap,[.205,.44,.188],atol=.0001)
        top=assembled["AV_top_"+name]
        bottom=assembled["AV_bottom_"+name]
        assert max(link.distance(top),link.distance(bottom),bottom.distance(deck),
                   top.distance(assembled["AV_pad_"+name]))<.00001
        pins.append([name,*xy,"X53."+str(i),net,*np.round(gap,4),round(b.zlen,4)])
    table(OUT/"av-pins.csv","carrier x_mm y_mm deck net deck_gap_mm spacer_gap_mm module_gap_mm post_mm".split(),pins)
    assert holes[AXIS]==bores[17.78,10.16]==2.184 and substrate[AXIS]==support[AXIS]==2.5
    screw=assembled["AV_screw"]
    nut=assembled["AV_nut"]
    pairs=[]
    for a,b in ((screw,nut),(screw,board),(screw,spacer),(screw,deck),(nut,deck),(spacer,board),(spacer,deck)):
        gap=a.distance(b)
        clash=sum(x.Volume() for x in a.intersect(b).Solids()) if gap<1e-6 else 0.
        assert clash<.000001,clash
        names=[next(k for k,v in assembled.items() if v is s) for s in (a,b)]
        pairs.append([*names,round(gap,6),round(clash,8)])
    # Head and driver must miss every package throughout axial insertion.
    chips=[v for n,v in assembled.items() if n.startswith(("AV_package","AV_LIS","AV_LSM"))]
    access=cq.Solid.makeCylinder(1.9,55,(*AXIS,TOP))
    package=min(access.distance(c) for c in chips)
    assert len(chips)==19 and package>0.
    # Conservative rectangular keep-outs from the complete display mesh.
    # Nut driver fits before the deck is lowered onto the chassis.
    mesh=json.loads((OUT/"af-model.json").read_bytes())["parts"]
    neighbors={}
    for label,lo,hi in [
        ("module",[-42.06,10.45,48.50],[-29.36,30.77,50.716]),
        ("driver",[-33.8,11.09,TOP],[-30.,14.89,101.]),
        ("socket",[-35.4,9.49,30.],[-28.4,16.49,44.4])]:
        gaps=[]
        for n,_,_,_,_,p,d,*_ in mesh:
            if n.startswith("AV") or n=="AF01":continue
            distance=np.maximum(np.maximum(np.array(p)-hi,lo-(np.array(p)+np.array(d)*65535)),0.)
            gaps.append((float(np.linalg.norm(distance)),n))
        gap,n=min(gaps)
        neighbors[label]=[n,round(gap,5)]
        assert gap>0,(label,n)
    save("av-fit.json",dict(seats=pairs,nearest=neighbors,package_mm=round(package,5),
        head_mm=round(screw.BoundingBox().zmax-TOP,4),tip_mm=round(nut.BoundingBox().zmin-screw.BoundingBox().zmin,4)))
    print(pins,neighbors,package)


if __name__=="__main__":check()
