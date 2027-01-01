"""Publish the 4195 chassis orders with the installed P60 wheel set."""
import csv
from io import StringIO
from .viewer_release import HERE, FAB
from .p60_studio import SHOP, PARTS


def rows(file):
    with file.open(encoding="utf-8-sig", newline="") as f:
        return list(csv.reader(f))


def table(data):
    stream=StringIO()
    csv.writer(stream,lineterminator="\n").writerows(data)
    return stream.getvalue()


def orders():
    import cadquery as cq
    buy=[r for r in rows(HERE/"buy.csv") if r[0] not in ("B70","B71","B74")]
    for i,row in enumerate(rows(SHOP/"shopping.csv")[1:],1):
        item,n,pack,_,_,_,packs,_,_,source,url=row
        buy.append([f"P60-B{i}",item,f"{4*float(n):g}",source,source,url,"Supplier listing",
                    f"Order {packs} pack(s) of {pack}. Check a sample against the print coupon before assembly.","P60"])
    yield "buy.csv",table(buy)
    retired={"D057","D063","D062","D059","K01-cap","L08-screw","H4195","R4195"}
    make=[r for r in rows(HERE/"make.csv") if r[0] not in retired and not r[0].startswith("O0")]
    for name,qty in (("rim-FL-RR",2),("rim-FR-RL",2),("face-FL-RR",2),("face-FR-RL",2),
                     ("drive",4),("target",4),("core",36),("silicone",36),("coupon",1)):
        p=cq.importers.importStep(str(PARTS/(name+".step"))).val()
        box=p.BoundingBox()
        cast=name=="silicone"
        make.append(["P60-"+name,"P60 "+name,qty,"Smooth-Sil 960" if cast else "ABS-like V3.0 Pro",
            "Overcast on keyed core. Test cure first." if cast else "SLA. Verify coupon fits after curing.",
            *[round(d,4) for d in (box.xlen,box.ylen,box.zlen,p.Volume(1e-7))],"",
            "parts/"+name+".step","" if cast else "parts/"+name+".stl","Home fabrication"])
    yield "make.csv",table(make)


if __name__=="__main__":
    for name,content in orders():
        (FAB/name).write_text(content,encoding="utf8",newline="\n")
