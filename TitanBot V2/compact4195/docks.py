"""Check the printed banks against their mating parts in installed coordinates."""
from service_cad import *
from boards import BANK_HOLES
from modules import stations

def run():
    def solid(tag):
        return cq.importers.importStep(str(out/(tag+".step"))).val()
    a=cq.Assembly()
    row=[]
    deck=read("AF01")
    blocks={}
    for x,y in BANK_HOLES:
        deck=deck.cut(cq.Solid.makeCylinder(1.70,4,(x,y,43)))
        for tag,z in (("Post18",46),("Base8",44.4),("Cap35",92)):
            blocks[f"{tag} {x} {y}"]=solid(tag).translate((x,y,z))
    blocks["AF01"]=deck
    for t in ("L","R"):
        for tag in ("Cover","Bank"):
            blocks[tag+t]=solid(tag+t)
    for key,(x,s,n) in stations.items():
        h=8.5 if key in ("MON","VS") else 3+2.5*n
        blocks[key]=block(x,s*26,68+h/2,8.3,23.25,h,.25)
    for name,p in blocks.items():
        colour=(.94,.44,.09) if name.startswith(("Bank","Cover")) else (
            (.05,.32,.24) if name=="AF01" else (.14,.16,.19) if name in stations else (.63,.66,.69))
        a.add(p,name=name,color=cq.Color(*colour))
    for k,(x,s,n) in stations.items():
        p=blocks[k]
        side="L" if s>0 else "R"
        assert p.distance(blocks["Bank"+side])<1e-5
        gap=p.distance(blocks["Cover"+side])
        assert abs(gap-.22)<1e-4,(k,gap)
        hits=[j for j,q in blocks.items() if j!=k and p.intersect(q).Volume()>1e-5]
        row.append(dict(path=k,compared=len(blocks)-1,overlaps=hits,lid_mm=round(gap,4)))
    for tag in ("Bank","Cover","Post18"):
        pairs=[(k,j) for k in blocks if k.startswith(tag) for j in blocks if k!=j]
        hits=[(k,j) for k,j in pairs if blocks[k].intersect(blocks[j]).Volume()>1e-5]
        row.append(dict(path=tag,compared=len(pairs),overlaps=hits))
    a.save(str(out/"ServicePositions.step"))
    finish_step(out/"ServicePositions.step")
    put(HERE/"checks/docks.json",json.dumps(row,indent=2)+"\n")
    print(len(row),"positions",[(r["path"],r["overlaps"]) for r in row if r["overlaps"]])
    assert all(not r["overlaps"] for r in row)

if __name__=="__main__":run()
