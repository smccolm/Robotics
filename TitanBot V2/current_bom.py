"""Purchases, custom parts and installed wire schedule for the single AE example."""
import csv
import numpy as np
from current_assembly import layout,FAB,DEST,OUT,table
from harness_check import measure
from mounted_report import rows


def read(name):
    with (FAB/name).open(encoding="utf-8-sig") as f:
        return list(csv.DictReader(f))


def write(name,items):
    fields=list(items[0])
    assert len({p["id"] for p in items})==len(items)
    table(DEST/(name+".csv"),fields,[[r.get(k,"") for k in fields] for r in items])


def purchases():
    omit={"B08","B18","B22","B25","B38","B50","B51","B52","B57"}
    buy=[r for r in read("integrated/buy.csv") if r["id"] not in omit]
    byid={r["id"]:r for r in buy}
    byid["B06"].update(quantity=74,verification="70 O screws including the four AE06 post screws, plus four in Y12. Verify 5 mm engagement.")
    byid["B55"].update(quantity=2,item="Monitor screws",model_groups="Monitor CB2-5_1|Monitor CB2-5_2")
    byid["B65"].update(quantity=10,item="Encoder support and jaw screws",
         verification="Eight encoder mounts and two AB05 horn screws. Verify OEM tap and head clearance.")
    byid["B75"].update(item="Q01 adhesive and probe coupons",model_groups="Q01 feet and Q02 tiles",
                       verification="Test insulation, aging, bond line and thermal transfer before assembly.")
    byid["B36"].update(quantity=2,verification="Allow 7+4 permit tails on Z02 plus three converter sets of four. Check pitch and cut lengths.")
    def add(key,title,qty,part,vendor,url,note,source):
        assert part and vendor and url.startswith("https://"),(key,part,url)
        buy.append(dict(id=key,item=title,quantity=qty,part_no=part,supplier=vendor,url=url,
                        evidence=source,verification=note))
    for r in read("guard/kit.csv"):
        if r["id"] in ("AC03","AC04"):
            add(r["id"],r["item"],r["qty"],r["part"],r["supplier"],r["url"],r["process"],"AE")
    for f,code,title in (("loop","B25","Schmitt permit NAND"),("series","Y22","Protected 3S pack RFQ"),
                         ("series","Y50","Off-board matching charger RFQ"),("window","U03","Adhesive film cuts")):
        r,=[p for p in read(f+"/kit.csv") if p["reference"]==code]
        add(code,title,r["qty"],r["part"],r["supplier"],r["source"],r["check"],f)
    for r in read("../electronics/edge/parts.csv"):
        add("AA-"+r["ref"],"Servo control "+r["ref"],1,r["part"],r["supplier"],r["source"],r["specification"],"AA01")
    for i,r in enumerate(read("paired/bom.csv")[1:6]):
        add("Q-"+str(i+1),r["reference"],r["quantity"],r["part_no"],r["source"],r["url"],r["process"],"Q01")
    add("AD03-stock","PORON 4701-50-30045-04", "8 cuts","2304466","Stockwell Elastomerics",
        "https://www.stockwell.com/poron-data-sheets/","Rogers 1.14 mm unbacked black. Screen actual stock under load.","AD")
    assert all(r["part_no"] and r["supplier"] and r["url"].startswith("https://") for r in buy)
    write("buy",buy)


def make():
    import cadquery as cq
    omit="D001 D005 D006 D007 D008 D011 D012 D013 D014 D015 D021 D022 D037 D038 D040 D041 D042 D044 Permit".split()
    parts=[r for r in read("integrated/make.csv") if r["id"] not in omit]
    for row in parts:
        if row["id"]=="D003":row["quantity"]=6
    for r in parts:r["supplier"]="PCBWay" if r["material"]=="FR4" else "Custom per drawing"
    def put(key,title,n,stock,route,vendor,folder,file=None,extra="",dims=None):
        file=file or key+".step"
        if dims is None:
            shape=cq.importers.importStep(str(FAB/folder/file)).val()
            b=shape.BoundingBox()
            dims=[round(a,4) for a in (b.xlen,b.ylen,b.zlen)]
        parts.append(dict(id=key,item=title,quantity=n,material=stock,route=route,
            supplier=vendor,solid=file,additional=extra,x_mm=dims[0],y_mm=dims[1],z_mm=dims[2]))
    for r in read("series/make.csv"):
        k=r["id"]
        title=dict(Y01="Drilled keel",Y12="Guide",Y11="Skid",Y13="Side pad",Y14="End pad",Y16="Crown")
        put(k,title[k],r["count"],r["stock"],r["process"],"PCBWay" if k in ("Y01","Y12","Y11") else "Die cut","series")
    for r in read("jaw/kit.csv")[:4]:
        k=r["item"]
        put(k,r["description"],r["qty"],"PA12" if k in ("AB01","AB02") else "7075-T6",
            r["qualification"],r["supplier"],"jaw",extra=k+".stl")
    for k,t,d in (("AA01","Edge",(25.4,62.23,1.57)),("Z02","Return",(23,58,1.6)),("Q01","Paired",(32,16,1.6))):
        put(k,t+" board",1,"FR4","Check stack, netlist, hole plating and placement against KiCad.",
            "PCBWay","",t+".kicad_pcb",t+".kicad_sch",d)
    put("U02","AA01 spacer",2,"PA12","Finish both faces. Fit U03 each side.","PCBWay","window")
    put("Q02","Probe tile",2,"96% alumina","Measure flatness and bond thickness.","CERcuits","paired",extra="Q02.dxf")
    for grade in ("G2","G6"):
        for n,kind in ((1,"bridge"),(2,"shoe")):
            put(f"AD0{n}-"+grade,"Motor "+kind,2,"6061-T6","Match each pair to the loaded height readings.","PCBWay","saddle")
    put("AD03","Clamp insert",8,"PORON","Screen by thickness and pressure.","Stockwell Elastomerics","saddle",extra="AD03.dxf")
    put("AE01","Rear guard",1,"6061-T6","CNC. Includes two posts. Apply AE02 legends per Guard.step.","PCBWay","guard")
    write("make",parts)


def leads():
    data,_=layout()
    tails={r["wire"]:r for r in rows("ac-tails")}
    trace=[]
    for w in data["wires"]:
        key=w["name"]
        length,cut,_,_=measure(w)
        ends=[w["start"],w["end"]]
        for j,i in enumerate((0,-1)):
            if key=="RF":
                assert w["points"][i]==([-26.24,0.,79.3] if j==0 else [-119.,-6.,67.])
                continue
            assert np.linalg.norm(np.subtract(w["points"][i],data["terminals"][ends[j]]["point"]))<.001
        note="Continuous"
        extra=0.
        if key=="RF":note="B12 complete cable"
        if key in tails:
            t=tails[key]
            extra=float(t["tail_mm"])
            j=next(i for i,end in enumerate(ends) if end.startswith(("MASTER.","CUT.")))
            ends[j]=t["switch"]+"."+t["blade"]
            note="AC04 crimp. Allow terminal stock."
            cut=int(np.ceil(((length+extra)*1.05+10)/5))*5
            if key in ("W087","W119"):
                note="HOLD for qualified sense pigtail and transition. No 30 AWG crimp in AC04."
                cut=""
        if key=="W069":note="Round exposed lap per B31."
        trace.append([key,w["net"],*ends,w["awg"] or "coax",round(length+extra,3),cut,note])
    for r in read("paired/leads.csv"):
        trace.append([r["wire"],r["net"],r["probe"],"Q01."+r["terminal"],
                      42 if r["wire"][:2] in ("Q0","Q1") else 38,r["routed_mm"],"","Quote as sensor pair."])
    assert len(trace)==len({r[0] for r in trace})==144
    table(DEST/"wires.csv","wire net start end awg routed_mm proposed_cut_mm instruction".split(),trace)


if __name__=="__main__":
    DEST.mkdir(parents=True,exist_ok=True)
    purchases()
    make()
    leads()
