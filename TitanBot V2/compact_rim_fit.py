"""Use Compact production rim halves in all keyed joint and roller path tests."""
from concurrent.futures import ProcessPoolExecutor
from hashlib import sha256
import cadquery as cq
from deck import FAB, OUT, table, save
from wheel_process import HANDS
from compact_post import START,SEAT,HEAD,BIT
import rolling_paths
import rolling_register


def load(tag):
    if tag.startswith(("O01-","O02-")):
        return cq.importers.importStep(str(FAB/(tag.replace("O01-","Rim-Inner-").replace("O02-","Rim-Outer-")+".step"))).val()
    if tag in ("O03","O04","O05","MR52ZZ"):return cq.importers.importStep(str(FAB/(tag+".step"))).val()
    return rolling_paths.load(tag)


def verify(job):
    op,hand=job
    if op=="paths":return rolling_paths.check(hand,load,load("MR52ZZ"),thread_start=START,seat=SEAT,head_radius=HEAD,bit_tip=BIT)
    return rolling_register.check(hand,load)


def roots():
    rows=[]
    for hand,name in HANDS.items():
        for side,key in ((-1,"O01-"),(1,"O02-")):
            shape=load(key+name)
            assert shape.isValid() and len(shape.Solids())==1
            # Test the wall under the full buried ellipse with solid witness
            # material, both behind and in front of the nominal rim radius.
            for i in range(9):
                a=40*i-hand*side*24.38
                # A disk centred in the footprint and two wing witnesses.
                for x,r in ((0,1.6),(-2.6,.47),(2.6,.47)):
                    plug=cq.Solid.makeCylinder(r,1.1,(x,18.05,side*11.22),(0,1,0)).rotate((0,0,0),(0,0,1),a)
                    missing=abs(plug.cut(shape).Volume())
                    assert missing<1e-6,(key,name,i,x,missing)
                    rows.append([name,side,i+1,x,round(missing,8)])
    table(OUT/"compact-roots.csv","hand side roller offset_mm missing_mm3".split(),rows)
    return len(rows)


def main():
    result={}
    with ProcessPoolExecutor(5) as pool:
        jobs={k:[pool.submit(verify,(k,h)) for h in HANDS] for k in ("paths","register")}
        root=pool.submit(roots)
        for k,fs in jobs.items():
            rows=[r for f in fs for r in f.result()]
            keys=("hand operation obstacle method gap_mm overlap_mm3 fault pass" if k=="paths"
                  else "hand operation station pose common_mm3 required_mm3 fault pass")
            table(OUT/("compact-"+k+".csv"),keys.split(),rows)
            assert all(r[-1] for r in rows)
            result[k]=[len(rows),sum(r[-2] for r in rows)]
        result["witnesses"]=root.result()
    result["rims"]={p.name:sha256(p.read_bytes()).hexdigest() for p in sorted(FAB.glob("Rim-*.step"))}
    result["core"]=sha256((FAB/"O04.step").read_bytes()).hexdigest()
    result["roller"]={n:sha256((FAB/n).read_bytes()).hexdigest() for n in ("O03.step","O04.step","O05.step","MR52ZZ.step")}
    print(result)
    save("compact-rim-fit.json",result)


if __name__=="__main__":main()
