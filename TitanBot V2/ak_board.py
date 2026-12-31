"""AK01 pigtail bypass. XY in robot coordinates, +Y toward the return."""
import json
import shutil
from sexpdata import loads,dumps,Symbol
from deck import ROOT,FAB,OUT,table
from deck_board import schematic

DIR=ROOT/"electronics/ak"
PN="T598B226M010ATE070"
LINK="https://www.digikey.com/en/products/detail/kemet/T598B226M010ATE070/16672628"
NAMES=("PAN","JAW_L","JAW_R")
# Model centres, Z denotes the wire axis. Same orientation on all three.
SITES=dict(zip(NAMES,[(117.7,1.,77.1),(127.7,23.,47.1),(127.7,-21.,47.1)]))
NETS=("VS","GND")
WIDTH,DEPTH=5.4,6.2
VIAS=[(1.95*i,1.25*j) for i in (-1,1) for j in (-1,1)]
LANDS={"C1":(2.23,1.80,1.46),"J1":(2.50,1.10,1.)}


def xy(x,y):
    return f"{100+x:.4f} {90-y:.4f}"


def parts():
    for ref,name in (("C1",PN),("J1","Servo tap")):
        yield ref,ref,name,[("1","VS","+"),("2","GND","-")]


def generate():
    lib=DIR/"AF.pretty"
    lib.mkdir(parents=True,exist_ok=True)
    base=ROOT/"electronics/deck"
    cfg=json.loads((base/"Deck.kicad_pro").read_text())
    cfg["meta"]["filename"]="AK.kicad_pro"
    cfg["board"]["design_settings"]["rules"].update(min_clearance=.18,min_track_width=.20,
        min_via_diameter=.6,min_through_hole_diameter=.3,min_hole_clearance=.2)
    cfg["net_settings"]["classes"][0].update(clearance=.18,via_drill=.3)
    (DIR/"AK.kicad_pro").write_text(json.dumps(cfg,indent=2)+"\n",newline="\n")
    shutil.copyfile(base/"fp-lib-table",DIR/"fp-lib-table")
    schematic(DIR,"AK",parts,"Servo cable bypass","AK01",
        "TITANBOT   /   AK01     |     C1 22u 10V    |    J1 underside windows on uncut power leads. Pin 1 is positive. Signal bypasses this board.")
    sch=DIR/"AK.kicad_sch"
    sch.write_text(sch.read_text(encoding="utf-8").replace('(paper "A2")','(paper "A4")'),encoding="utf-8",newline="\n")
    a=['(kicad_pcb(version 20240108)(generator "pcbnew")(general(thickness 0.8))(paper "A4")',
       '(layers(0 "F.Cu" signal)(31 "B.Cu" signal)(35 "F.Paste" user)(36 "B.SilkS" user)(37 "F.SilkS" user)(38 "B.Mask" user)(39 "F.Mask" user)(44 "Edge.Cuts" user)(49 "F.Fab" user))',
       '(setup(pad_to_mask_clearance .04))(net 0 "")(net 1 "/VS")(net 2 "/GND")']
    for ref,_,name,_ in parts():
        top=ref=="C1"
        attr="smd" if top else "smd exclude_from_pos_files"
        angle=90 if top else 0
        a.append(f'(footprint "AF:{ref}"(layer "F.Cu")(at 100 90 {angle})(attr {attr})')
        for k,label in (("reference",ref),("value",name)):
            a.append(f'(fp_text {k} "{label}"(at 0 0)(layer "F.Fab") hide(effects(font(size .5 .5)(thickness .08))))')
        w,h,off=LANDS[ref]
        for k,net in enumerate(NETS,1):
            d=(-1 if k==1 else 1)*off
            loc=f"{d} 0 90" if top else f"0 {-d} 0"
            size=f"{h} {w}" if top else f"{w} {h}"
            layers='"F.Cu" "F.Mask" "F.Paste"' if top else '"B.Cu" "B.Mask"'
            a.append(f'(pad "{k}" smd rect(at {loc})(size {size})(layers {layers})(net {k} "/{net}"))')
        a.append(')')
    for x,y in VIAS:
        net=1 if y<0 else 2
        a.append(f'(via(at {xy(x,y)})(size .60)(drill .30)(layers "F.Cu" "B.Cu")(net {net}))')
        for layer in ("F","B"):
            a.append(f'(segment(start {xy(0,y)})(end {xy(x,y)})(width .50)(layer "{layer}.Cu")(net {net}))')
    a.append(f'(gr_rect(start {xy(-WIDTH/2,DEPTH/2)})(end {xy(WIDTH/2,-DEPTH/2)})(stroke(width .05)(type default))(fill none)(layer "Edge.Cuts"))')
    for side,x,y in (("F",1.91,-2.27),("B",0.,-2.25)):
        mirror='(justify mirror)' if side=="B" else ''
        a.append(f'(gr_text "+"(at {xy(x,y)})(layer "{side}.SilkS")(effects(font(size .8 .8)(thickness .12)){mirror}))')
    a.append(')')
    body="\n".join(a)+"\n"
    (DIR/"AK.kicad_pcb").write_text(body,newline="\n")
    for fp in loads(body)[1:]:
        if not isinstance(fp,list) or str(fp[0])!="footprint":continue
        name=fp[1].split(":")[1]
        items=[Symbol("footprint"),name,loads("(version 20240108)"),loads('(generator "pcbnew")')]
        for item in fp[2:]:
            t=str(item[0])
            if t=="at":continue
            if t=="fp_text" and str(item[1])=="reference":item[2]="REF**"
            if t=="pad":
                item=[v for v in item if not isinstance(v,list) or str(v[0])!="net"]
                for v in item:
                    if isinstance(v,list) and str(v[0])=="at":v[3:]=[]
            items.append(item)
        (lib/(name+".kicad_mod")).write_text(dumps(items)+"\n",newline="\n")
    table(DIR/"parts.csv","ref part supplier url".split(),[["C1",PN,"DigiKey",LINK]])


if __name__=="__main__":
    generate()
