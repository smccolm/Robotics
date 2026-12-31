"""AG01. One two-population power board in the AF07 seat. Dimensions in mm."""
import json
import shutil

from sexpdata import loads, dumps, Symbol
from design import ROOT,table
from deck_board import schematic, stackup

DEST=ROOT/"electronics/ag"
FAB=ROOT/"fabrication/compact"
BASE=ROOT/"electronics/deck"
# Local frame is TI RDL0020A page 41, pin 1 at upper left. Rotate the
# complete cell 180 degrees to put its bus connections beside the AF pins.
def place(x,y):
    return round(-1.30-x,5),round(-.35-y,5)

def local(x,y):
    return place(x,y)  # 180 degree mapping is self-inverse

HOLES=[(8.001,6.731),(-8.001,-6.731)]
CTRL=["VIN1","SW","CBOOT","RBOOT","VLDOIN","AGND","VCC","VOUT1","VOUT2",
      "FB","AGND","RT","PG","EN_SYNC","NC","VIN2","PGND","PGND","PGND","PGND"]
NETS="VIN - BOOT BOOT OUT GND - OUT OUT FB GND RT - VIN - VIN GND GND GND GND".split()
NETS=["" if n=="-" else n for n in NETS]
NUM={n:i+1 for i,n in enumerate(("VIN","OUT","GND","BOOT","FB","RT"))}
PADS={}
CENTRES={}
BODY={}
PARTS={}
TRACKS=[]
VIAS=[]
TI="https://www.ti.com/product/TPSM63606/part-details/TPSM63606RDLR"
DK="https://www.digikey.com/en/products/detail/"
TOP={"L":("MCS04020D4022BE000","40200","13681427"),"S":("MCS04020D4222BE100","42200","2801821")}


def cell(variant):
    PADS.clear();CENTRES.clear();BODY.clear();PARTS.clear();TRACKS.clear();VIAS.clear()
    def part(ref,name,link,c,w,h,d):
        CENTRES[ref]=place(*c)
        PARTS[ref]=(name,link)
        BODY[ref]=(w,h,d)
    def pad(ref,num,net,x,y,w,h,label="~",drill=0):
        PADS[ref,str(num)]=(net,*place(x,y),w,h,drill,label)
    def path(net,width,*points):
        for a,b in zip(points,points[1:]):
            TRACKS.append((net,width,place(*a),place(*b)))
    def via(net,x,y,d=.55,h=.25):
        VIAS.append((net,*place(x,y),d,h))
    part("U1","TPSM63606RDLR",TI,(0,0),5.,5.5,4.1)
    for j in range(1,21):
        if j in (1,8,9,16):
            x,y,w,h=(-2 if j<9 else 2),(-2.15 if j in (1,16) else 2.15),1.4,.50
        elif j<=15:
            x,y,w,h=(-2.25 if j<8 else 2.25),(.5*(j-4.5) if j<8 else .5*(12.5-j)),.9,.25
        else:
            x,y,w,h=0,(j-18.5)*1.075,1.58,.875
            for v in (-.5,.5):
                via("GND",v,y,.45,.20)
        pad("U1",j,NETS[j-1],x,y,w,h,CTRL[j-1])
    # Parallel 1210 pairs, each pad group has a short, independent path
    # from the ceramic to its own power pin and return vias.
    for k,(s,t) in enumerate([(-1,-1),(1,-1),(-1,1),(1,1)],1):
        name="C"+str(k)
        value,url=(("GRM32ER71H106KA12L","2548481") if t<0 else ("GRM32ER71A476KE15L","2039091"))
        part(name,value,DK+"murata-electronics/"+value+"/"+url,(s*2.55,t*4.42),3.2,2.5,2.7)
        n="VIN" if t<0 else "OUT"
        pad(name,1,n,s*3.95,t*4.42,1.4,2.70)
        pad(name,2,"GND",s*1.15,t*4.42,1.4,2.70)
        path(n,.5,(s*2.18,t*2.15),(s*2.52,t*2.15),(s*3.95,t*3.58))
        path(n,.84,(s*2.96,t*2.59),(s*3.95,t*3.58),(s*3.95,t*4.42))
        for dx in (-.42,.42):
            via("GND",s*1.15+dx,t*6.19)
            path("GND",.44,(s*1.15+dx,t*5.50),(s*1.15+dx,t*6.19))
            via(n,s*3.95+dx,t*6.19)
            path(n,.44,(s*3.95+dx,t*5.50),(s*3.95+dx,t*6.19))
        for dx in (-.84,-.31,.31,.84):
            via("GND",0,t*4.42+dx,.42,.20)
            path("GND",.28,(s*.75,t*4.42+dx),(0,t*4.42+dx))
    # Each centreline via was reached from both shunt pads.
    VIAS[:]=list(dict.fromkeys(VIAS))
    pn,_,slug=TOP[variant]
    passive={
       "R1":(pn,"vishay/"+pn+"/"+slug),
       "R2":("MCS04020D1002BE100","vishay/MCS04020D1002BE100/7347903"),
       "R3":("RC0402FR-0713KP","yageo/RC0402FR-0713KP/17005840"),
       "C5":("GRT1555C1H220JA02D","murata-electronics/GRT1555C1H220JA02D/10701179")}
    # Pad 1 is on the lower X side in the TI drawing.
    for ref,x,y,n1,n2 in (("R1",4.52,1.35,"FB","OUT"),("C5",6.38,1.35,"FB","OUT"),
                          ("R2",4.52,.22,"GND","FB"),("R3",4.52,-.92,"RT","GND")):
        val,page=passive[ref]
        part(ref,val,DK+page,(x,y),1.,.5,.55)
        pad(ref,1,n1,x-.48,y,.56,.62)
        pad(ref,2,n2,x+.48,y,.56,.62)
    path("BOOT",.22,(-2.25,-.75),(-2.25,-.25))
    # SLVSGB4B section 10.1. Both analog returns join pad 19 under U1,
    # independently of the top pour. Keep the R2 low side at pin 11.
    for s in (-1,1):
        path("GND",.23,(s*2.25,.75),(s*.50,.75))
    path("OUT",.19,(-2.25,.25),(-3.74,.25),(-4.26,.77),(-4.26,3.38))
    path("VIN",.2,(2.25,-.75),(2.85,-.75),(3.14,-1.04),(3.14,-2.77))
    path("RT",.18,(2.25,.25),(2.98,.25),(3.24,-.01),(3.24,-.45),(3.71,-.92),(4.04,-.92))
    path("GND",.2,(2.25,.75),(3.51,.75),(4.04,.22))
    path("GND",.2,(5,-.92),(5.59,-.92))
    via("GND",5.59,-.92)
    path("FB",.18,(2.25,1.25),(3.94,1.25),(4.04,1.35))
    path("FB",.18,(5,.22),(5,.75),(4.37,.75),(4.04,1.08),(4.04,1.35))
    path("FB",.18,(5,.22),(5.54,.22),(5.9,.58),(5.9,1.35))
    path("OUT",.2,(5,1.35),(5,2.14),(6.86,2.14),(6.86,1.35))
    path("OUT",.20,(5,2.14),(5,3.38),(4.22,4.16))
    # Host pins are directly soldered. NC position 1 has no pin or hole.
    part("J1","AF solder links","",local(8.89,-.635),0,0,0)
    for i,n in enumerate(("VIN","GND","GND","OUT"),2):
        pad("J1",i,n,*local(8.89,.635-2.54*(i-2)),1.70,1.70,n,1.05)
    for i,p in enumerate(HOLES,1):
        part(f"H{i}","M1.6 clearance","",local(*p),0,0,0)
        pad(f"H{i}","","",*local(*p),2.1844,2.1844,drill=2.1844)


def pos(x,y):
    return f"{100+x:.5f} {90+y:.5f}"


def generate(variant):
    cell(variant)
    dst=DEST/variant
    project="AG"+variant
    lib=dst/"AF.pretty"
    lib.mkdir(parents=True,exist_ok=True)
    cfg=json.loads((BASE/"Deck.kicad_pro").read_text())
    cfg["meta"]["filename"]=project+".kicad_pro"
    cfg["board"]["design_settings"]["rules"].update(min_clearance=.13,min_track_width=.15,
        min_via_diameter=.40,min_through_hole_diameter=.2,min_hole_clearance=.15,min_hole_to_hole=.2)
    cfg["net_settings"]["classes"][0].update(clearance=.13,via_drill=.25)
    (dst/(project+".kicad_pro")).write_text(json.dumps(cfg,indent=2)+"\n")
    nets=dict(NUM)
    for (ref,p),(n,*_) in PADS.items():
        if p and not n:nets[f"unconnected-({ref}-{CTRL[int(p)-1]}-Pad{p})"]=len(nets)+1
    lines=['(kicad_pcb(version 20240108)(generator "pcbnew")(general(thickness 1.5748))(paper "A4")',
       '(layers (0 "F.Cu" signal)(1 "In1.Cu" power)(2 "In2.Cu" power)(31 "B.Cu" signal)(34 "B.Paste" user)(35 "F.Paste" user)(36 "B.SilkS" user)(37 "F.SilkS" user)(38 "B.Mask" user)(39 "F.Mask" user)(44 "Edge.Cuts" user)(49 "F.Fab" user))',
       f'(setup{stackup(outer=.035,inner=.070,prepreg=.16,core=1.0048,total=1.5748,paste=True)}(pad_to_mask_clearance 0.04))(net 0 "")']
    for n,k in nets.items():
        v="/"+n if n in NUM else n
        lines.append(f'(net {k} "{v}")')
    def parts():
        for ref,(pn,link) in PARTS.items():
            if ref.startswith("H"):continue
            yield ref,ref,pn,[(p,t[0],t[-1]) for (r,p),t in PADS.items() if r==ref]
    note=f"TITANBOT  /  AG01-{variant}   |   {dict(L='Logic 5.02 V',S='Servo 5.22 V')[variant]}   |   R1 {TOP[variant][1]} ohm, R2 10k, R3 13k, C1-C2 10u, C3-C4 47u, C5 22p"
    schematic(dst,project,parts,"TPSM63606 plug-in power board",project,note)
    for ref,(pn,_) in PARTS.items():
        x,y=CENTRES[ref]
        attr="through_hole exclude_from_bom exclude_from_pos_files board_only" if ref.startswith("H") else "through_hole" if ref=="J1" else "smd"
        # In the package library U1 pin 1 is top left, per TI's drawing.
        # Put the 180 degree rotation on the instance so CAM exports it.
        rot=180 if ref=="U1" else 0
        sign=-1 if rot else 1
        lines.append(f'(footprint "AF:{ref}"(layer "F.Cu")(at {pos(x,y)} {rot})(attr {attr})')
        for typ,v in (("reference",ref),("value",pn)):
            lines.append(f'(fp_text {typ} "{v}"(at 0 0)(layer "F.Fab") hide(effects(font(size .5 .5)(thickness .08))))')
        for (r,num),(n,u,v,w,h,drill,_) in PADS.items():
            if ref!=r:continue
            nc=f"unconnected-({r}-{CTRL[int(num)-1]}-Pad{num})" if num else ""
            on=nets[n or nc] if num else 0
            full="/"+n if n else nc
            net=f'(net {on} "{full}")' if on else ""
            if drill:
                style="thru_hole" if num else "np_thru_hole"
                shape=style+" circle"
                layers=f'(drill {drill})(layers "*.Cu" "*.Mask")'
            else:
                shape="smd roundrect"
                layers=f'(layers "F.Cu" "F.Paste" "F.Mask")(roundrect_rratio {.05/min(w,h):.6f})'
                if r=="U1":layers+='(solder_paste_margin -0.025)'
            lines.append(f'(pad "{num}" {shape}(at {sign*(u-x):.6f} {sign*(v-y):.6f} {rot})(size {w} {h}){layers}{net})')
        lines.append(')')
    for n,w,a,b in TRACKS:
        lines.append(f'(segment(start {pos(*a)})(end {pos(*b)})(width {w})(layer "F.Cu")(net {NUM[n]}))')
    for n,x,y,d,h in VIAS:
        lines.append(f'(via(at {pos(x,y)})(size {d})(drill {h})(layers "F.Cu" "B.Cu")(net {NUM[n]}))')
    lines.append('(gr_rect(start 89.84 81.11)(end 110.16 98.89)(stroke(width .05)(type default))(fill none)(layer "Edge.Cuts"))')
    for layer,n,y1,y2 in (("F.Cu","GND",-8.39,8.39),("In1.Cu","GND",-8.39,8.39),("B.Cu","GND",-8.39,8.39),
                            ("In2.Cu","OUT",-8.39,-.61),("In2.Cu","VIN",-.25,8.39)):
        lines.append(f'(zone(net {NUM[n]})(net_name "/{n}")(layer "{layer}")(hatch edge .5)(connect_pads yes(clearance .20))(min_thickness .20)(filled_areas_thickness no)(fill yes(thermal_gap .3)(thermal_bridge_width .3))(polygon(pts(xy 90.34 {90+y1})(xy 109.66 {90+y1})(xy 109.66 {90+y2})(xy 90.34 {90+y2}))))')
    lines.append('(gr_circle(center 101.88 91.8)(end 102.03 91.8)(stroke(width .1)(type default))(fill solid)(layer "F.SilkS"))')
    for x,y,label in [(0,7.64,project+"  "+("5V02" if variant=="L" else "5V22")),(6.5,.65,"IN"),(6.4,-6.9,"OUT")]:
        lines.append(f'(gr_text "{label}"(at {pos(x,y)})(layer "F.SilkS")(effects(font(size .8 .8)(thickness .12))))')
    lines.append(')')
    pcb="\n".join(lines)+"\n"
    (dst/(project+".kicad_pcb")).write_text(pcb,newline="\n")
    for fp in loads(pcb)[1:]:
        if not isinstance(fp,list) or str(fp[0])!="footprint":continue
        name=fp[1].split(":")[1]
        items=[Symbol("footprint"),name,loads("(version 20240108)"),loads('(generator "pcbnew")')]
        for item in fp[2:]:
            t=str(item[0])
            if t=="at":continue
            if t=="fp_text" and str(item[1])=="reference":item[2]="REF**"
            if t=="pad":
                item=[p for p in item if not isinstance(p,list) or str(p[0])!="net"]
                for p in item:
                    if isinstance(p,list) and str(p[0])=="at":p[3:]=[]
            items.append(item)
        (lib/(name+".kicad_mod")).write_text(dumps(items)+"\n",newline="\n")
    for name in ("fp-lib-table","sym-lib-table"):
        shutil.copyfile(BASE/name,dst/name)
    table(dst/"pads.csv","ref pin net x_mm y_mm width height bore function".split(),[[r,p,*v] for (r,p),v in PADS.items()])
    table(dst/"parts.csv","ref part supplier url x_mm y_mm".split(),
          [[r,pn,"Texas Instruments" if r=="U1" else "DigiKey",url,*CENTRES[r]] for r,(pn,url) in PARTS.items() if url])


if __name__=="__main__":
    for var in "LS":
        generate(var)
