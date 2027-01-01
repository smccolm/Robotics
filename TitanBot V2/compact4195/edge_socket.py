"""AA01 for the 4195 socket stack. Keep the former servo and power datums."""
import re
import uuid

def generate():
    from boards import ROOT, DEST, put
    import pcb
    ref=ROOT/"electronics/edge"
    dest=DEST/"Edge"
    board=(ref/"Edge.kicad_pcb").read_text(encoding="utf-8")
    sch=(ref/"Edge.kicad_sch").read_text(encoding="utf-8")
    # Same 1.57 mm stack as the original viewer, explicit four 35 um layers.
    stack=(DEST/"AG01/AG01.kicad_pcb").read_text().splitlines()[:3]
    stack[0]=stack[0].replace("1.5748","1.57")
    stack[2]=stack[2].replace("0.16)","0.47)").replace("1.0748","0.47").replace("0.02)","0.01)").replace("0.04)","0)")
    board="\n".join(stack+board.splitlines()[3:])
    board=board.replace("120.000 90.000)(end 145.400 152.230","114.700 90.000)(end 145.400 159.115")
    board=board.replace('(net 1 "/A1")','(net 61 "/V5")\n(net 1 "/A1")')
    def part(ref):
        start=board.index('(footprint "TB:'+ref+'"')
        return board[start:board.index('\n)',start)+2]
    for k,title,new,x,y in [("J1","Host lands","TSW-105-07-G-S",131.305,157.115),
                            ("J2","Bias land","TSW-101-07-G-S",116.7,91.905),
                            ("J7","Return source","TSW-101-07-G-S",116.7,100.7)]:
        old=part(k)
        row=old.replace(title,new).replace("(attr smd)","(attr through_hole)")
        row=re.sub(r'\(at [\d.]+ [\d.]+\)',f'(at {x} {y})',row,count=1)
        row=re.sub(r'smd roundrect(\(at [^()]+\)).*?\(net ',r'thru_hole circle\1(size 1.76 1.76)(drill 1.05)(layers "*.Cu" "*.Mask")(net ',row)
        if k=="J2":row=row.replace('27 "/PWM_OE"','61 "/V5"')
        half=6.35 if k=="J1" else 1.27
        row=re.sub(r'\(start [^()]+\)\(end [^()]+\)',f'(start -{half} -1.27)(end {half} 1.27)',row)
        board=board.replace(old,row)
        sch=sch.replace(title,new)
    from local_ports import servo
    board=servo(board)
    sch=sch.replace("5442248","2x TSW-101-07-G-S")
    # Bring the existing 10 k bias onto the PCB. No suspended axial leads.
    r=part("R9").replace("R9","R99").replace("142.650 92.050","119.650 91.905")
    r=r.replace('7 "/D1"','61 "/V5"').replace('11 "/GND"','27 "/PWM_OE"')
    extra=[r]
    def track(x,y,xx,yy,net,w):
        extra.append(f'(segment(start {x} {y})(end {xx} {yy})(width {w})(layer "F.Cu")(net {net}))')
    for i,net in enumerate((11,27,35,36,40)):
        x=round(126.225+2.54*i,3)
        track(x,150.325,x,157.115,net,.8 if i==0 else .42 if i==4 else .22)
    track(116.7,91.905,118.85,91.905,61,.25)
    track(120.45,91.905,128.765,91.905,27,.18)
    track(116.7,100.7,122.05,100.7,16,.18)
    for title,x,y in [("5V",116.7,94.1),("LOOP",117.3,102.9),("J1",122.5,157.1),
                      ("1",124.3,157.1),("4195",140.8,157.1)]:
        extra.append(f'(gr_text "{title}"(at {x} {y})(layer "F.SilkS")(effects(font(size .8 .8)(thickness .13))))')
    board=board.rstrip()[:-1]+"\n"+"\n".join(extra)+"\n)\n"
    sch=sch.replace('(label "PWM_OE"(at 30.480 73.660','(label "V5"(at 30.480 73.660')
    # Use a spare schematic row below the host symbol.
    a=sch.index('(symbol "TB:R9"')
    lib=sch[a:sch.index('\n))',a)+3].replace("R9","R99")
    sch=sch[:a]+lib+"\n"+sch[a:]
    a=sch.index('(symbol(lib_id "TB:R9"')
    instance=sch[a:sch.index('\n(symbol(',a)]
    instance=re.sub(r'\(uuid "([^"]+)"\)',lambda m:'(uuid "'+str(uuid.uuid5(uuid.UUID(m[1]),"AA01.R99"))+'")',instance)
    instance=instance.replace("R9","R99").replace('"D1"','"V5"').replace('"GND"','"PWM_OE"')
    instance=re.sub(r'\(at ([\d.]+) ([\d.]+) ',lambda m:f'(at {float(m[1])-223.52:.3f} {float(m[2])-228.6:.3f} ',instance)
    sch=sch[:a]+instance+"\n"+sch[a:]
    for ext,src in (("pcb",board),("sch",sch),("pro",(ref/"Edge.kicad_pro").read_text())):
        put(dest/("Edge.kicad_"+ext),src)
    pcb.libraries(dest,"Edge")

if __name__=="__main__":
    generate()
