"""Revision J harness. All coordinates in assembly mm. A terminal may be used once."""
from pathlib import Path
import csv

BASE=Path(__file__).resolve().parent
UP=(0,0,1)
X=(1,0,0)
BACK=(-1,0,0)
Y=(0,1,0)
FRONT=(0,-1,0)
PAD='brass'
COLOUR={'SW':'#bd371b','PACK':'#a72a16','FUSED':'#d22e18','RAW':'#df5321','ACT':'#b73e19',
        'VM':'#ed9f13','V5':'#c12418','VS':'#cf1739','V33':'#ef7035','GND':'#23242a',
        'SDA':'#136b92','SCL':'#dbc522','SLEEP':'#853b99','RUN_OK':'#26a86b',
        'PWM_OE':'#bba7ea','FAULT_N':'#da4f87','FAN_TACH':'#f5c91b'}
AWG={20:(.75,.483),18:(1.07,.51),22:(.813,.33),24:(.73,.26),26:(.55,.21),30:(.43,.13)}


def csv_rows(name):
    with (BASE/'electronics'/name).open(encoding='utf8') as f:
        return list(csv.DictReader(f))


def design():
    pins,parts,links,joins={},[],[],[]
    def part(name,at,size,color):
        parts.append(dict(name=name,at=at,size=size,color=color))
    def pin(name,net,x,y,z,axis=UP,origin='proposed',exit=2.0):
        assert name not in pins,name
        pins[name]=dict(net=net,point=[round(v,5) for v in (x,y,z)],axis=axis,exit=exit,origin=origin)
        return name
    def row(key,nets,x,y,z,pitch=2.54,axis=UP,origin='proposed',exit=2):
        for i,net in enumerate(nets.split()):
            pin(key+'.'+net,net,x+i*pitch,y,z,axis,origin,exit)
    def link(a,b,g=30,group='logic',color=None):
        # Field-cut power wiring on Rev J uses 83008. Do not replace
        # the pack maker's own leads or solder directly to cells.
        if g in (18,22,24) and not a.startswith('BAT.'):
            g=20
        n=pins[a]['net']
        assert n==pins[b]['net'],(a,b,n,pins[b]['net'])
        links.append(dict(name=f'W{len(links)+1:03}',net=n,start=a,end=b,group=group,
                          awg=g,width=AWG[g][0],core=AWG[g][1],
                          color=color or COLOUR.get(n,'#77b494' if len(links)%2 else '#ece2ce')))
    bus=0
    def strip(net,targets,x,y,z,pitch=3.2,transverse=False):
        # Each terminal gets its own hole on an unbroken copper strip.
        nonlocal bus
        bus+=1
        way=[]
        for i,target in enumerate(targets):
            name,g,group=target if isinstance(target,tuple) else (target,30,'logic')
            stud=pin('BUS'+str(bus)+'.'+net+'.'+str(i+1),net,x+(pitch*i if transverse else 0),
                     y+(0 if transverse else pitch*i),z,origin='bus',exit=1.7)
            link(name,stud,g,group)
            way.append(stud)
        joins.append(way)
        a,b=[pins[q]['point'] for q in (way[0],way[-1])]
        part('Strip '+net,[(a[0]+b[0])/2,(a[1]+b[1])/2,z-.035],
             [abs(b[0]-a[0])+2.4,abs(b[1]-a[1])+2.4,.07],'#bd7438')

    for p in csv_rows('harness.csv'):
        pin(p['plug']+'.'+p['cavity'],p['destination'],(int(p['cavity'])-11.5)*2.54,
            -27 if p['plug']=='J2' else 27,75.7,origin='carrier')
    for p in csv_rows('permit/placement.csv'):
        if p['reference'].startswith('J'):
            pin('PER.'+p['reference']+'.'+p['pin'],p['net'],86.5+float(p['x_mm']),
                -float(p['y_down_mm']),67.35,origin='permit')
    for p in csv_rows('power-pins.csv'):
        if p['pad']=='1': continue  # EN intentionally open on all three
        key=p['station']
        name={'logic':'L','servo':'S','motor':'M'}[key]
        nets={'2':'RAW' if name=='L' else 'ACT','3':'GND','4':'GND','5':{'L':'V5','S':'VS','M':'VM'}[name]}
        pin(name+'.'+p['pad'],nets[p['pad']],float(p['x']),float(p['y']),float(p['pin_top']),
            X,'Pololu',3.0)
    # Source, service coupling, fuse, separate DC disconnects and high side shunt.
    part('XT30 pack',(-11,-22,36.4),(11,7,6),'#eda530')
    part('XT30 harness',(-21,-22,36.4),(9,7,6),'#e79927')
    for i,(n,y) in enumerate([('PACK',-24),('GND',-20)]):
        pin('BAT.'+n,n,15,y,26.7)
        pin('XF.'+n,n,-5.5,y,36.4,X)
        pin('XM.'+n,n,-25.5,y,36.4,BACK)
        link('BAT.'+n,'XF.'+n,18,'pack')
        joins.append(['XF.'+n,'XM.'+n])
    pin('F1.IN','PACK',-62.445,-20,50,X)
    pin('F1.OUT','FUSED',-69.555,-20,50,BACK)
    link('XM.PACK','F1.IN',18,'pack')
    for key,y in [('MASTER',-20),('CUT',20)]:
        part(key+' switch',(-156,y,50),(26,26,29),'#1b1d22')
        part(key+' rocker',(-156,y,66),(18,20,5),'#aa2817' if key=='CUT' else '#303338')
        for i,n in enumerate(['FUSED','SW'] if key=='MASTER' else ['RAW','ACT','V33','RUN_OK']):
            pin(key+'.'+n,n,-143,y+(-6 if i<2 else 6),45+10*(i%2),X,'fixture')
    link('F1.OUT','MASTER.FUSED',18,'pack')
    pin('INA.IN','SW',-71,15,56)
    pin('INA.OUT','RAW',-71,25,56)
    link('MASTER.SW','INA.IN',18,'pack')
    row('INA','V33 GND SDA SCL',-65,29,56)
    part('J power star',(-66,0,50),(32,21,1.6),'#17603b')
    strip('RAW',[('INA.OUT',18,'pack'),('CUT.RAW',18,'pack'),('L.2',22,'logic5')],-79,2,50.87)
    strip('ACT',[('CUT.ACT',18,'pack'),('M.2',22,'traction'),('S.2',22,'servo5')],-73,-5,50.87,4)
    strip('GND',[('L.3',22,'logic5'),('M.3',22,'traction'),('XM.GND',18,'pack'),('S.3',22,'servo5')],-67,-6,50.87,4)
    for a,b in [('J4.17','PER.J1.4'),('J2.12','PER.J1.5')]:
        link(a,b,30,'inhibit')
    # Driver footprint oriented with VIN at x=71.35, y=-5.08 from board centre.
    for side,s in [('R',-1),('L',1)]:
        top='FLT SLP AIN1 AIN2 BIN2 BIN1 VMM SG'
        bottom='BISEN AISEN AOUT1 AOUT2 BOUT2 BOUT1 VIN PG'
        d='DRV'+side+'.'
        for r,k in [(top,1),(bottom,-1)]:
            for i,t in enumerate(r.split()):
                if t in ['AISEN','BISEN','VMM']: continue
                n={'PG':'GND','SG':'GND','SLP':'SLEEP','FLT':'FAULT_N','VIN':'VM'}.get(t)
                if not n:
                    wheel=('F' if t[0]=='A' else 'R')+side
                    n=wheel+('_' if 'IN' in t else '_OUT')+('A' if t[-1]=='1' else 'B')
                pin(d+t,n,56.11+2.54*i,14*s+k*5.08,49.35 if t in ('VIN','PG') else 48.575,axis=FRONT if t in ('VIN','PG') else UP,origin='2130',exit=2.45 if t in ('VIN','PG') else 2)
        for j,axle in enumerate(('F','R')):
            wh=axle+side
            for i,t in enumerate('AB'):
                link('J2.'+str(4+(2*j+(s<0))*2+i),d+'AB'[j]+'IN'+str(i+1),30,'drive')
                pin(wh+'.'+t,wh+'_OUT'+t,108.4*(1-2*j),25.5*s+8.5,
                    21.7 if (i==0)^(s<0) else 8.6,Y,'3777')
                link(d+'AB'[j]+'OUT'+str(i+1),wh+'.'+t,22,'motors','#2d4a83' if i else '#d99b31')
        # B28 positive and negative radial leads terminate at driver pads, not a remote bus.
        for i,n in enumerate(('VM','GND')):
            pin('C'+side+'.'+n,n,83,14*s+1.75-3.5*i,59.7,(-.9912279,0,-.1321637),'B28',4.62)
            pin(d+'CAP'+str(i),n,71.35+2.54*i,14*s-5.08,51.2,UP,'2130',1.5)
            joins.append([d+('VIN' if i==0 else 'PG'),d+'CAP'+str(i)])
            link('C'+side+'.'+n,d+'CAP'+str(i),30,'traction')
    # Header order from Adafruit 815 STEP and JP3/JP2 nets in the Eagle board.
    for i,n in enumerate(['GND','PWM_OE','SCL','SDA','V33']):
        pin('PCA.'+n,n,54.525+2.54*i,-29.21,59.57,origin='815')
    pin('PCA.VS','VS',48.52,-1.8,64,BACK,'815')
    pin('PCA.RET','GND',48.52,1.7,64,BACK,'815')
    link('S.5','PCA.VS',22,'servo5')
    link('S.4','PCA.RET',22,'servo5')
    link('PER.J2.4','PCA.PWM_OE',30,'inhibit')
    link('PER.J2.3','PCA.GND',30,'inhibit')
    for i,(key,y,z) in enumerate([('PAN',0,77.1),('JAW_L',22,47.1),('JAW_R',-22,47.1)]):
        for j,n in enumerate(['PWM'+str(i),'VS','GND']):
            pin('CH%d.%d'%(i,j),n,67.21+2.54*j,-24.12+2.54*i,67.98,origin='815')
            pin(key+'.'+n,n,114 if i==0 else 124,y+(j-1)*2.0,z,X,'1143')
            link('CH%d.%d'%(i,j),key+'.'+n,26,'tools',['#ec9c36','#c1281c','#513329'][j])
    # OE bias at opposite end of the same bus, after removing factory R7.
    # Both SLP biases are wired to their own driver terminals before the detachable harness.
    pin('R_OE.1','V5',55,26,63)
    pin('R_OE.2','PWM_OE',57.065,29.21,59.57)
    joins.append(['R_OE.2','PCA.PWM_OE'])
    part('OE 10k',(55.9,27.5,62),(1.6,4.1,1.6),'#cdb287')
    for side,s in [('R',-1),('L',1)]:
        part('SLP 1k8 '+side,(66.27,14*s+5.08,53),(4.1,1.65,1.65),'#cdb287')
    # Slave boards. Edge fanouts on B13 and B14 remain provisional until incoming inspection.
    row('IMU','V33 GND SCL SDA',-10,5,50)
    row('TEMP','V33 GND SCL SDA',87,-5,49)
    row('MAG','V33 GND SCL SDA',26,-20,83.4)
    for i,n in enumerate(('V33','GND','BLE_RX','BLE_TX')):
        pin('BLE.'+['VCC','GND','TX','RX'][i],n,-72.55,-31+2.54*i,76.2,X,exit=3.2)
    link('BLE.TX','J4.4',30,'radio')
    link('BLE.RX','J4.5',30,'radio')
    for i,n in enumerate(('GND','V5','FAN_TACH')):
        pin('FAN.'+n,n,-60.1,13.75+i*2.0,86.65,X,'B20')
    link('FAN.FAN_TACH','J4.18',26,'cooling')
    for n,y in [('V5',-11.4),('GND',-8.86)]:
        pin('CAM.'+n,n,103.75,y,113,BACK)
    for i,n in enumerate(('V5','TRIG5','ECHO5','GND')):
        pin('PING.'+n,n,128.2,3.81-i*2.54,32,BACK)
    # SN74AHCT125 on a separate solder island. Its unused gates are tied locally.
    part('AHCT125 island',(2,19,48),(25,15,1.6),'#186648')
    part('AHCT125',(2,19,51),(19.3,6.6,4.4),'#22242c')
    for n,x,y in [('V5',-5.62,22.81),('GND',9.62,15.19),('TRIG',-3.08,15.19),('TRIG5',-.54,15.19)]:
        pin('U5.'+n,n,x,19+(6.10 if y>19 else -6.10),49)  # outboard solder row
    link('U5.TRIG','J4.6',30,'range')
    link('U5.TRIG5','PING.TRIG5',30,'range')
    link('PING.ECHO5','J4.7',30,'range')
    for end,sign,pads in [('F',1,(16,22,1,15)),('R',-1,(17,22,2,18))]:
        for i,(p,y) in enumerate(zip(pads,(-9,-5,5,9))):
            n=pins['J2.'+str(p)]['net']
            term=pin('ENC'+end+'.'+str(i+1),n,43.07*sign,y*sign,31,(-sign,0,0),'axle')
            if i not in (1,2) or i==2 and sign==-1: link(term,'J2.'+str(p),30,'encoder')
    part('J logic star',(-26,0,48),(24,49,1.6),'#17603b')
    part('J driver star',(26,0,48),(22,49,1.6),'#17603b')
    devices=['INA','IMU','MAG','TEMP']
    strip('V5',[('L.5',22,'logic5'),('J2.21',24,'logic5'),('CAM.V5',24,'camera'),
                ('FAN.V5',26,'cooling'),'PER.J1.3','U5.V5','PING.V5','R_OE.1'],-35,-17,48.87,5)
    strip('GND',[('L.4',22,'logic5'),('J2.22',24,'logic5'),('CAM.GND',24,'camera'),
                 'ENCR.2','ENCF.2','BLE.GND','INA.GND','IMU.GND','MAG.GND','TEMP.GND',
                 ('FAN.GND',26,'cooling'),'PER.J1.1','U5.GND','PING.GND'],-31,-21,48.87)
    strip('V33',['J2.1','ENCF.3','BLE.VCC','CUT.V33','INA.V33','IMU.V33','MAG.V33','TEMP.V33','PER.J1.2','PCA.V33'],-27,-17,48.87,4)
    # Encoder A shares the carrier supply. Land it on a separate V33 stud.
    for i,n in enumerate(('SDA','SCL')):
        strip(n,['J2.'+str(19+i)]+[q+'.'+n for q in devices]+['PCA.'+n],-23+4*i,-16,48.87,6)
    strip('VM',[('M.5',22,'traction'),('DRVR.VIN',22,'traction'),('DRVL.VIN',22,'traction')],18,-9,48.87,9)
    strip('GND',[('M.4',22,'traction'),('DRVR.PG',22,'traction'),('DRVL.PG',22,'traction')],22,-9,48.87,9)
    strip('SLEEP',['DRVR.SLP','PER.J2.1','DRVL.SLP'],26,-10,48.87,9)
    strip('FAULT_N',['DRVR.FLT','J4.8','DRVL.FLT'],30,-10,48.87,9)
    strip('RUN_OK',['J4.9','CUT.RUN_OK','PER.J1.6'],34,-10,48.87,9)
    strip('GND',['DRVR.SG','PER.J2.2','DRVL.SG'],26,16,48.87,4,True)
    for n in ['J4.1','J4.21','J4.22']: del pins[n]  # spare carrier returns
    return pins,parts,links,joins
