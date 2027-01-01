"""Audit installed ZH and socket geometry against both sets of CAM holes and service paths."""
import json
import numpy as np
from .viewer_release import HERE, read
from .service_motion import DOCKS,PROBES,component

def audit():
    model=read("af-model")
    parts={p[0]:p for p in model["parts"]}
    lib=read("compact-cards")
    plan=read("service")
    deck=read("compact-pcb")
    rows=[]
    def bounds(name):
        p=parts[name]
        return np.array([p[5],np.add(p[5],np.multiply(65535,p[6]))])
    def drills(board,x=0,y=0):
        return {(round(a+x,4),round(b+y,4)):d for a,b,d,k in board["holes"] if k=="pad"}
    lower=drills(deck)
    def centre(name):
        return tuple(bounds(name).mean(axis=0)[:2].round(4))
    def check(path,values):
        rows.append(dict(path=path,compared=len(values),overlaps=[k for k,v in values.items() if not v]))
    for i,(port,owner) in enumerate(zip(DOCKS,PROBES)):
        root="Dock/"+port+"/"
        alignment={}
        for j in range(4):
            pin=root+"pin"+str(j)
            xy=centre(pin)
            crimp=root+"crimp"+str(j)
            net,x,y=model["pads"][f"NT{i+5*(j//2)}.{1+j%2}"][:3]
            alignment[pin]=xy==(x,y)==centre(crimp) and lower.get(xy)==.7 and component(parts[pin])=="deck"
            alignment[crimp]=component(parts[crimp])==owner and bounds(pin)[1,2]>bounds(crimp)[0,2]+2
        check(port+" header and crimp centres",alignment)
        stage=next(s for s in plan["steps"] if port in s["port"].split(" + "))
        index=plan["steps"].index(stage)+1
        plug=root+"plug"
        move=stage["move"][owner]
        clear={"vertical":move[:2]==[0,0] and "deck" not in stage["move"],
               "withdrawal":bounds(plug)[0,2]+move[2]>bounds(root+"header")[1,2]}
        for j in plan["report"]["stages"][index]["issues"]:
            _,_,kind,a,b,gap,status=plan["report"]["findings"][j]
            clear[a+" / "+b]=status not in ("crossing","overlap","tight")
        check(port+" simultaneous removal",clear)
    for card,ports in (("N01",("MON","SENSE")),("Q01",("TEMP","ADC0","ADC1"))):
        pose=next(matrix for key,matrix in lib["mounts"].values() if key==card)
        upper=drills(lib["boards"][card],pose[3],pose[7])
        fits={}
        for row in read("connections"):
            g=row["disconnect"]
            if g not in ports:continue
            prefix=f'Post/{g}/{row["pin"]}/'
            xy=centre(prefix+"pin")
            fits[prefix+"holes"]=xy==centre(prefix+"tail") and min(lower.get(xy,0),upper.get(xy,0))>=1.05
            z=bounds(prefix+"socket")[1,2]
            fits[prefix+"stack"]=abs(z-bounds(prefix+"pin")[0,2]-2.54)<.001 and abs(bounds(prefix+"shoulder")[0,2]-z-.76)<.001
        assert len(fits)==(12 if card=="N01" else 28)
        check(card+" socket alignment and engagement",fits)
    return rows

if __name__=="__main__":
    rows=audit()
    (HERE/"checks/docks.json").write_text(json.dumps(rows,indent=2)+"\n",encoding="utf-8",newline="\n")
    for row in rows:print(row["path"],row["compared"],row["overlaps"])
    assert all(r["compared"] and not r["overlaps"] for r in rows)
