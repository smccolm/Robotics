"""Verify AF harness mapping and actual STEP contact chains at both ends.

The device interface table is kept separate from the routing generator.
Measurements are nominal and do not infer continuity inside supplier packages.
"""
import json
import zipfile
from hashlib import sha256

import cadquery as cq
import numpy as np

from compact_assembly import STEP, ZIP
from deck import ROOT, OUT, FAB, read, table, save
from pulse_scope import nets

MOTORS=("FL","FR","RL","RR")
SERVOS=("PAN","JAW_L","JAW_R")
SENSORS=("Right driver","Left driver","Logic regulator","Servo regulator","Motor regulator")
PORTS={"BLE":("VCC","GND","TX","RX"),"CAM":("V5","GND"),
       "FAN":("GND","V5","FAN_TACH"),"PING":("V5","TRIG5","ECHO5","GND")}


def manifest():
    deck,edge,encoder,paired=map(nets,("Deck","Edge","Encoder","Paired"))
    contacts={r["group"]+"."+r["pin"]:r for r in read("electronics/deck/contacts.csv")}
    rows={}
    def add(tag,g,a,b,signal,left,right,deck_pin=None):
        if deck_pin:
            c=contacts[deck_pin]
            pin=c["ref"]+"."+c["pin"]
            assert c["net"]==signal and pin in deck[signal],(tag,pin,signal)
        assert tag not in rows
        rows[tag]=dict(group=g,start=a,end=b,net=signal,from_parts=left,to_parts=right)
    for g in (*MOTORS,"ENCF","ENCR",*PORTS):
        for j in range(1,1+(2 if g in MOTORS else 4 if g.startswith("ENC") else len(PORTS[g]))):
            a=f"{g}.{j}"
            header=[k+a for k in ("Sleeve_","Core_","Terminal_","Pin_")]
            tag=g+str(j)
            path=["AZ_"+tag+"_B"]
            if g in MOTORS:
                side="AB"[j-1]
                b=g+"."+side
                net=g+"_OUT"+side
                driver="X32" if g[1]=="L" else "X37"
                assert driver+"."+str((10+j) if g[0]=="F" else (15-j)) in deck[net]
                path+=[g+"/TT_terminal_"+str(4-MOTORS.index(g))]
            elif g.startswith("ENC"):
                assert "J1."+str(j) in encoder[("A","GND","V33","B")[j-1]]
                net=(("ENC_FR" if g=="ENCF" else "ENC_RL"),"GND","V33",
                     ("ENC_FL" if g=="ENCF" else "ENC_RR"))[j-1]
                b="Sensor/"+a
                path+=["Base/Encoder_pad_J_"+str(j+(4 if g=="ENCF" else 0))]
            else:
                pin=PORTS[g][j-1]
                b=g+"."+pin
                net={"TX":"BLE_RX","RX":"BLE_TX","VCC":"V33"}.get(pin,pin)
                if g=="CAM":path=["AM_strand_"+pin,"AM_solder_"+pin+"_rear","AM_barrel_"+pin]
                else:path+=[{"BLE":"Base/BLE_module_1","FAN":"Base/Blower5015_1","PING":"Base/Sonar_board_1"}[g]]
            add(tag,g,a,b,net,header,path,a)
    for j,signal in enumerate(("PACK","GND"),1):
        tag="BAT"+str(j)
        a="BAT."+str(j)
        add(tag,"BAT",a,"XM."+signal,signal,["AZ_"+tag+"_A","AF01"],["PackLeads/XM_collar_1"],a)
    for group,port,signals in ((1,1,("GND","PWM_OE","SCL","SDA","V33")),(2,3,("VS","GND")),
                               (3,7,("LOOP",)),(4,None,("V5",))):
        for j,signal in enumerate(signals,1):
            a=f"AA{group}.{j}"
            if port:
                jp=f"J{port}.{j}"
                assert jp in edge[signal]
                b="PCA."+("RET" if (port,j)==(3,2) else signal)
                end="Servo/AA01_land_"+jp+"_1"
            else:
                # B31 is the external bias resistor. Its opposite lead is J2.
                assert "J2.1" in edge["PWM_OE"]
                b,end="ROE.1","ROE"
            path=[f"Servo/BA_bar_{j}",f"Servo/AA01_J3_post_{j}_1",f"Servo/BA_joint_{j}",end] if port==3 else [end]
            add(a,"Edge",a,b,signal,["AZ_"+a+"_A","AF01"],["AZ_"+a+"_B",*path],a)
    for i,g in enumerate(SERVOS):
        for j,signal in enumerate(("PWM"+str(i),"VOUT","GND")):
            tag=f"W{42+3*i+j:03}"
            jp=f"J{i+4}.{j+1}"
            assert jp in edge[signal]
            local="VS" if j==1 else signal
            path=["AZ_"+tag+"_B"] if not j else ["AK_"+g+"_"+s+"_"+local for s in ("tail","window","exit")]
            import servo_exits
            path.append(servo_exits.name(g,signal))
            add(tag,g,f"CH{i}.{j}",g+"."+local,signal,["AZ_"+tag+"_A","Servo/AA01_contact_"+jp+"_1"],path)
    for i in range(10):
        for j,signal in enumerate((f"T{i}","GND"),1):
            tag=("P" if i<5 else "Q")+str(i%5)+"AB"[j-1]
            assert f"QT{i}.{j}" in deck[signal] and f"J{i+2}.{j}" in paired[signal]
            b=f"NT{i}.{j}"
            add(tag,"NTC",SENSORS[i%5]+" "+tag,b,signal,[f"Thermal/Bead-{i}"],["AZ_"+tag+"_B","AF01"],b)
    add("RF","RF","S3.UFL","ANT.RPSMA","RF",["AQ_plug","AQ_socket"],["AQ_ferrule"])
    assert len(rows)==70
    return rows


def verify(runs):
    from current_assembly import layout
    from pan_route import route
    from coax import route as coax
    pins=layout()[0]["terminals"]
    deck={r["group"]+"."+r["pin"]:r for r in read("electronics/deck/contacts.csv")}
    expected=manifest()
    assert len(runs)==len(expected) and set(expected)=={w["name"] for w in runs}
    for w in runs:
        tag=w["name"]
        for k in ("start","end","net","group"):
            assert w[k]==expected[tag][k],(tag,k,w[k])
        g=w["group"]
        for side,j in (("start",0),("end",-1)):
            k=w[side].removeprefix("Sensor/")
            p=w["points"][j]
            if g=="RF":target=coax()[0][j]
            elif g=="CAM":target=route(int(tag[-1])-1,0)[j]
            elif g=="NTC" and not j:
                # Independent mounting centres from the board installation.
                from thermal_route import POINTS
                from paired_route import DY
                ix=int(tag[1])
                x,y,z=POINTS[ix]
                if ix==4:y=-.045 if tag.startswith("Q") else 1.315
                elif tag.startswith("Q"):y+=DY[ix]
                dz=(-.0002,-.0002,.8,.8,0.)[ix]
                target=[x+1.15,y+(.14 if tag[2]=="A" else -.14),z+dz]
                assert w["r"]==.08 and w["awg"]==38
                exit_vec=np.subtract(w["control"][1],w["control"][0])
                assert exit_vec[0]>.6 and np.linalg.norm(exit_vec[1:])<1e-6
            elif (j==0 and g not in SERVOS) or k.startswith("NT"):
                c=deck[k]
                z=46 if g in ("Edge","NTC") else 44.4 if g=="BAT" else 55.8 if g in ("BLE","FAN") else 34.6
                target=[float(c["x_mm"]),float(c["y_mm"]),z]
            elif tag.startswith("AA1."):
                # The bend finishes on a surface land, with an extended
                # horizontal end above the solder bed. Verify against the pad.
                x,y,z=pins[k]["point"]
                target=[x,y+.78,z+(.40 if tag=="AA1.1" else .25)+.11]
            elif k=="ROE.1":target=[52,29.21,61]
            elif j and g in SERVOS and w["net"].startswith("PWM"):
                from servo_exits import DROP
                target=np.subtract(pins[k]["point"],[0,0,DROP])
            else:target=pins[k]["point"]
            assert np.linalg.norm(np.subtract(p,target))<.0001,(tag,k,target,p)
            assert np.linalg.norm(np.subtract(p,w["control"][j]))<.0001,(tag,k)
    return expected


def installed():
    record=json.loads((OUT/"af-installed.json").read_bytes())
    if not STEP.exists() or sha256(STEP.read_bytes()).hexdigest()!=record["step"]:
        STEP.parent.mkdir(exist_ok=True,parents=True)
        with zipfile.ZipFile(ZIP) as archive:STEP.write_bytes(archive.read(STEP.name))
    assert sha256(STEP.read_bytes()).hexdigest()==record["step"]
    shapes={}
    for part,path,loc,_ in cq.Assembly.load(str(STEP)):
        key=path.split("/",1)[1]
        for prefix in ("Deck/","Bypass/","PanHead/","Terminations/"):key=key.removeprefix(prefix)
        assert key not in shapes,key
        shapes[key]=part.moved(loc)
    assert len(shapes)==record["items"]
    return record,shapes


def measure(runs,rows,shapes):
    bounds={}
    for key,shape in shapes.items():
        b=shape.BoundingBox()
        bounds[key]=([b.xmin,b.ymin,b.zmin],[b.xmax,b.ymax,b.zmax])
    low,high=np.array(list(bounds.values())).transpose(1,0,2)
    names=list(shapes)
    def nearby(lo,hi):
        return [names[i] for i in np.where(np.all((low<=hi+.0001)&(high>=lo-.0001),axis=1))[0]]
    count=0
    faults=[]
    for w in runs:
        n=w["name"]
        row=rows[n]
        print("Measuring",n,flush=True)
        lead="Leads/"+n
        for side,i,path in (("A",0,row["from_parts"]),("B",-1,row["to_parts"])):
            links=[lead]+path
            # Verify each mating pair including contacts beyond the visible jacket.
            gaps=[shapes[a].distance(shapes[b]) for a,b in zip(links,links[1:])]
            row["gap_"+side]=round(max(gaps),7)
            if max(gaps)>.0001:faults.append((n,side,"open",links,gaps))
            at=np.array(w.get("insulation",w.get("jacket",w["points"]))[i])
            local=shapes[lead].intersect(cq.Solid.makeBox(5,5,5,tuple(at-2.5)))
            assert local.Volume()>0,(n,side)
            check=[(lead,local,at-2.5,at+2.5)]
            for key in path[:1]+(["AZ_"+n+"_sleeve"] if side=="A" and w["group"] in SERVOS else []):
                if key.startswith("AZ_"):
                    check.append((key,shapes[key],*map(np.array,bounds[key])))
            for key,part,lo,hi in check:
                for k in nearby(lo,hi):
                    if k==key:continue
                    count+=1
                    if part.distance(shapes[k])>1.e-5:continue
                    overlap=abs(part.intersect(shapes[k]).Volume())
                    if overlap>1.e-5:faults.append((key,k,overlap))
            if side=="A" and w["group"] in SERVOS:
                sleeve=shapes["AZ_"+n+"_sleeve"]
                assert max(sleeve.distance(shapes[k]) for k in (lead,path[0]))<.0001
    return count,faults


def factory(shapes):
    """The two 18 AWG factory leads are already solids in the AE pack."""
    from current_assembly import layout
    old={w["name"]:w for w in layout()[0]["wires"]}
    lengths={w["wire"]:float(w["routed_mm"]) for w in read("fabrication/current/wires.csv")}
    rows={}
    count=0
    boxes={k:p.BoundingBox() for k,p in shapes.items()}
    for j,signal in enumerate(("PACK","GND"),1):
        tag="W00"+str(j)
        w=old[tag]
        assert (w["net"],w["start"],w["end"],w["awg"])==(signal,"BAT."+signal,"XF."+signal,18)
        body="PackLeads/"+tag
        left=[body+"_tail_0","Bay/Y22_Factory_pack_1"]
        right=[body+"_tail_1","PackLeads/XF_collar_1","PackLeads/XM_collar_1","Leads/BAT"+str(j)]
        row=rows[tag]={k:w[k] for k in ("group","start","end","name","points","net","awg")}
        row.update(mm=lengths[tag],from_parts=left,to_parts=right)
        for side,path in (("A",left),("B",right)):
            gaps=[shapes[a].distance(shapes[b]) for a,b in zip([body]+path,path)]
            row["gap_"+side]=round(max(gaps),7)
            assert max(gaps)<.0001,(tag,side,gaps)
        for key in (body,left[0],right[0]):
            part=shapes[key]
            b=part.BoundingBox()
            for name,other in shapes.items():
                if key==name:continue
                box=boxes[name]
                if any(getattr(b,ax+"max")+1.e-5<getattr(box,ax+"min") or
                       getattr(box,ax+"max")+1.e-5<getattr(b,ax+"min") for ax in "xyz"):continue
                count+=1
                if part.distance(other)<1.e-5:
                    overlap=abs(part.intersect(other).Volume())
                    # A factory core may extend into its own jacket. Retain
                    # the measured common volume separately for that interface.
                    if {key,name} in ({body,left[0]},{body,right[0]}):
                        row.setdefault("core_embed_mm3",{})[name if key==body else key]=round(overlap,8)
                        assert overlap<.01,(key,name,overlap)
                    else:assert overlap<1.e-5,(key,name,overlap)
    return rows,count


def route_hash():
    return sha256((OUT/"af-wires.json").read_bytes().replace(b"\r\n",b"\n")).hexdigest()


def run(fitted=None):
    runs=json.loads((OUT/"af-wires.json").read_bytes())
    rows=verify(runs)
    record,shapes=fitted or installed()
    pack,extra=factory(shapes)
    from servo_exits import verify_exits
    verify_exits(runs,rows,shapes)
    count,faults=measure(runs,rows,shapes)
    rows.update(pack)
    count+=extra
    assert not faults,faults
    write_schedule(rows,record,count)


def write_schedule(rows,record,count):
    schedule=[]
    for tag,row in rows.items():
        for side,k,parts in (("A","start","from_parts"),("B","end","to_parts")):
            schedule.append([tag,side,row[k],row["net"]," > ".join(row[parts]),row["gap_"+side]])
    table(FAB/"terminations.csv",["id","side","terminal","signal","interfaces","max_gap_mm"],schedule)
    save("az-check.json",dict(step=record["step"],checks=int(count),endpoints=len(schedule),wires=rows,
         source=route_hash()))
    print(len(schedule),"ends",count,"proximity checks")

if __name__=="__main__":run()
