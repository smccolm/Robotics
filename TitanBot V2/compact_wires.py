"""Point-to-point harness, electrical migration and swept centrelines for AF."""
import json
import math
import numpy as np
from deck import PADS, ROOT, OUT, FAB, read, layout, table, save
from compact_parts import XH
from current_assembly import layout as installed

PALETTE={"GND":"#252b33","VS":"#c64023","V5":"#df542b","PACK":"#c12e23",
         "V33":"#e8ad41","SCL":"#94c8c7","SDA":"#4ba2b4","PWM_OE":"#e5d8c8"}


def fillets(points,cut):
    """Tangent arcs with shared segment budgets. Also used for exact CAD edges."""
    p=np.array(points,dtype=float)
    start=p[0]
    for i,(a,b,c) in enumerate(zip(p,p[1:],p[2:])):
        x,y=a-b,c-b
        l,m=np.linalg.norm(x),np.linalg.norm(y)
        assert min(l,m)>1e-4,points
        x/=l
        y/=m
        theta=math.acos(np.clip(-x@y,-1.,1.))
        if theta<1e-5:continue
        if isinstance(cut,(list,tuple)):
            # Per-corner tangent distances may share the span unequally.
            t=cut[i]
            if t<=0 or np.dot(start-b,x)<=t or t>=m:
                raise ValueError("Overlapping tangent arcs")
        else:
            t=min((.99 if i==0 else .49)*l,(.99 if i==len(p)-3 else .49)*m,cut)
        r=t/math.tan(theta/2)
        low,high=b+t*x,b+t*y
        center=low+(y+math.cos(theta)*x)*r/math.sin(theta)
        yield start,low,0.,0.
        yield low,high,center,theta
        start=high
    yield start,p[-1],0.,0.


def smooth(points,cut):
    pts=[points[0]]
    radii=[]
    for a,b,center,theta in fillets(points,cut):
        if not theta:
            pts.extend(np.linspace(a,b,1+math.ceil(math.dist(a,b)/.3))[1:])
        else:
            x=a-center
            r=np.linalg.norm(x)
            radii.append(r)
            y=(b-center-math.cos(theta)*x)/math.sin(theta)
            for t in np.linspace(0,theta,1+max(10,math.ceil(r*theta/.22)))[1:]:
                pts.append(center+math.cos(t)*x+math.sin(t)*y)
    return np.array(pts),min(radii,default=1e6)

def harness():
    layout()
    d,_=installed()
    terminals={k:v["point"] for k,v in d["terminals"].items()}
    runs=[]
    def wire(name,group,net,start,end,points,r=.55,awg=26,cut=4,color=None):
        path,bend=smooth(points,cut)
        length=np.linalg.norm(np.diff(path,axis=0),axis=1).sum()
        runs.append(dict(name=name,group=group,net=net,start=start,end=end,r=r,awg=awg,
            color=color or PALETTE.get(net,"#7198aa"),mm=round(length,2),bend=bend,control=points,trim=cut,points=path.round(5).tolist()))
    # Bottom side ports are accessible with deck lifted. Top ports face their modules.
    for ref in XH:
        for k,(net,x,y,*_) in PADS.items():
            if k.split(".")[0]!=ref:continue
            j=int(k.split(".")[1])-1
            a=(x,y,55.8 if ref in ("FAN","CAM","BLE") else 34.6)
            other=k
            if ref=="PING":
                other="PING."+net
                path=[a,(120,y,22),(111,y,22),(111,y,32),(125,y,32)]
            elif ref.startswith("ENC"):
                s=1 if x>0 else -1
                v=terminals[k][1]
                lane=np.sign(float(v))*(8.2 if abs(v)==5 else 11.4)
                path=[a,(x,y,31.4),(24*s,y,31.4),(24*s,y,40.2),(32*s,lane,40.2),
                      (41.3*s,lane,40.2),(41.3*s,v,31)]
            elif ref=="CAM":
                other="CAM."+net
                from pan_route import route,STRIP,NORMAL
                path=route(j,0).tolist()
                assert np.allclose(a,path[0])
                wire(ref+str(j+1),ref,net,k,other,path,cut=6)
                w=runs[-1]
                w["strip_mm"]=STRIP
                stop=np.array(w["points"][-1])-STRIP*NORMAL
                w["outer"]=[p for p in w["points"] if p[0]<stop[0]]+[stop.tolist()]
                assert np.linalg.norm(np.cross(np.subtract(*w["outer"][-2:]),NORMAL))<2e-5
                continue
            elif ref=="BLE":
                other="BLE."+("VCC","GND","TX","RX")[j]
                u=-47.7+j*1.28
                path=[a,(x,-31,60),(x,-33+j*1.6,64),(u,-33+j*1.6,64),
                      (u,-33+j*1.6,78),(-61,-31+j*2.54,78)]
            elif ref=="FAN":
                other="FAN."+net
                u=x+2.5
                path=[a,(x,y,61),(u,13.75+2*j,68),(u,13.75+2*j,86.65)]
            else:
                other=ref+"."+"AB"[j]
                u,v,h=terminals[other]
                if y>0:
                    lower=0 if h>15 else 1
                    # Outboard tabs, fold the pair over the end bell.
                    line=u+np.sign(u)*(1 if h>15 else 3.4)
                    path=[a,(x,y,27.3+j*3),(line,20,27.3+j*3),(line,37+lower*2,27.3+j*3),(line,37+lower*2,h)]
                else:
                    # Inboard tabs, exit toward robot centre.
                    line=119.4+j*2.6
                    path=[a,(x,y,28+j*2),(np.sign(u)*line,y,28+j*2),
                          (np.sign(u)*line,-10-j*3,h),(u,-10-j*3,h)]
            path.append(terminals[other])
            motor=len(ref)==2
            wire(ref+str(j+1),ref,net,k,"Sensor/"+other if ref.startswith("ENC") else other,path,.74 if motor else .55,22 if motor else 26,
                 color=("#374855" if j else "#d38136") if motor else None)
    for j in range(2):
        net=("PACK","GND")[j]
        k="BAT."+str(j+1)
        _,x,y,*_=PADS[k]
        end="XM."+net
        # Positive and return turn together under the board, above the battery.
        from power_entry import battery
        path,cuts=battery(j,x,y,terminals[end])
        wire("BAT"+str(j+1),"BAT",net,k,end,path,.9,20,cuts)
    for k,(net,x,y,_,_,end) in PADS.items():
        if not k.startswith("AA"):continue
        ref,i=k.split(".")
        target=[52.,29.21,61] if ref=="AA4" else terminals[end]
        if ref=="AA1":
            from host_leads import route as host_route
            wire(k,"Edge",net,k,end,*host_route(k,x,y,target))
            continue
        elif ref=="AA2":
            from power_entry import elbow
            p,cuts=elbow(x,y,target)
        elif ref=="AA3":p=[(x,y,64),(50.35,y,64)]
        else:p=[(x,y,61)]
        power=ref=="AA2"
        wire(k,"Edge",net,k,"ROE.1" if ref=="AA4" else end,
             [(x,y,46),*p,target],.82 if power else .43,20 if power else 26,cuts if power else 4)
    # Each row leaves as a signal / power / return ribbon. The pan ribbon
    # steps outside the tool plate before it rises to the rotating stage.
    for servo,key in enumerate(("PAN","JAW_L","JAW_R")):
        for j,net in enumerate(("PWM"+str(servo),"VS","GND")):
            start=f"CH{servo}.{j}"
            end=key+"."+net
            x,y,z=terminals[start]
            k=j-1
            if servo==0:
                path=[(x,y,70.5+1.20*k),(63+1.7*k,-27-1.7*k,71.8+1.15*k),(63+1.7*k,-27-1.7*k,79),
                      (63+1.7*k,-10.6-1.7*k,79),((118.3 if k<0 else 126.3+1.55*k),-10.6-1.7*k,79),
                      ((118.3 if k<0 else 126.3+1.55*k),(-3.5 if k<0 else 2*k),77.1)]
            elif servo==1:
                path=[(x,y,71.5),(x,-10-2*k,71.35),(91,-10-2*k,71.35),(105,10-2.5*k,64),
                      ((128.3 if k<0 else 136.9+1.5*k),10-1.8*k,52),((128.3 if k<0 else 136.9+1.5*k),(18.7 if k<0 else 22+2*k),47.1)]
            else:
                path=[(x,-17.45-1.45*k,69.55-.5*k),(77-2.1*k,-17.45-1.45*k,69.55-.5*k),(85-2.1*k,-30,66-1.7*k),
                      (119,-30,66-1.7*k),(135.6-1.8*k,-30,57-1.8*k),(135.6-1.8*k,(-26.5 if k<0 else -22+2*k),47.1)]
            wire(f"W{42+3*servo+j:03}",key,net,start,end,[(x,y,z),*path,terminals[end]],.55,26,3 if servo==2 else 6)
    import coax
    path,cuts,spans,length=coax.route()
    wire("RF","RF","RF","S3.UFL","ANT.RPSMA",path,coax.RADIUS,"coax",cuts,"#283339")
    rf=runs[-1]
    rf.update(mm=round(length,3),supplier_mm=coax.NOMINAL,
              jacket=coax.jacket(path,rf["points"]).round(5).tolist(),
              end_trims=[coax.CRIMP,coax.SLEEVE])
    for w in json.loads((OUT/"q-kit.json").read_bytes())["wires"]:
        tag=w["name"]
        i=int(tag[1])+(5 if tag[0]=="Q" else 0)
        channel=1 if tag[2]=="A" else 2
        k=f"NT{i}.{channel}"
        net,x,y,*_=PADS[k]
        assert net==w["net"]
        # Register each pair horizontally on its installed end face. Preserve
        # separation where both wires turn together towards the deck.
        import paired_route as backup
        from thermal_route import POINTS
        cx,cy,cz=(POINTS if i<5 else backup.POINTS)[i%5]
        half,spread=(.9,.085) if i in (5,6) else (1.15,.135)
        shift=(-.0002,-.0002,.8,.8,0.)[i%5]
        a=[cx+half,cy+(spread if channel==1 else -spread),cz+shift]
        if i%5 in (0,1):
            h=53.8 if i<5 else 52.6
            pts=[(a[0]+(.65 if channel==1 else -.65),a[1]+(.35 if channel==1 else -.35),h),(61,y,h),(x,y,h)]
        else:
            h=50.45 if i<5 else 49.55
            pitch={2:-21.865,3:23.135,4:.635}[i%5]
            lane=pitch+(2.54 if i<5 else 0)+(.45 if channel==1 else -.45)
            pts=[(a[0]+(.4 if channel==1 else -.4),a[1]+(.22 if channel==1 else -.22),h),
                 (-94,lane,h),(-86,lane,h),(x,y,h)]
        wire(tag,"NTC",net,w["start"]+" "+tag,k,[a,*pts,(x,y,46)],.06 if i in (5,6) else .08,38,1.6,
             "#b47445" if channel==1 else "#307e80")
    # The AK end includes an exposed window in each power conductor.
    # Preserve full centreline and length for clearance and resistance.
    from ak_board import SITES
    for w in runs:
        if w["group"] not in SITES or w["net"] not in ("VS","GND"):continue
        a=np.array(w["points"])
        x,y,z=SITES[w["group"]]
        assert np.allclose(a[-1],(x-3.7,y+(-1 if w["net"]=="VS" else 1),z))
        first=np.where(a[:,0]>=x+2.90)[0][-1]
        assert np.allclose(a[first:,1:],a[-1,1:],atol=.001,rtol=0),w["name"]
        w["window_mm"]=[2.40,5.]
        w["outer"]=a[:first+1].tolist()+[[round(x+2.9,4),*a[-1,1:]]]
    from compact_ends import prepare
    for w in runs:
        if 'window_mm' in w and w['net']=='VS':w['net']='VOUT'
        prepare(w)
    return runs


def migration(runs):
    old=read("fabrication/current/wires.csv")
    endmap={w["end"].removeprefix("Sensor/"):w["start"] for w in runs if w["group"] in XH}
    endmap.update({v[-1]:k for k,v in PADS.items() if v[-1]!=k})
    endmap.update(dict(zip(("MASTER.3","MASTER.2","CUT.3","CUT.2","CUT.6","CUT.5","R_OE.1",
                            "XM.PACK","XM.GND","F1.IN","F1.OUT","U5.GND","U5.V5","U5.TRIG","U5.TRIG5"),
                         ("SW1.2","SW1.3","SW2.2","SW2.3","SW2.5","SW2.6","AA4.1",
                          "BAT.1","BAT.2","F1.1","F1.2","U5.7","U5.14","U5.2","U5.3"))))
    for s in "LR":
        for i,n in enumerate(("VM","GND")):
            endmap[f"C{s}.{n}"]=f"C{s}.{i+1}"
            endmap[f"DRV{s}.CAP{i}"]=f"DRV{s}.{15+i}"
    for k,(net,*_) in PADS.items():
        ref,i=k.split(".")
        if ref in ("IMU","TEMP"):
            endmap[ref+"."+net]=k
            if ref=="IMU":endmap["MAG."+net]=k
        elif ref in ("J1","J3"):endmap[("J2" if ref=="J1" else "J4")+"."+i]=k
    # The old cable landed at the input side of the carrier divider.
    endmap["J4.7"]="R9.1"
    rows=[]
    for w in old:
        tag,n,a,b=(w[s] for s in ("wire","net","start","end"))
        def land(key):
            if key.startswith("BUS"):
                assert key.split(".")[1]==n
                return n+" copper"
            k=endmap.get(key,key)
            assert PADS[k][0]==n,(tag,key,k,n,PADS[k][0])
            return k
        if tag in ("RF","W001","W002") or tag in [f"W{i:03}" for i in range(42,51)]:
            dest=[a,b,"external"]
        elif tag.startswith(("P","Q")):
            i=int(tag[1])+(5 if tag[0]=="Q" else 0)
            j=1 if tag[2]=="A" else 2
            dest=[land(f"NT{i}.{j}"),land(f"QT{i}.{j}"),"local probe + PCB"]
        else:
            x,y=land(a),land(b)
            plug=any(v.split(".")[0] in [*XH,"AA1","AA2","AA3","AA4","BAT"] for v in (x,y))
            dest=[x,y,"pigtail + PCB" if plug else "fixed"]
        rows.append([tag,n,a,b,*dest])
    return rows


if __name__=="__main__":
    runs=harness()
    save("af-wires.json",runs)
    table(FAB/"harness.csv","bundle id from to signal AWG nominal_mm min_bend_mm".split(),
          [[w[k] if k!="bend" else round(w[k],3) for k in ("group","name","start","end","net","awg","mm","bend")] for w in runs])
    rows=migration(runs)
    table(FAB/"migration.csv","id net old_a old_b new_a new_b type".split(),rows)
    print(len(runs),sum(w["mm"] for w in runs))
