"""Find each jacket's nearest other jacket in the installed STEP."""
from itertools import combinations
import json
from math import dist
from OCP.BRepExtrema import BRepExtrema_DistShapeShape
from compact_audit import installed,route_hash,OUT
from deck import save,table


def nearest(jackets):
    boxes={k:s.BoundingBox() for k,s in jackets.items()}
    def lower(a,b):
        # Positive minimum distance between axis-aligned bounding boxes.
        return sum(max(0,getattr(a,c+"min")-getattr(b,c+"max"),
                         getattr(b,c+"min")-getattr(a,c+"max"))**2 for c in "xyz")**.5
    queue=sorted((lower(boxes[i],boxes[j]),i,j) for i,j in combinations(jackets,2))
    best={}
    count=0
    for bound,i,j in queue:
        if bound>max(best[k]["gap_mm"] if k in best else float("inf") for k in (i,j))+.00001:
            continue
        ext=BRepExtrema_DistShapeShape(jackets[i].wrapped,jackets[j].wrapped)
        assert ext.IsDone() and ext.NbSolution()>0,(i,j)
        d=ext.Value()
        assert d>1.e-6 and d>=bound-.00001,(i,j,d,bound)
        count+=1
        a,b=ext.PointOnShape1(1).Coord(),ext.PointOnShape2(1).Coord()
        assert abs(dist(a,b)-d)<.00001
        for first,second,p,q in ((i,j,a,b),(j,i,b,a)):
            if first not in best or d<best[first]["gap_mm"]:
                best[first]=dict(other=second,gap_mm=d,a=p,b=q)
    for item in best.values():
        item["gap_mm"]=round(item["gap_mm"],7)
        for field in ("a","b"):item[field]=[round(x,7) for x in item[field]]
    return dict(nearest=best,pairs=len(queue),measured=count)


def run(fitted=None):
    record,shapes=fitted or installed()
    audit=json.loads((OUT/"az-check.json").read_bytes())
    assert record["step"]==audit["step"] and route_hash()==audit["source"]
    jackets={n:shapes[("PackLeads/" if n in ("W001","W002") else "Leads/")+n] for n in audit["wires"]}
    result=nearest(jackets)
    ranking=sorted((v["gap_mm"],n,v["other"],*v["a"],*v["b"]) for n,v in result["nearest"].items())
    print("Closest",ranking[:4],flush=True)
    save("ba-spacing.json",dict(step=record["step"],source=audit["source"],**result))
    table(OUT/"ba-spacing.csv","gap_mm lead neighbour x_mm y_mm z_mm other_x_mm other_y_mm other_z_mm".split(),ranking)


if __name__=="__main__":run()
