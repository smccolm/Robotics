"""BC. Electrical inspection of the 72 fitted runs, including both coax paths."""
from itertools import combinations,product
import json
import numpy as np
from compact_bus import lead
from collections import Counter
from deck import OUT,read,save,table
from pulse_scope import nets
from compact_power import peak
from ag_profile import SERVO,LOGIC

RETURNS={"nominal":(0.,0.),"AA1.1 open":(None,0.),"AA2.2 open":(0.,None),
         "AA2.2 +10 mΩ":(0.,.010),"AA2.2 +50 mΩ":(0.,.050)}
BANKS=("Pan","Right jaw","Left jaw","Even")


def interfaces():
    proof=json.loads((OUT/"az-check.json").read_bytes())
    ends={(e["id"],e["side"]):e for e in read("fabrication/compact/terminations.csv")}
    assert len(ends)==144
    deck,edge,encoder=map(nets,("Deck","Edge","Encoder"))
    contact={r["group"]+"."+r["pin"]:r for r in read("electronics/deck/contacts.csv")}
    runs={r["id"]:r for r in read("fabrication/compact/harness.csv")}
    assert len(runs)==70
    rows={}
    def board(label,net,name,xml):
        assert name in xml[net],(label,net,name)
        return label+" "+name,label+"/"+net
    def pad(name,net):
        r=contact[name]
        assert r["net"]==net
        return board("AF01",net,r["ref"]+"."+r["pin"],deck)
    for tag,r in proof["wires"].items():
        a,b,net,g=(r[k] for k in ("start","end","net","group"))
        for side,endpoint in [("A",a),("B",b)]:
            item=ends[tag,side]
            assert (item["terminal"],item["signal"])==(endpoint,net)
        if g!="pack":
            row=runs[tag]
            assert (row["from"],row["to"],row["signal"])==(a,b,net)
        # The graph ends at load terminals. No path through batteries,
        # motors, semiconductors, capacitors, pull resistors or NTCs.
        first,second=(a,"end/"+a),(b,"end/"+b)
        if g=="NTC":
            second=pad(b,net)
        elif g in ("JAW_L","JAW_R","PAN"):
            i,j=map(int,a[2:].split("."))
            first=board("AA01",net,f"J{i+4}.{j+1}",edge)
        elif g=="pack":
            second=(b,"XT30/"+net)
        elif g=="RF":
            # Test the cable with both RF devices disconnected.
            for path in ("centre","shield"):
                rows["RF."+path]=dict(lead=tag,signal="RF "+path,
                    probe_A=a+" "+path,probe_B=b+" "+path,
                    left=a+"/"+path,right=b+"/"+path)
            continue
        else:
            first=pad(a,net)
            if g=="BAT":
                second=(b,"XT30/"+net)
            elif g=="Edge" and tag!="AA4.1":
                dest={"AA1":1,"AA2":3,"AA3":7}[a[:3]]
                second=board("AA01",net,f"J{dest}.{a[-1]}",edge)
            elif g in ("ENCF","ENCR"):
                p=int(tag[-1])
                second=board(g,("A","GND","V33","B")[p-1],f"J1.{p}",encoder)
        rows[tag]=dict(lead=tag,signal=net,probe_A=first[0],probe_B=second[0],left=first[1],right=second[1])
    assert len(rows)==73
    return proof,rows


def sweep(rows):
    # Compare the partition of every terminal before and after one fault.
    # A test with physically independent ends has no pre-existing bonds.
    names=list(rows)
    pins=[rows[k][end] for k in names for end in ("left","right")]
    labels={v:i for i,v in enumerate(dict.fromkeys(pins))}
    copper=[labels[k] for k in pins]
    loose=list(range(len(pins)))
    def groups(base,mode="",i=-1,j=-1):
        parent=list(range(len(base)))
        def root(a):
            while parent[a]!=a:
                a=parent[a]
            return a
        def join(a,b):
            a,b=root(base[a]),root(base[b])
            if a!=b:parent[max(a,b)]=min(a,b)
        for n in range(len(names)):
            if mode=="open" and i==n:continue
            # Swapping A or B changes the same two pairings at the
            # boundary. Internal wire identity is not observable here.
            m=j if mode=="swap" and n==i else i if mode=="swap" and n==j else n
            join(n*2,m*2+1)
        if mode=="bridge":join(2*i,2*j)
        return tuple(root(n) for n in base)
    intact=groups(copper)
    isolated=groups(loose)
    masked=[]
    counts=Counter()
    for mode in ("open","bridge","swap"):
        tests=((n,-1) for n in range(len(names))) if mode=="open" else combinations(range(len(names)),2)
        for i,j in tests:
            counts[mode]+=1
            assert groups(loose,mode,i,j)!=isolated
            if groups(copper,mode,i,j)==intact:
                masked.append([mode,names[i],names[j] if j>=0 else ""])
    return dict(counts),masked


def current():
    result=[]
    for (case,fault),i,sv in product(RETURNS.items(),range(4),SERVO):
        v=peak(11.4,sv,LOGIC[1],i,return_test=fault)
        result.append([case,BANKS[i],sv,v["aa_load_A"],v["aa_logic_return_A"],
                       v["aa_power_return_A"],min(v["servos"]),v["pack_A"]])
    return [[round(v,7) if isinstance(v,float) else v for v in r] for r in result]


def readings():
    # De-energized two-board coupon. Reduce each ground sheet to its
    # resistance between the logic and power pads, with all other ports free.
    sheet=json.loads((OUT/"af-plane.json").read_bytes())["sheets"]["GND"]
    z=np.array(sheet["levels"][-1]["impedance"])
    drive=np.zeros(len(z))
    for k,s in zip(("AA1.1","AA2.2"),(1.,-1.)):
        drive[sheet["ports"].index(k)-1]=s
    deck=float(drive@z@drive)
    edge=json.loads((OUT/"aa-impedance.json").read_bytes())
    assert edge["negative"][0]=="PCA.RET"
    p=edge["negative"].index("PCA.GND")-1
    host=edge["negative_ohm"][p][p]
    wire={r["id"]:lead(int(r["AWG"]),float(r["nominal_mm"]))
          for r in read("fabrication/compact/harness.csv") if r["id"] in ("AA1.1","AA2.2")}
    rows=[]
    # Include a 0.5 mOhm barrel at each AF01 port, matching compact_bus.
    for (name,extra),a,b,fa,fb in product(RETURNS.items(),(0.,.002),(0.,.002),(.8,1.,1.2),(.8,1.,1.2)):
        common=deck/fa+.001+host/fb
        y=np.array([[1.,-1.],[-1.,1.]])/common
        for i,(k,r) in enumerate(zip(("AA1.1","AA2.2"),(a,b))):
            if extra[i] is not None:y[i,i]+=1./(wire[k]+r+extra[i])
        m=np.linalg.inv(y)*1000
        rows.append([name,int(a*1000),int(b*1000),fa,fb,*map(lambda x:round(float(x),6),
                     (1000*common,m[0,0],m[1,1],m[1,0]))])
    return rows


def run():
    proof,paths=interfaces()
    counts,masked=sweep(paths)
    blind=Counter(x[0] for x in masked)
    duty=current()
    coupons=readings()
    data={}
    sheet=[]
    for key,r in paths.items():
        k=r["lead"]
        entry=data.setdefault(k,dict(paths=[],open_masked=False,hidden_peers=set()))
        entry["paths"].append(dict(a=r["probe_A"],b=r["probe_B"],signal=r["signal"]))
        for mode,a,b in masked:
            if key in (a,b):
                if mode=="open":entry["open_masked"]=True
                if mode=="swap":entry["hidden_peers"].add(a if key==b else b)
        sheet.append([key,r["signal"],r["probe_A"],r["probe_B"],int(entry["open_masked"]),
                      "factory pack - no ohmmeter" if k in ("W001","W002") else "verify access before attachment",
                      "","","","",""])
    for row in data.values():row["hidden_peers"]=sorted(row["hidden_peers"])
    table(OUT/"bc-worksheet.csv","path signal end_A end_B masked_open access specimen method before after_flex notes".split(),sheet)
    table(OUT/"bc-hidden.csv","fault first second".split(),masked)
    table(OUT/"bc-current.csv","fault split servo_setting_V load_A logic_return_A power_return_A lowest_servo_V pack_A".split(),duty)
    table(OUT/"bc-kelvin.csv","fault extra_AA1_mOhm extra_AA2_mOhm deck_scale edge_scale board_path_mOhm AA1_mOhm AA2_mOhm transfer_mOhm".split(),coupons)
    nominal=[r for r in coupons if r[1:5]==[0,0,1.,1.]]
    save("bc-paths.json",dict(source=proof["source"],step=proof["step"],leads=data,
                              cases=counts,masked=dict(blind),currents=duty,kelvin=nominal))
    print(counts,dict(blind))


if __name__=="__main__":run()
