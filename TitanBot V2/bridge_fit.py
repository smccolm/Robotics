"""Check both 2130 installations in the delivered STEP and routed AF01 AV."""
from hashlib import sha256
from math import pi
import json
from pathlib import Path
import re
from tempfile import TemporaryDirectory
from zipfile import ZipFile

import cadquery as cq
import numpy as np

from deck import ROOT,FAB,OUT,read,save,table
from compact_plane import artwork
from imu_fit import circular_bores
from bridge_card import TOP,SOURCE,DIGEST


def installed():
    package=FAB/"TitanBot-AF.zip"
    cache=ROOT/".cache"
    cache.mkdir(exist_ok=True)
    with TemporaryDirectory(dir=cache) as folder,ZipFile(package) as f:
        step=Path(f.extract("TitanBot-AF.step",folder))
        assert sha256(step.read_bytes()).hexdigest()==json.loads((OUT/"af-installed.json").read_bytes())["step"]
        selected={}
        for body,path,loc,_ in cq.Assembly.load(str(step)):
            key=path.split("/")[-1]
            if key.startswith(("AWL_","AWR_","Q02-","Bead-","Bond-","PDL","PDR","Link_PD","Bend_PD")) or key=="AF01":
                assert key not in selected
                selected[key]=body.moved(loc)
    return selected


def check():
    assert sha256(SOURCE.read_bytes().replace(b"\r\n",b"\n")).hexdigest()==DIGEST
    vendor=cq.importers.importStep(str(SOURCE)).val()
    bores=circular_bores(vendor,0,1.5748)
    assert len(bores)==16 and set(bores.values())=={1.016}
    _,pads,_=artwork()
    print("Loading the released assembly",flush=True)
    obj=installed()
    deck=obj["AF01"]
    deckholes=circular_bores(deck,44.4,46.)
    hw={r["id"]:r for r in read(FAB/"harness.csv")}
    gpio=dict(re.findall(r"PIN_(\w+) = (\d+);",(ROOT/"src/pins.h").read_text()))
    rows=[]
    seating=[]
    forms=[]
    assert not any(k.startswith(("PD","Link_PD","Bend_PD")) for k in obj)
    for side,ref,port,Y,slot in [("R","X37",1,-14,0),("L","X32",2,14,1)]:
        tag="AW"+side+"_"
        key="DRV"+side
        subset={k[len(tag):]:v for k,v in obj.items() if k.startswith(tag)}
        board=subset["card"]
        chips=[v for k,v in subset.items() if k.startswith(("component","DRV8833"))]
        holes=circular_bores(board,47,TOP)
        assert len(chips)==10 and len(holes)==16 and len(subset)==67
        assert abs(board.Volume()+sum(c.Volume() for c in chips)-vendor.Volume())<5e-6*vendor.Volume()
        contacts=[(deck,obj[f"Q02-{port}-Deck"]),(obj[f"Q02-{port}-Deck"],obj[f"Q02-{port}-Ceramic"]),
                  (obj[f"Q02-{port}-Ceramic"],obj[f"Q02-{port}-PCB"]),(obj[f"Q02-{port}-PCB"],board)]
        for i in (slot,slot+5):
            contacts.extend([(subset["DRV8833"],obj[f"Bond-{i}"]),(obj[f"Bond-{i}"],obj[f"Bead-{i}"])])
        for a,b in contacts:
            gap=a.distance(b)
            clash=sum(s.Volume() for s in a.intersect(b).Solids())
            assert gap<.00001 and clash<1e-6,(side,gap,clash)
            names=[next(n for n,v in obj.items() if v is s) for s in (a,b)]
            seating.append([*names,round(gap,6),round(clash,7)])
        bias=subset["bias"]
        legs=[subset["post_"+k] for k in ("SLP","SG")]
        other=[c for k,c in subset.items() if k not in ("bias","post_SLP","post_SG","fillet_SLP","fillet_SG",
                                                      "back_SLP","back_SG","card")]
        top_gap=min(bias.distance(c) for c in other)
        assert abs(top_gap-.85)<1e-5,top_gap
        np.testing.assert_allclose(bias.Center().toTuple(),[66.27,Y+5.08,51.05],atol=1e-5)
        for leg in legs:
            assert leg.distance(bias)<1e-6 and not leg.intersect(bias).Solids()
            assert min(leg.distance(c) for c in other)>.2
            length=leg.Volume()/(pi*.225**2)
            assert abs(length-(6.4+pi/2+4.92))<.00001
        forms.append([side,ref,"X36" if side=="L" else "X41",58.65,73.89,Y+5.08,15.24,51.05,
                      round(length,4),round(top_gap,4)])
        # 0J1615 bottom callouts transcribed independently by row. A drives
        # the front. The B row crosses pin 2 before pin 1.
        for j,label in enumerate("FLT SLP AIN1 AIN2 BIN2 BIN1 VMM SG BISEN AISEN AOUT1 AOUT2 BOUT2 BOUT1 VIN PG".split()):
            x,y=round(56.11+2.54*(j%8),4),Y+(5.08 if j<8 else -5.08)
            pad=key+"."+str(j+1)
            net,pos,r=pads[pad]
            assert pos==(x,y) and 2*r==deckholes[pos]==1.05 and holes[pos]==1.016
            assert bores[(1.27 if j<8 else 11.43,round(1.27+2.54*(j%8),4))]==holes[pos]
            land=subset["pad_"+label]
            assert land.distance(board)<1e-6
            row=[side,ref,j+1,label,x,y]
            if label in ("VMM","BISEN","AISEN"):
                assert net.startswith("unconnected-") and "post_"+label not in subset
                rows.append([*row,"open","","","","",""])
                continue
            want={"FLT":"FAULT_N","SLP":"SLEEP","VIN":"VM","SG":"GND","PG":"GND"}.get(label)
            route=""
            if want is None:
                corner=("F" if label[0]=="A" else "R")+side
                end="A" if label[-1]=="1" else "B"
                if "OUT" in label:
                    want=corner+"_OUT"+end
                    lead=hw[corner+label[-1]]
                    route=lead["from"]+" -> "+lead["to"]
                    assert pads[lead["from"]][0]==lead["signal"]==want and lead["to"]==corner+"."+end
                else:
                    want=corner+"_"+end
                    core="J1."+str(4+2*("FL","FR","RL","RR").index(corner)+int(end=="B"))
                    assert pads[core][0]==want
                    route=core+" GPIO"+gpio[want]
            assert net==want,(label,net,want)
            post=subset["post_"+label]
            fillet=subset["fillet_"+label]
            back=subset["back_"+label]
            b=post.BoundingBox()
            formed=label in ("SLP","SG")
            g,h=(.283,.300) if formed else (.188,.205)
            np.testing.assert_allclose([b.zmin,b.zmax,post.distance(board),post.distance(deck)],
                                       [43.65,51.275 if formed else 49.25,g,h],atol=1e-5)
            assert max(post.distance(fillet),fillet.distance(land),post.distance(back),back.distance(deck))<1e-6
            gap=min(fillet.distance(c) for c in chips)
            assert gap>0
            rows.append([*row,net,route,"" if formed else round(b.zlen,3),g,h,round(gap,5)])
    for pin,net in [("J3.8","FAULT_N"),("R3.1","FAULT_N"),("R3.2","V33"),("J1.12","ENABLE"),
                    ("Z1.5","ENABLE"),("Z2.1","SLEEP"),("PDL.1","SLEEP"),("PDR.1","SLEEP"),
                    ("PDL.2","GND"),("PDR.2","GND")]:
        assert pads[pin][0]==net
    assert gpio["ENABLE"]=="8" and gpio["FAULT_N"]=="40"
    table(OUT/"aw-pins.csv","side ref pad pin x_mm y_mm net connection post_mm card_gap_mm deck_gap_mm solder_package_mm".split(),rows)
    table(OUT/"aw-form.csv","side carrier empty_deck_ref sleep_x ground_x y pitch body_z leg_mm body_gap_mm".split(),forms)
    table(OUT/"aw-seats.csv","first second gap_mm interference_mm3".split(),seating)
    print("Contacts",len(rows),"seats",len(seating),"solder to component",min(r[-1] for r in rows if r[-1]))


if __name__=="__main__":check()
