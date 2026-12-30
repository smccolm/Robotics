"""Single-sided J distribution boards in KiCad. Pad positions follow the wire model."""
from terminals import design,BASE
from pathlib import Path
import csv

OUT=BASE/'electronics'/'distribution'
OUT.mkdir(exist_ok=True)
PINS,PARTS,LINKS,BONDS=design()
FILES={'Power':'J power star','Logic':'J logic star','Drive':'J driver star','Sonar':'AHCT125 island'}


def write(key,item,rows):
    part,=[p for p in PARTS if p['name']==item]
    cx,cy,cz=part['at']
    w,h,_=part['size']
    def loc(x,y):
        return f'{100+x-cx:.4f} {90-y+cy:.4f}'
    nets={}
    layout=[]
    def addnet(net):
        return nets.setdefault(net,len(nets)+1)
    def pad(label,x,y,net,drill=1.15,diam=2.4):
        num=addnet(net)
        ref='J'+str(len(rows)+1)
        rows.append([key,ref,label,net,x,y,drill,diam])
        layout.append(f'(footprint "TB:Joint" (layer "F.Cu")(at {loc(x,y)})'
            f'(attr through_hole exclude_from_bom exclude_from_pos_files)'
            f'(fp_text reference "{ref}" (at 0 0)(layer "F.SilkS") hide (effects(font(size 0.75 0.75)(thickness 0.12))))'
            f'(fp_text value "{label}" (at 0 0)(layer "F.Fab") hide (effects(font(size 0.75 0.75)(thickness 0.12))))'
            f'(pad "1" thru_hole circle(at 0 0)(size {diam} {diam})(drill {drill})(layers "*.Cu" "*.Mask")(net {num} "{net}")))')
    def route(net,points,width):
        for a,b in zip(points,points[1:]):
            layout.append(f'(segment(start {loc(*a)})(end {loc(*b)})(width {width})(layer "B.Cu")(net {addnet(net)}))')
    for group in BONDS:
        if not group[0].startswith('BUS'): continue
        t=PINS[group[0]]
        x,y,z=t['point']
        if abs(x-cx)>w/2 or abs(y-cy)>h/2: continue
        net=t['net']+'_'+group[0].split('.')[0]
        points=[]
        for name in group:
            x,y,_=PINS[name]['point']
            points.append((x,y))
            g,=[w['awg'] for w in LINKS if w['end']==name]
            pad(name,x,y,net,1.45 if g==18 else 1.15 if g<=24 else .9)
        route(net,points,2.4)
    if key=='Sonar':
        # All three unused gate inputs and enables low. Their outputs have no loads.
        points={}
        for i,n in enumerate(['GND','TRIG','TRIG5','GND','GND','NC6','GND',
                              'NC8','GND','GND','NC11','GND','GND','V5'],1):
            x=round(-5.62+2.54*(i-1 if i<=7 else 14-i),3)
            y=15.19 if i<=7 else 22.81
            points[i]=(x,y)
            pad('U5.'+str(i),x,y,n,.95,1.8)
        pad('C1.1',-8.16,22.81,'V5',.9,1.8)
        pad('C1.2',-8.16,15.19,'GND',.9,1.8)
        route('V5',[(-8.16,22.81),points[14]],.65)
        route('GND',[(-8.16,15.19),points[1],(-5.62,17.15),(9.62,17.15),points[7]],.55)
        route('GND',[points[4],points[5],(4.54,17.15)],.55)
        route('GND',[points[13],points[12],(-.54,19),(7.08,19),points[9]],.55)
        route('GND',[points[10],points[5]],.55)
        # Dedicated wire lands clear of the DIP body. The ground trunk runs
        # under the package, away from the incoming and outgoing trigger.
        for n,i in (('V5',14),('GND',7),('TRIG',2),('TRIG5',3)):
            label='U5.'+n
            x,y,_=PINS[label]['point']
            pad(label,x,y,n,.85,1.65)
            route(n,[points[i],(x,y)],.5)
    pcb=['(kicad_pcb (version 20240108)(generator "pcbnew")(general(thickness 1.6))',
         '(paper "A4")(layers (0 "F.Cu" signal)(31 "B.Cu" signal)(36 "B.SilkS" user "b.silkscreen")(37 "F.SilkS" user "f.silkscreen")(44 "Edge.Cuts" user)(49 "F.Fab" user))',
         '(setup(pad_to_mask_clearance 0))(net 0 "")']
    pcb.extend(f'(net {j} "{n}")' for n,j in nets.items())
    pcb.append(f'(gr_rect(start {100-w/2} {90-h/2})(end {100+w/2} {90+h/2})(stroke(width 0.1)(type default))(fill none)(layer "Edge.Cuts"))')
    (OUT/(key+'.kicad_pcb')).write_text('\n'.join(pcb+layout+[')'])+'\n')


if __name__=='__main__':
    rows=[]
    for k,v in FILES.items(): write(k,v,rows)
    with (OUT/'pads.csv').open('w',newline='') as f:
        c=csv.writer(f,lineterminator='\n')
        c.writerow(['board','ref','pin','net','x_mm','y_mm','drill_mm','land_mm'])
        c.writerows(rows)
    print(len(rows),'distribution pads')
