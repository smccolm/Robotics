"""E2 connectivity and interface audit. Independent expected pin table and physical endpoints."""
import csv, math
import numpy as np
from design import *
from clearance import readmesh, surface

# station -> 5329 channel, A/B physical pads, A/B GPIO
PORTS={'FL':(4,16,17,12,13),'FR':(3,14,15,10,11),
       'RL':(1,1,2,0,1),'RR':(2,4,5,2,3)}
def check():
    board=json.loads((OUT/'scene.json').read_bytes())
    paths=json.loads((OUT/'leads.json').read_bytes())
    table={w['id']:w for w in paths}
    assert len(table)==len(paths)==30
    conductors={}
    def wire(code,start,end,color,what):
        w=table[code]
        assert (start,end,color)==(w['source'],w['dest'],w['color']),code
        assert len(w['path'])>10 and min(w['mm'],w['bend'])>3
        conductors[code]=dict(source=start,destination=end,color=color,
                             function=what,mm=w['mm'],minRadius=w['bend'])
    for station,(ch,pa,pb,ga,gb) in PORTS.items():
        assert tuple(PINS[ch-1])==(ga,gb) and tuple(PADS[ch-1])==(pa,pb)
        jobs=[('5329.0V.'+str(ch),'green','Encoder return'),
              ('P%d / GP%d'%(pb,gb),'ivory','Quadrature B to GP%d'%gb),
              ('P%d / GP%d'%(pa,ga),'yellow','Quadrature A to GP%d'%ga),
              ('5329.3V3.'+str(ch),'blue','3.3 V sensor rail'),
              ('M%d-'%ch,'wire','Bridge %d, output 2'%ch),
              ('M%d+'%ch,'red','Bridge %d, output 1'%ch)]
        for j,job in enumerate(jobs,1):
            wire(station+str(j),station+'.SH.'+str(j),*job)
    wire('B1','5968.red','VIN +','red','Fixed 5 V sink through F1')
    wire('B2','5968.wire','VIN -','wire','Common return')
    wire('C0','U082-X.HY.1','S1.G','wire','Camera ground')
    wire('C1','U082-X.HY.2','S1.V','red','Switched rail via D1, stripe toward camera')
    wire('C2','U082-X.HY.3','P6 / GP4','yellow','Pico TX to G4 RX via R1')
    wire('C3','U082-X.HY.4','P7 / GP5','ivory','G13 TX to Pico RX via R2')
    assert len({w['source'] for w in paths})==len({w['dest'] for w in paths})==30
    assert not {4,5,8,9}.intersection(g for pair in PINS for g in pair)
    inventory=board['components']
    assert {p['ref'] for p in inventory if p['board']=='Harness'}=={'F1','R1','R2','D1'}
    # Wire endpoints must meet the independent hardware in the tessellated release.
    # Use contact centres for the SH pins. Terminals are tested inside the cage.
    hy=[];pins=[];cages=[];clamps=[];posts=[];hardware=[];mounts=[];screws=[]
    for p,v in readmesh():
        name=p['name'];node=p['node']
        if name=='Crimp conductor':cages.append(p['p'])
        if name=='HY ferrule':hy.append(p['p'])
        if name=='SH pin':pins.append(p['p'])
        if name=='Clamp':clamps.append(p['p'])
        if name=='Servo post':posts.append(p['p'])
        if name=='Mount land' and p['p'][2]>65:mounts.append(p['p'][:2])
        if node=='boardScrew' and name.endswith('socket'):screws.append(p['p'][:2])
        if node in ['card','pico','supply','loom'] and v[:,2].max()>65.8 and not p['mesh'].startswith(('ink','copper')):
            hardware.append(v)
    assert len(clamps)==10 and len(cages)==20 and len(hy)==4 and len(pins)==24
    assert sorted(mounts)==sorted(screws)==sorted(map(list,MOUNTS))
    def consume(c,pt,dims,tolerance):
        delta=np.linalg.norm(np.array(c)[:,dims]-np.array(pt)[dims],axis=1)
        assert min(delta)<tolerance,(pt,min(delta))
        return c.pop(int(np.argmin(delta)))
    for k,w in table.items():
        a,b=np.array(w['path'])[[0,-1]]
        if w['station']=='CAM':consume(hy,a,[0,1,2],.16)
        if w['station'] in PORTS:
            p=consume(pins,a,[0,1,2],1.2)
            assert abs(p[2]-a[2])<.01
        if w['dest'].startswith(('P','5329.','S1.')):
            q=b
            p=consume(cages,q,[0,1],.012)
            assert abs(abs(q[2]-p[2])-3.28)<.01
        elif w['dest'].startswith(('M','VIN')):
            p=consume(clamps,b,[0,1],2.21)
            assert abs(b[2]-p[2]-.56)<.01
            assert abs(b[1 if k.startswith('B') else 0]-p[1 if k.startswith('B') else 0])<.02
    assert not (pins or cages or clamps)
    # Screen the complete pin bank and every package, including the selected S1 plug.
    near=surface(np.vstack(hardware))
    access=[]
    for x,y in MOUNTS:
        emin=min(near([x,y,float(z)])[0] for z in np.arange(65.6,90,.12))
        access.append(dict(x=x,y=y,headRadialReserve=emin-2.75,toolRadialReserve=emin-1.45))
        assert emin>2.85,access[-1]
    capacity=CONFIG['encoderLimit']
    draw=4*CONFIG['encoderA']
    assert draw<capacity
    assert CONFIG['maxBridge']>CONFIG['stallA']
    stall=4*CONFIG['stallA']*CONFIG['rail']/CONFIG['vref']
    full=stall+(CONFIG['logicW']+CONFIG['cameraPeakW'])/CONFIG['rail']
    controlled=stall*.68**2+(CONFIG['logicW']+CONFIG['cameraPeakW'])/4.6
    assert controlled<2<full and controlled<CONFIG['portLimit']
    circuits=[
      ['Pack and switch','A1653 → 5968 fixed 5 V → F1 → VIN → SW1','Verify 5 V and polarity before landing the pair. Use the bank alone. Unplug before charging.'],
      ['Logic','5329 → Pico WH, radio off','5 V is below the recommended 6 V. Check for resets under simultaneous motor starts and video.'],
      ['Command bus','GP8 SDA + GP9 SCL → 5329 at 0x6C → PWM → two dual bridges','Verify address, motor polarity and actual PWM on blocks.'],
      ['Encoder supply','3V3 → SH 4. SH 1 → common ground','20 mA estimated against 100 mA available. Confirm actual current.'],
      ['Video and control','S1 V → D1 → HY red. GP4 TX → G4 RX. GP5 RX ← G13 TX.','Keep the 5329 radio load off its logic regulator. Verify D1 voltage drop, common ground and link-loss stop before driving.'],
      ['USB and charging','A2637 → removed A1653. Camera USB-C and Pico USB are service ports.','Disconnect HY and motor power before programming. The camera also contains its own cell.']]
    for st,(c,pa,pb,ga,gb) in PORTS.items():
        circuits.append([st+' · M'+str(c),'PWM → bridge → SH 6/5. SH 3/2 → GP%d/%d'%(ga,gb),
                         'Check phase and sign on blocks. Motor-side edges do not measure hub backlash.'])
    # Separate reference designators on the carrier, WH and harness.
    with (OUT/'components.csv').open('w',newline='',encoding='utf8') as f:
        writer=csv.writer(f)
        writer.writerow(['board','local_id','package','x_mm','y_mm','z_mm','basis'])
        for p in inventory:writer.writerow([p['board'],p['ref'],p['package'],*p['position'],p['basis']])
    assert not hy
    result=dict(wires=conductors,interfaces=circuits,boardScrews=access,contacts=58,
        encoderBudgetA=capacity,encoderEstimateA=draw,
        stallA=stall,unlimitedA=full,limitedA=controlled,fuseA=2,nominalV=5,
        componentEntries=len(inventory),hardwareQualified=False)
    save(OUT/'circuits.json',result)
    print('30 paths, 58 terminations at SH, M20, HY and screw cages. Screw clearances',access)
    return result
if __name__=='__main__':check()
