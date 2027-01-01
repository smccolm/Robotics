"""Two-sided 35 µm axle and hub electronics. Coordinates in mm from upper left."""
from boards import ROOT, DEST, put
from deck_board import schematic
from route import routes
import json

def board(name):
    hub=name=="Hub"
    w,h,t=(6,7,.8) if hub else (27.8,30,1.6)
    parts={}
    def add(ref,value,pins):parts[ref]=(value,pins)
    def sm(net,x,y,a,b):return (net,x,y,a,b,0)
    def hole(net,x,y,d=1.25,bore=.8):return (net,x,y,d,d,bore)
    def pair(ref,pn,n1,n2,x,y):
        add(ref,pn,[sm(n1,x,y,.65,.65),sm(n2,x,y+1,.65,.65)])
    holes=[]
    if hub:
        # DBV-6 top view. INT unused. Each pickup has its own bus.
        add("U1","TMAG5273A1QDBVR",[sm(n,x,y-.08,1.03,.60) for n,x,y in [
            ("SCL",1.7,3.60),("GND",1.7,4.55),("GND",1.7,5.5),
            ("V33",4.3,5.5),("",4.3,4.55),("SDA",4.3,3.60)]])
        add("J1","Anchored pigtail",[hole(n,1.05+i*1.30,1.15,1.04,.6) for i,n in enumerate(["GND","V33","SCL","SDA"])])
        add("C1","100n",[sm("V33",4.05,6.235,.65,.62),sm("GND",3.05,6.235,.65,.62)])
    else:
        # Existing fork support holes, 21 mm pitch. Vertical card, top edge up.
        holes=[hole("",x,26.1,2.6,2.6) for x in (3.4,24.4)]
        pins="V33 M0A M0B H0A H0B - - ID TX - - H1B H1A M1B M1A UPDI - - - GND".split()
        add("U1","ATTINY1616-SSNR",[sm(n if n!="-" else "",9.2 if i<10 else 18.6,
             8.285+min(i,19-i)*1.27,1.85,.62) for i,n in enumerate(pins)])
        for side,x in enumerate([3.3,24.5]):
            for j,prefix in enumerate(["M","H"]):
                tag=prefix+str(side)
                add("J"+str(2+side*2+j),"B4B-ZR",[
                    hole(n,x,3.6+8.5*j+i*1.5,bore=.7) for i,n in enumerate(["V33","GND",tag+"A",tag+"B"])])
        add("J1","Deck XH tail",[hole(n,10.15+i*2.5,2.5,1.8,1.0) for i,n in enumerate(["TX","GND","V33","ID"])])
        add("J6","UPDI pads",[sm(n,11.36+i*2.54,27,1.55,1.55) for i,n in enumerate(["GND","UPDI","V33"])])
        pair("C1","100n","GND","V33",9.2,5.8)
        pair("C2","1u","V33","GND",18.6,5.8)
        for i,(x,n) in enumerate(zip([5.9,7.2,20.6,21.9],["H0A","H0B","H1A","H1B"])):
            pair("R"+str(i+1),"4k7",n,"V33",x,18.0)
    dst=DEST/name
    dst.mkdir(exist_ok=True)
    def sch():
        for ref,(pn,pads) in parts.items():
            yield ref,ref,pn,[(str(i+1),p[0],p[0] or "NC") for i,p in enumerate(pads)]
    schematic(dst,name,sch,"4195 "+name,name,"4195    3.3 V signals only    /    35 um finished both faces")
    pads=[p for pn,pp in parts.values() for p in pp]
    nets={n:i+1 for i,n in enumerate(sorted(set(p[0] for p in pads if p[0])))}
    a=[f'(kicad_pcb(version 20240108)(generator "pcbnew")(general(thickness {t}))(paper "A4")',
       '(layers (0 "F.Cu" signal)(31 "B.Cu" signal)(35 "F.Paste" user)(38 "B.Mask" user)(39 "F.Mask" user)(44 "Edge.Cuts" user)(37 "F.SilkS" user)(49 "F.Fab" user))',
       '(setup(stackup(layer "F.SilkS"(type "Top Silk Screen"))(layer "F.Paste"(type "Top Solder Paste"))'
       '(layer "F.Mask"(type "Top Solder Mask")(thickness .01))(layer "F.Cu"(type "copper")(thickness .035))'
       f'(layer dielectric 1(type "core")(thickness {t-.09:.3f})(material "FR4"))'
       '(layer "B.Cu"(type "copper")(thickness .035))(layer "B.Mask"(type "Bottom Solder Mask")(thickness .01)))(pad_to_mask_clearance .025))',
       '(net 0 "")']
    a.extend(f'(net {i} "/{n}")' for n,i in nets.items())
    for ref,(pn,pp) in parts.items():
        for i,p in enumerate(pp,1):
            if not p[0]:
                n=f"unconnected-({ref}-NC-Pad{i})"
                nets[n]=len(nets)+1
                a.append(f'(net {nets[n]} "{n}")')
    def at(x,y):return f"{100+x:.5f} {80+y:.5f}"
    a.append(f'(gr_rect(start 100 80)(end {at(w,h)})(stroke(width .05)(type default))(fill none)(layer "Edge.Cuts"))')
    for i,(_,x,y,d,b,r) in enumerate(holes,1):
        a.append(f'(footprint "AF:H{i}"(layer "F.Cu")(at {at(x,y)})(attr exclude_from_bom exclude_from_pos_files board_only)(fp_text reference "H{i}"(at 0 0)(layer "F.Fab") hide(effects(font(size .5 .5)(thickness .08))))(pad "" np_thru_hole circle(at 0 0)(size {d} {d})(drill {d})(layers "*.Cu" "*.Mask")))')
    for ref,(pn,pp) in parts.items():
        x0=sum(p[1] for p in pp)/len(pp)
        y0=sum(p[2] for p in pp)/len(pp)
        if hub and ref=="U1":x0=3
        attr="through_hole" if pp[0][-1] else "smd"
        if ref.startswith("J") and not pp[0][-1]:attr+=" exclude_from_pos_files"
        a.append(f'(footprint "AF:{ref}"(layer "F.Cu")(at {at(x0,y0)})(attr {attr})')
        for key,val in [("reference",ref),("value",pn)]:
            a.append(f'(fp_text {key} "{val}"(at 0 0)(layer "F.Fab") hide(effects(font(size .5 .5)(thickness .08))))')
        for i,(n,x,y,d,b,r) in enumerate(pp,1):
            label="/"+n if n else f"unconnected-({ref}-NC-Pad{i})"
            num=nets[n or label]
            shape='thru_hole circle' if r else 'smd rect'
            layers=f'(drill {r})(layers "*.Cu" "*.Mask")' if r else '(layers "F.Cu" "F.Mask"'+('' if ref.startswith("J") else ' "F.Paste"')+')'
            a.append(f'(pad "{i}" {shape}(at {x-x0:.5f} {y-y0:.5f})(size {d} {b}){layers}(net {num} "{label}"))')
        a.append(')')
    for n,l,p,q in routes(w,h,pads+holes):
        if l==2:a.append(f'(via(at {at(*p)})(size .65)(drill .30)(layers "F.Cu" "B.Cu")(net {nets[n]}))')
        else:a.append(f'(segment(start {at(*p)})(end {at(*q)})(width .20)(layer "{"FB"[l]}.Cu")(net {nets[n]}))')
    for label,x,y in ([("1",.60,3.65)] if hub else [
            ("M0",3.3,1),("M1",24.5,1),("H0",3.3,21),("H1",24.5,21),
            ("1",7.5,8.3),("TX - + ID",13.9,4.7),("G UP +",13.9,29),("AX 4195",13.9,23)]):
        a.append(f'(gr_text "{label}"(at {at(x,y)})(layer "F.SilkS")(effects(font(size .8 .8)(thickness .12))))')
    put(dst/(name+".kicad_pcb"),"\n".join(a+[')'])+'\n')
    base=(ROOT/"electronics/ag/L/AGL.kicad_pro").read_text()
    put(dst/(name+".kicad_pro"),base.replace('AGL',name).replace('0.13','0.15'))
    print(name,len(a),flush=True)

if __name__=="__main__":
    board("Axle")
    board("Hub")
