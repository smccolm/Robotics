"""Re-import the installed Compact assembly. Check the 10 pickups and 24 links."""
from math import pi
import json
import numpy as np
from compact_audit import installed, route_hash, SENSORS
from compact_ends import spans
from compact_probes import centre, PN
from deck import OUT, FAB, save, read, table
from imu_fit import circular_bores
from pulse_scope import nets

SOURCES=("AWR_DRV8833","AWL_DRV8833","AG_L_Board","AG_S_Board","Base/R2849_silicon_1")


def tag(i):
    return ("P" if i<5 else "Q")+str(i%5)


def pin_map():
    deck,paired=nets("Deck"),nets("Paired")
    for row in read("electronics/deck/contacts.csv"):
        k=row["group"]
        if not (k.startswith("QT") or k=="TEMP"):continue
        pin=row["pin"]
        ref=row["ref"]+"."+pin
        n=int(k[2:])+2 if k!="TEMP" else 1
        other=f"J{n}.{pin}"
        net=row["net"]
        assert ref in deck[net] and other in paired[net],(ref,other,net)
        if n>1:
            i=n-2
            expected="T"+str(i) if pin=="1" else "GND"
            assert net==expected and f"NT{i}.{pin}" in deck[net]
            if pin=="1":assert f"U{1+i//5}.{1+i%5}" in paired[net]
        else:assert net==["V33","GND","SCL","SDA"][int(pin)-1]
        yield k+"."+pin,ref,other,net,float(row["x_mm"]),float(row["y_mm"])


def limits(obj):
    box=obj.BoundingBox()
    return np.array([[box.xmin,box.ymin,box.zmin],[box.xmax,box.ymax,box.zmax]])


def fit(fitted):
    record,parts=fitted
    bounds={n:limits(s) for n,s in parts.items()}
    names=list(bounds)
    lows,highs=np.array(list(bounds.values())).transpose((1,0,2))

    def verify_touch(name,mates):
        # Check every candidate in the box, including the declared mates.
        obj=parts[name]
        lo,hi=bounds[name]
        contacts=set()
        for j in np.nonzero(((lo<=highs+.0001)&(hi>=lows-.0001)).all(axis=1))[0]:
            k=names[j]
            if k==name:continue
            other=parts[k]
            if obj.distance(other)>1.e-5:continue
            contacts.add(k)
            overlap=abs(obj.intersect(other).Volume())
            if overlap>1.e-7:raise ValueError((name,k,overlap))
        if contacts!=set(mates):raise ValueError((name,contacts,mates))

    mounts=[]
    cables={w["name"]:w for w in json.loads((OUT/"af-wires.json").read_bytes())}
    probes=[]
    for i in range(10):
        case=SOURCES[i%5]
        pad=f"Thermal/Bond-{i}"
        tip=f"Thermal/Bead-{i}"
        key=tag(i)
        verify_touch(pad,[tip,case])
        verify_touch(tip,[pad,"Leads/"+key+"A","Leads/"+key+"B"])
        bead,bond=parts[tip],parts[pad]
        np.testing.assert_allclose(bounds[tip].mean(axis=0),centre(i),atol=2e-6)
        np.testing.assert_allclose(np.diff(bounds[tip],axis=0)[0],[2.3,.5,.5],atol=2e-6)
        faces=[f for f in bond.Faces() if f.geomType()=="CYLINDER"]
        assert len(faces)==1
        arc=faces[0].intersect(bead).Area()
        base=max((f for f in bond.Faces() if f.geomType()=="PLANE"),key=lambda f:f.Area())
        touch=base.intersect(parts[case]).Area()
        print(key,"seat mm2",round(arc,5),round(touch,5),flush=True)
        assert abs(arc-pi/3)<.00001 and abs(touch-1.2)<.00001
        a,b=(parts["Leads/"+key+k] for k in "AB")
        gap=a.distance(b)
        assert gap>=.11999
        mounts.append([key,case,round(touch,5),round(arc,5),round(bond.Volume(),6),round(gap,6)])
        for j in range(2):
            lead=key+"AB"[j]
            wire=cables[lead]
            _,jacket,end=spans(wire)
            insulated=sum(s.Length() for s in jacket)
            bare=sum(s.Length() for s in end)+2.02
            assert abs(bare-2.36)<1.e-6
            # Require an entire circular butt face against the exit, with
            # neither jacket turned through the side wall of the package.
            first=min((f for f in parts["Leads/"+lead].Faces() if f.geomType()=="PLANE"),
                      key=lambda f:abs(f.Center().x-bounds[tip][1,0]))
            area=first.intersect(bead).Area()
            assert abs(area-pi*.08**2)<1.e-6,(lead,area)
            probes.append([lead,SENSORS[i%5],PN,wire["awg"],wire["net"],wire["end"],
                           f"QT{i}.{j+1}",f"J{i+2}.{j+1}",f"U{1+i//5}.{1+i%5}" if j==0 else "GND",
                           round(insulated,3),round(bare,3),round(insulated+bare,3),round(wire["bend"],3),
                           round(jacket[0].Length(),3)])

    deck=circular_bores(parts["AF01"],44.4,46.)
    card=circular_bores(parts["Thermal/Q01"],47.4,49.)
    links=[]
    for k,ref,other,net,x,y in pin_map():
        terminal="Thermal/"+other.replace(".","-")
        name="Link_"+k
        verify_touch(name,["AF01",terminal])
        fine=k.startswith("QT")
        d1,d2=deck[x,y],card[x,y]
        assert (d1,d2)==((.45,.40) if fine else (1.05,.60))
        rod=parts[name]
        stem=[f for f in rod.Faces() if f.geomType()=="CYLINDER" and f.BoundingBox().zlen>4]
        assert len(stem)==1
        shaft=stem[0]._geomAdaptor().Cylinder()
        d=2*shaft.Radius()
        np.testing.assert_allclose([shaft.Location().X(),shaft.Location().Y(),d],
                                   [x,y,.254 if fine else .404],atol=1.e-6)
        lo,hi=bounds[name][:,2]
        np.testing.assert_allclose([lo,hi],[43.85,49.45],atol=1.e-5)
        faces=[f for f in rod.Faces() if f.geomType()=="PLANE"]
        areas=[]
        for z,mate,bore in ((44.4,"AF01",d1),(49.035,terminal,d2)):
            f=next(f for f in faces if abs(f.Center().z-z)<.00001)
            area=f.intersect(parts[mate]).Area()
            assert area>.19,(name,mate,area)
            areas.append(round(area,5))
        links.append([k,ref,other,net,"30TCW25" if fine else "26TCW25",round(d,3),5.6,d1,d2,
                      round((d1-d)/2,3),round((d2-d)/2,3),*areas])
    assert len(links)==24
    return dict(step=record["step"],source=route_hash(),links=links,mounts=mounts,probes=probes)


def run(fitted=None):
    data=fit(fitted or installed())
    table(OUT/"be-mounts.csv","pair surface seat_mm2 bead_mm2 bond_mm3 gap_mm".split(),data["mounts"])
    table(FAB/"probes.csv",("lead station part AWG net deck deck_link Q01 adc jacket_mm bare_mm "
                            "finished_mm bend_mm axial_exit_mm").split(),data["probes"])
    table(FAB/"probe-links.csv",("link deck Q01 net part wire_mm length_mm deck_bore_mm card_bore_mm "
                                 "deck_radial_mm card_radial_mm lower_mm2 upper_mm2").split(),data["links"])
    save("be-fit.json",data)
    print("Measured 10 bonds, 20 lead exits and 24 dual-board links")


if __name__=="__main__":run()
