"""Produce AF bridge/backplane files. Schematic and PCB use the same numbered pins."""
import uuid
import json
import math
from xh import XH,TOP,station,ports
from deck import PADS, PARTS, MECH, ELEC, OUT, LAYERS, layout, todo, table

def uid(name):
    return str(uuid.uuid5(uuid.NAMESPACE_URL,"TitanBot/AF/"+name))


def groups():
    for i,(name,value) in enumerate(PARTS.items()):
        ref=name if name[-1].isdigit() else f"X{10+i}"
        pins=[(k.split(".")[-1],*v) for k,v in PADS.items() if k.split(".")[0]==name]
        yield name,ref,value,pins


def stackup(*,outer=.070,inner=.035,prepreg=.200,core=.950,total=1.60,paste=False):
    # Nominal RFQ stack. Deck and AG01 use opposite copper weights.
    layers=[
        ("F.SilkS","Top Silk Screen",0),("F.Mask","Top Solder Mask",.020),
        ("F.Cu","copper",outer),("dielectric 1","prepreg",prepreg),
        ("In1.Cu","copper",inner),("dielectric 2","core",core),
        ("In2.Cu","copper",inner),("dielectric 3","prepreg",prepreg),
        ("B.Cu","copper",outer),("B.Mask","Bottom Solder Mask",.020),
        ("B.SilkS","Bottom Silk Screen",0)]
    if paste:
        layers.insert(1,("F.Paste","Top Solder Paste",0))
        layers.insert(-1,("B.Paste","Bottom Solder Paste",0))
    assert abs(sum(t for _,_,t in layers)-total)<1.e-8
    data=[]
    for name,kind,t in layers:
        key=name if name.startswith("dielectric") else f'"{name}"'
        mat='(material "FR4")' if name.startswith("dielectric") else ''
        height=f'(thickness {t})' if t else ''
        data.append(f'(layer {key}(type "{kind}"){height}{mat})')
    return '(stackup'+"".join(data)+')'


def board(runs):
    num=todo()[1]
    a=['(kicad_pcb(version 20240108)(generator "pcbnew")(general(thickness 1.6))(paper "A3")',
       '(layers (0 "F.Cu" signal)(1 "In1.Cu" power)(2 "In2.Cu" signal)(31 "B.Cu" signal)(38 "B.Mask" user)(39 "F.Mask" user)(36 "B.SilkS" user)(37 "F.SilkS" user)(44 "Edge.Cuts" user)(49 "F.Fab" user))',
       f'(setup{stackup()}(pad_to_mask_clearance 0))(net 0 "")']
    for n,i in num.items():a.append(f'(net {i} "/{n}")')
    nc={}
    for name,ref,label,pins in groups():
        for j,n,*_ in pins:
            if not n:
                nc[ref,j]=f'(net {len(num)+len(nc)+1} "unconnected-({ref}-Pad{j})")'
                a.append(nc[ref,j])
    def pos(x,y):return f"{180+x:.5f} {115-y:.5f}"
    for name,ref,label,pins in groups():
        x,y=pins[0][2:4]
        omitted=" exclude_from_bom exclude_from_pos_files dnp" if "DNP" in label else ""
        a.extend([f'(footprint "AF:{ref}"(layer "F.Cu")(at {pos(x,y)})(attr through_hole{omitted})',
                  f'(fp_text reference "{ref}" (at 0 0)(layer "F.Fab") hide(effects(font(size .75 .75)(thickness .12))))',
                  f'(fp_text value "{label}" (at 0 0)(layer "F.Fab") hide(effects(font(size .75 .75)(thickness .12))))'])
        for j,n,u,v,d,h,_ in pins:
            net=f'(net {num[n]} "/{n}")' if n else nc[ref,j]
            a.append(f'(pad "{j}" thru_hole circle(at {u-x:.5f} {y-v:.5f})(size {d} {d})(drill {h})(layers "*.Cu" "*.Mask"){net})')
        a.append(")")
    for i,(x,y,d,_) in enumerate(MECH):
        a.append(f'(footprint "AF:M{int(10*d)}"(layer "F.Cu")(at {pos(x,y)})(attr through_hole exclude_from_bom exclude_from_pos_files board_only)(fp_text reference "H{i+1}"(at 0 0)(layer "F.Fab") hide(effects(font(size .75 .75)(thickness .12))))(pad "" np_thru_hole circle(at 0 0)(size {d} {d})(drill {d})(layers "*.Cu" "*.Mask")))')
    for r in runs:
        net=num[r["net"]]
        for (x,y,l),(u,v,m) in zip(r["path"],r["path"][1:]):
            if l!=m:
                assert x==u and y==v
                a.append(f'(via(at {pos(x,y)})(size 1)(drill .5)(layers "F.Cu" "B.Cu")(net {net}))')
            else:
                a.append(f'(segment(start {pos(x,y)})(end {pos(u,v)})(width {r["width"]})(layer "{LAYERS[l]}")(net {net}))')
    a.extend(['(gr_rect(start 27 72)(end 312 158)(stroke(width .05)(type default))(fill none)(layer "Edge.Cuts"))',
              f'(zone(net {num["GND"]})(net_name "/GND")(layer "In1.Cu")(hatch edge .5)(connect_pads yes(clearance .25))(min_thickness .20)(filled_areas_thickness no)(fill yes(thermal_gap .3)(thermal_bridge_width .3))(polygon(pts(xy 27.5 72.5)(xy 311.5 72.5)(xy 311.5 157.5)(xy 27.5 157.5))))'])
    # Keep point-to-point routes and reinforce on the two outer layers.
    for layer,n in (("F.Cu","VS"),("B.Cu","V5")):
        a.append(f'(zone(net {num[n]})(net_name "/{n}")(layer "{layer}")(hatch edge .5)(connect_pads yes(clearance .25))(min_thickness .25)(filled_areas_thickness no)(fill yes(thermal_gap .3)(thermal_bridge_width .3))(polygon(pts(xy 27.5 72.5)(xy 311.5 72.5)(xy 311.5 157.5)(xy 27.5 157.5))))')
    # Labels are offset from the drill field to keep solder access clear.
    labels=[(-142.5,28,"CUT"),(-142.5,-28,"MAIN"),(-142.5,0,"AF01"),(9,39,"TITANBOT    /    AF01 AV"),(-65,-15,"F1"),(-55,-32,"BAT +"),(-51,-21,"-")]
    # Print the keyed edge and a pin 1 pointer on the header mounting
    # face. A lower header is viewed through a flip about the chassis X axis.
    for n in XH:
        (x,y,_),theta=station(n)
        points=ports(n)
        layer="F.SilkS" if n in TOP else "B.SilkS"
        mirror="" if n in TOP else "(justify mirror)"
        ux,uy=round(math.cos(math.radians(theta))),round(math.sin(math.radians(theta)))
        s=1 if n in TOP else -1
        def xy(u,v):return pos(x+u*ux+s*v*uy,y+u*uy-s*v*ux)
        span=(len(points)-1)*1.25
        a.append(f'(gr_line(start {xy(-span-.95,2.65)})(end {xy(span+.95,2.65)})(stroke(width .18)(type default))(layer "{layer}"))')
        # Keep the pin-one triangle visible after fitting the 2.35 mm deep wall.
        a.append(f'(gr_poly(pts(xy {xy(span+1.60,2.65)})(xy {xy(span+1.12,3.47)})(xy {xy(span+2.08,3.47)}))(stroke(width .12)(type default))(fill yes)(layer "{layer}"))')
        angle=0 if ux else 90
        a.append(f'(gr_text "{n}"(at {xy(0,-4.75 if n=="ENCF" else 3.88)} {angle})(layer "{layer}")(effects(font(size .86 .86)(thickness .15)){mirror}))')
    labels.extend([(-36.5,22,"2862"),(33.5,-23,"TEST")])
    for j,name in enumerate(("CL","DA","G","+","NC")):
        a.append(f'(gr_text "{name}"(at {pos(-30.63-2.54*j,31.5)})(layer "F.SilkS")(effects(font(size .80 .80)(thickness .13))))')
    for n in ("TEMP","AA1","AA2","AA3"):
        _,x,y,*_=PADS[n+".1"]
        labels.append((x+4.2 if n=="AA2" else x,y if n=="AA2" else y-3.,n))
    for ref in ("C4","C5"):
        _,x,y,*_=PADS[ref+".1"]
        a.append(f'(gr_circle(center {pos(x+1.25,y)})(end {pos(x+4.80,y)})(stroke(width .14)(type default))(fill none)(layer "B.SilkS"))')
        a.append(f'(gr_text "+"(at {pos(x-1.65,y)})(layer "B.SilkS")(effects(font(size .8 .8)(thickness .12))(justify mirror)))')
        a.append(f'(gr_text "{ref}"(at {pos(x+1.25,y+2.12)})(layer "B.SilkS")(effects(font(size .8 .8)(thickness .13))(justify mirror)))')
    for x,y,name in labels:
        a.append(f'(gr_text "{name}"(at {pos(x,y)})(layer "F.SilkS")(effects(font(size 1 1)(thickness .18))))')
    a.append(")")
    (ELEC/"Deck.kicad_pcb").write_text("\n".join(a)+"\n",newline="\n")


def schematic(directory=ELEC,project="Deck",parts=groups,subtitle="Compact control deck",revision="AF01",
              note="TITANBOT   /   AF01     •     Module connections     |     Switch run position links 2–3 and 5–6"):
    doc=uid(project)
    a=[f'(kicad_sch(version 20231120)(generator "eeschema")(uuid "{doc}")(paper "A2")(title_block(title "{subtitle}")(rev "{revision}"))(lib_symbols']
    placed=[]
    lib=[]
    def prop(n,v,x,y):
        return f'(property "{n}" "{v}"(at {x} {y} 0)(effects(font(size 1.15 1.15))))'
    # Pack functional groups vertically, keeping named connectors together.
    y=16
    x=16
    for name,ref,label,pins in parts():
        nr=(len(pins)+1)//2
        if y+nr*2+5>144:
            y=16
            x+=49
        xx,yy=x*1.27,y*1.27
        title=name+"  /  "+label
        sym=f"AF:{ref}"
        omit=project=="Deck" and "DNP" in label
        bom="no" if omit else "yes"
        flags="(dnp yes)" if omit else ""
        lib.extend([f'(symbol "{sym}"(pin_names(offset .65))(in_bom {bom})(on_board yes)',
                    prop("Reference",ref,12,5),prop("Value",label,12,3),
                    f'(property "Footprint" "{sym}"(at 0 0 0)(effects(font(size 1 1))(hide yes)))',
                    f'(symbol "{ref}_0_1"(rectangle(start 2.54 1.27)(end 22.86 {1.27-nr*2.54})(stroke(width .25)(type default))(fill(type background))))',
                    f'(symbol "{ref}_1_1"'])
        placed.extend([f'(symbol(lib_id "{sym}")(at {xx} {yy} 0)(unit 1)(in_bom {bom})(on_board yes){flags}(uuid "{uid(ref)}")',
                    prop("Reference",ref,xx+12.7,yy-5.08),prop("Value",label,xx+12.7,yy-3.175),
                    f'(property "Footprint" "{sym}"(at {xx} {yy} 0)(effects(font(size 1 1))(hide yes)))'])
        labels=[]
        for i,(num,net,*extra) in enumerate(pins):
            rt=i>=nr
            dx=25.4 if rt else 0
            dy=(len(pins)-1-i if rt else i)*2.54
            pinname=extra[0] if len(extra)==1 else net or "~"
            lib.append(f'(pin passive line(at {dx} {-dy:.3f} {180 if rt else 0})(length 2.54)(name "{pinname}"(effects(font(size .83 .83))))(number "{num}"(effects(font(size .78 .78)))))')
            placed.append(f'(pin "{num}"(uuid "{uid(ref+"."+num)}"))')
            p=f"{xx+dx:.3f} {yy+dy:.3f}"
            labels.append(f'(label "{net}"(at {p} {0 if rt else 180})(effects(font(size 1 1))(justify {"left" if rt else "right"} bottom)))'
                          if net else f'(no_connect(at {p})(uuid "{uid(ref+"nc"+num)}"))')
        lib.append("))")
        placed.append(f'(instances(project "{project}"(path "/{doc}"(reference "{ref}")(unit 1)))))')
        placed.extend(labels)
        y+=nr*2+10
    assert x<426
    a.extend(lib+[")"]+placed)
    a.extend([f'(text "{note}"(exclude_from_sim no)(at 12 9 0)(effects(font(size 2.4 2.4))(justify left bottom)))',
              '(sheet_instances(path "/"(page "1"))))'])
    (directory/(project+".kicad_sch")).write_text("\n".join(a)+"\n",encoding="utf-8",newline="\n")
    (directory/"AF.kicad_sym").write_text('(kicad_symbol_lib(version 20231120)(generator "kicad_symbol_editor")\n'+
        "\n".join(lib).replace('(symbol "AF:', '(symbol "')+")\n",encoding="utf-8",newline="\n")
    (directory/"sym-lib-table").write_text('(sym_lib_table(lib(name "AF")(type "KiCad")(uri "${KIPRJMOD}/AF.kicad_sym")(options "")(descr "AF01")))\n')


def library():
    import sexpdata as sex
    from pathlib import Path
    d=ELEC/"AF.pretty"
    d.mkdir(exist_ok=True)
    base=ELEC.parent/"edge"
    for key in ("fp-lib-table","sym-lib-table"):
        (ELEC/key).write_text((base/key).read_text().replace("TB","AF"),newline="\n")
    (ELEC/"Deck.kicad_pro").write_text((base/"Edge.kicad_pro").read_text().replace("Edge.kicad_pro","Deck.kicad_pro").replace("0.15","0.18"),newline="\n")
    for fp in sex.loads((ELEC/"Deck.kicad_pcb").read_text())[1:]:
        if not isinstance(fp,list) or str(fp[0])!="footprint":continue
        ref=fp[1].split(":")[1]
        items=[sex.Symbol("footprint"),ref,sex.loads("(version 20240108)"),sex.loads('(generator "pcbnew")')]
        for item in fp[2:]:
            t=str(item[0])
            if t=="at":continue
            if t=="fp_text" and str(item[1])=="reference":item[2]="REF**"
            if t=="pad":item=[p for p in item if not isinstance(p,list) or str(p[0])!="net"]
            items.append(item)
        (d/(ref+".kicad_mod")).write_text(sex.dumps(items)+"\n",newline="\n")


if __name__=="__main__":
    layout()
    ELEC.mkdir(exist_ok=True)
    runs=json.loads((OUT/"af-routes.json").read_bytes())
    assert all(r["path"] for r in runs)
    board(runs)
    schematic(revision="AF01 AV",note="AF01 AV    /    X53 Pololu 2862    1 SCL    2 SDA    3 GND    4 VIN    /    Leave VDD and SA0 open    /    X55 test pads only    /    AW    X36 and X41 empty    /    Fit one 1k8 across SLP and SG on each 2130")
    library()
    table(ELEC/"contacts.csv","group ref value pin net x_mm y_mm pad_mm hole_mm terminal".split(),
        [[k,r,label,*p] for k,r,label,pins in groups() for p in pins])
