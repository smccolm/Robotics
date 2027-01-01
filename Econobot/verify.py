"""Check the released assembly using the installed solids and the actual motor equations."""
from design import *
import numpy as np
import csv
from collections import Counter
from simulation import Plant,study
from firmware.control import Regulator
from clearance import readmesh
import service
from budget import budget

def physical():
    from mechanical import cq, supplier, block
    from geometry import coupling
    load=lambda name:cq.importers.importStep(str(CAD/(name+'.step'))).val()
    frame,door,bridge,ring=map(load,['E01','E02','E03','E04'])
    for s in [frame,door,bridge,ring]:
        assert s.isValid() and len(s.Solids())==1
    motor=supplier('motor').rotate((0,0,0),(1,1,1),120).translate((CONFIG['axle'],24.5,24))
    bridge=bridge.translate((CONFIG['axle'],37,0))
    holder=block(0,-7.5,22.5,36.8,77,25)
    # One swept rectangular prism contains every station along the linear slide.
    swept=block(0,-58,22.5,36.8,178,25)
    jobs=[('motor and cradle',motor,frame),('motor and bridge',motor,bridge),
          ('bridge and cradle',bridge,frame),('gate and pack',door,holder),
          ('pack full sweep and rails',swept,frame)]
    for deg in [0,15,30,45,60,75,90]:
        gate=door.rotate((23.15,-49.9,0),(23.15,-49.9,1),deg) if deg else door
        jobs.append(('gate at %d and cradle'%deg,gate,frame))
        if deg==90:jobs.append(('gate and full pack sweep',gate,swept))
    volumes={}
    for description,a,b in jobs:
        volumes[description]=a.intersect(b).Volume()
        print(description,volumes[description],flush=True)
        assert abs(volumes[description])<1.e-5,description
    # Locate each STEP on the centre of the actual outboard bore, not the
    # drawing origin. Hex flats face the Y axis of the supplied part.
    for h in 'LR':
        parts=supplier(h).Solids()
        bore=next(f._geomAdaptor().Cylinder().Location().Coord() for f in parts[5].Faces()
                  if f.geomType()=='CYLINDER' and abs(f._geomAdaptor().Cylinder().Radius()-2)<.0001)
        center=(parts[1].BoundingBox().xmin+parts[5].BoundingBox().xmax)/2
        hub=coupling().rotate((0,0,0),(0,1,0),90).rotate((0,0,0),(1,0,0),90).translate((center,bore[1],bore[2]))
        for i in (1,5):
            key=h+' plate '+str(i)+' and hub'
            volumes[key]=parts[i].intersect(hub).Volume()
            print(key,volumes[key])
            assert abs(volumes[key])<1.e-5
    return volumes

def validate():
    import audit
    audit.check()
    scene=json.loads((OUT/'scene.json').read_bytes())
    b=budget()
    assert b==scene['budget']
    assert max(b['bottle'],b['landed'])<1000
    assert abs(b['landed']-sum(x['landed'] for x in b['items']))<1.e-6
    order=Counter()
    for a in b['items']:
        order[a['id']]+=a['qty']
    unknown=set()
    for a in b['items']:
        if isinstance(a['stock'],int):assert a['stock']>=order[a['id']]
        else:unknown.add(a['id'] if not a.get('used_g') else 'ALPHA')
    assert sum(p['qty'] for p in b['items'] if p.get('used_g'))==10
    with (OUT/'harness.csv').open() as f:wires=list(csv.DictReader(f))
    assert len(wires)==len(set(w['id'] for w in wires))==30
    # Each station has an AB shell. Pair up 3V3 separately from ground.
    # S1 uses both cavities, GP4/5 carry UART1.
    n=len(STATIONS)
    assert order['SH']==n+2*((n+1)//2)+2
    assert order['CR']>=4*n+4 and order['HEAD']==1
    assert order['NUT']==order['MS10']+order['MS18']==12
    assert max(float(w['centerline_mm']) for w in wires[:24])<280
    assert min(float(w['minimum_radius_mm']) for w in wires)>3
    paths={w['id']:w for w in wires}
    for i,k in enumerate(('RL','RR','FR','FL')):
        for j,net in enumerate(('5329.0V.'+str(i+1),'P%d / GP%d'%(PADS[i][1],PINS[i][1]),
                           'P%d / GP%d'%(PADS[i][0],PINS[i][0]),'5329.3V3.'+str(i+1),
                           'M%d-'%(i+1),'M%d+'%(i+1))):
            assert paths[k+str(j+1)]['to']==net,(i,j,k)
    # Rotate each roller to contact. Its axial projection sets the constraint direction.
    probe=Plant(b['grams'])
    contacts=0
    roller_angles={}
    for i,(name,a,side) in enumerate(STATIONS):
        ratios=[]
        for p in scene['parts']:
            if p.get('station')!=name or 'roller' not in p: continue
            u=np.asarray(p['rot']).reshape((3,3))[:,2]
            dx,_,dz=np.asarray(p['p'])-[a*CONFIG['axle'],side*CONFIG['track'],CONFIG['radius']]
            t=np.arctan2(dx,-dz)
            k=u[1]/(u[0]*np.cos(t)+u[2]*np.sin(t))
            ratios.append(float(round(k,4)))
            assert abs(k-probe.vectors[i][0])<1.e-4
            assert abs(a*CONFIG['axle']*k-side*CONFIG['track']-1000*probe.vectors[i][1]*probe.ctrl.k)<1.e-3
        assert len(ratios)==8
        roller_angles[name]=ratios
        contacts+=len(ratios)
    # A swept cylinder contains each wheel at all angles. Axial extraction only increases separation.
    parts=list(readmesh())
    sweep={}
    for name,a,side in STATIONS:
        wheel=np.vstack([v for p,v in parts if p['node']=='wheel'+name])
        inside=min(side*wheel[:,1])
        assert inside>CONFIG['width']/2
        sweep[name]=round(float(inside-CONFIG['width']/2),3)
    # Distance to the entire service prism, allowing for the jacket and half
    # a sample interval. The distance field is 1-Lipschitz along each segment.
    pathGap=float("inf")
    for lead in json.loads((OUT/'leads.json').read_bytes()):
        p=np.asarray(lead['path'])
        distances=np.linalg.norm(np.maximum(abs(p-[0,-58,22.5])-[18.4,89,12.5],0.),axis=1)
        pathGap=min(pathGap,float(distances.min()-lead['r']-.5*np.linalg.norm(np.diff(p,axis=0),axis=1).max()))
    assert pathGap>3
    assert all(p['mat'] in scene['palette'] for p in scene['parts'])
    sections=json.loads((OUT/'clearance.json').read_bytes())
    assert sections['frameMinimum'][0]>.46 and sections['frameChecks']>=12000
    assert not sections['close'] and sections['leadToTread']>20 and sections['doorToTread']>8 and service.screen()['gateToWheel']>2
    assert scene['wires']['minGap']>.1
    assert not scene['wires']['pairs']
    runs=study(b)
    assert runs==json.loads((OUT/'trials.json').read_bytes())
    assert all(not r['fault'] for r in runs[:-1])
    assert runs[-1]['fault'].startswith('Encoder') and runs[-1]['seconds']<.35
    assert runs[0]['peakError']<10
    for _ in range(3000):probe.step()
    assert np.hypot(probe.x,probe.y)<.007 and abs(probe.yaw-4*np.pi)<.05
    for v,delay in [(4,7),(6.2,1)]:
        feedback=Regulator(CONFIG)
        for _ in range(delay):values=feedback.update((.1,0,0),[3]*4,v)
        assert feedback.fault and not any(values)
    print('Passed',contacts,'roller directions and two full laps. Quantity unresolved',sorted(unknown),flush=True)
    mapping=[(station,channel,*PINS[channel-1]) for (station,*_),channel in zip(STATIONS,(4,3,1,2))]
    (ROOT/'firmware/pinmap.py').write_text('# Generated by verify.py. Station, card channel, A and B GPIO.\nSTATIONS='+repr(mapping)+'\nLINK=(4,5)\nLOOP='+repr({k:CONFIG[k] for k in ('radius','track','axle','ratio','edges','vref','rpm','cutoff')})+'\n',encoding='ascii',newline='\n')
    summary=dict(service=dict(**service.screen(),sweptPackToWire=pathGap),cad=physical(),quantitiesUnconfirmed=sorted(unknown),
        wheelToChassisSide=sweep,rollerLateralRatios=roller_angles,
        repeatedLoopEnd=probe.sample()['pose'],caseCount=len(runs),
        inputs={f:digest(ROOT/f) for f in ['build/scene.json','build/clearance.json','build/normals.bin',
            'build/geometry.bin','audit.py','build/circuits.json','build/components.csv','build/leads.json','build/trials.json','verify.py','simulation.py',
            'firmware/control.py','firmware/pinmap.py','clearance.py','service.py','firmware/receiver.py','firmware/remote.py','firmware/pilot.h','firmware/camera.cpp','web/view.js','web/app.js']})
    save(OUT/'verification.json',summary)
if __name__=='__main__':validate()
