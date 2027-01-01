"""Evaluate the actual impact variant against the Compact assembly fixtures."""
from concurrent.futures import ProcessPoolExecutor
from hashlib import sha256
import json
import cadquery as cq
import compact_rim_fit as fit
import compact_clearance as clearance
import compact_roller_verify as verify
import rolling_paths
import rolling_register
from deck import FAB, table
from wheel_process import HANDS
from . import post

OUT = post.FAB.parents[1]/"checks"


def load(name):
    key = name.replace("O01-","Rim-Inner-").replace("O02-","Rim-Outer-")
    if key.startswith("Rim-") or key=="O03":
        return cq.importers.importStep(str(post.FAB/(key+".step"))).val()
    return fit.load(name)


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def save(name,data):
    (OUT/(name+".json")).write_text(json.dumps(data,indent=2)+"\n",newline="\n")


def path(hand):
    return rolling_paths.check(hand,load,load("MR52ZZ"),thread_start=post.START,seat=post.SEAT,
            head_radius=post.HEAD,bit_tip=post.BIT,lead=post.LEAD,tip=post.TIP)


def inspect():
    n,floor,slopes = verify.posts(load,post,OUT)
    r=json.loads((OUT/"compact-rim-fit.json").read_text())
    save("post-inspection",dict(posts=n,files={**r["rims"],**r["roller"]},floor_margin_mm=floor,
         max_slope_change_deg=slopes,recess_mm=round(post.LIP-post.TOP,5)))
    print(n,floor,slopes)


def fixtures():
    import compact_root_sections as sections
    import compact_explosion
    import compact_post_fea
    from compact_wheel import parts, HANDS as stations
    from mecanum_cad import inclined, O, Z
    from . import drop
    data = parts()
    for station,group in data.items():
        hand = stations[station]
        group["Rim_1"] = load("O02-"+HANDS[hand])
        group["Hub_1"] = load("O01-"+HANDS[hand])
        first = inclined(load("O03"),hand)
        for i in range(9):
            angle = (-1 if station[0]=="F" else 1)*hand*i*40
            group[f"Wheel_pin_{1+i}"] = first.rotate(O,Z,angle)
    audit = compact_explosion.audit(data,post.LEAD,post.TIP)
    audit["cad"] = {s.name:digest(s) for s in sorted(post.FAB.glob("*.step"))}
    save("post-explosion",audit)
    cuts = {("FL" if h<0 else "FR")+("/inner" if side<0 else "/outer"):sections.sample(h,side,post.FAB)
            for h in HANDS for side in (-1,1)}
    save("compact-sections",cuts)
    for half in ("Inner","Outer"):
        compact_post_fea.study(half,folder=post.FAB,out=OUT,seat=post.SEAT,material=(drop.E,drop.NU))


def main():
    with ProcessPoolExecutor(8) as pool:
        tasks = {k:[pool.submit(f,h,*args) for h in HANDS] for k,f,args in
                 (("paths",path,()),("register",rolling_register.check,(load,)))}
        roots = pool.submit(fit.roots,load,OUT)
        gaps = [pool.submit(clearance.measure,(h,s),load) for h in HANDS for s in ("Inner","Outer")]
        rims = {p.name:digest(p) for p in sorted(post.FAB.glob("Rim-*.step"))}
        roller = {"O03.step":digest(post.FAB/"O03.step")}
        roller.update({p:digest(FAB/p) for p in ("O04.step","O05.step","MR52ZZ.step")})
        result = dict(rims=rims,roller=roller,core=roller["O04.step"])
        for k,jobs in tasks.items():
            rows = [r for job in jobs for r in job.result()]
            keys = ("hand operation obstacle method gap_mm overlap_mm3 fault pass" if k=="paths"
                  else "hand operation station pose common_mm3 required_mm3 fault pass")
            table(OUT/("compact-"+k+".csv"),keys.split(),rows)
            assert all(r[-1] for r in rows),[r for r in rows if not r[-1]]
            result[k]=[len(rows),sum(r[-2] for r in rows)]
        result["witnesses"] = roots.result()
        save("compact-rim-fit",result)
        rows = [r for job in gaps for r in job.result()]
        csv = OUT/"compact-clearance.csv"
        table(csv,"rim roller shift_mm gap_mm lower_bound_mm x_mm y_mm z_mm".split(),rows)
        summary = dict(files={**rims,"O05.step":roller["O05.step"]},float_mm=.08,minimum_mm=1.,
                  count=len(rows),nominal_mm=min(r[3] for r in rows if not r[2]),
                  lower_bound_mm=min(r[4] for r in rows),csv=digest(csv))
        save("compact-clearance",summary)
        print(result,summary)
    inspect()
    fixtures()


if __name__=="__main__":
    main()
