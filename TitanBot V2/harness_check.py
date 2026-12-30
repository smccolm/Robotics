"""Pin-level checks, open-wire tests, DC load flow and routed geometry measurements."""
import csv
import hashlib
import json
from itertools import product
from collections import Counter
from pathlib import Path
import numpy as np
from scipy.spatial import cKDTree
from terminals import BASE, design
from wire_grid import sample

OUT=BASE/'results'
SOURCE=OUT/'harness.json'
# Nominal copper resistance at 20 C, ohm/km. The circuit screen includes
# 40 K of conductor warming and 2 milliohms of joints per cut length.
COPPER={20:33.31,18:20.95,22:52.96,24:84.22,26:133.9,30:338.6}
def measure(w):
    pts=np.array(w['points'])
    length=float(np.linalg.norm(np.diff(pts,axis=0),axis=1).sum())
    if w['name']=='RF': return length,150,None,None
    cut=int(np.ceil((length*1.05+10)/5))*5
    r=COPPER[w['awg']]*1.1572*cut/1e6+.002
    # Local 1 mm chord circumradii of the insulated run only. This is a screen.
    cable=sample(pts[1:-1],1.)
    a,b=np.diff(cable,axis=0)[:-1],np.diff(cable,axis=0)[1:]
    norm=lambda v:np.linalg.norm(v,axis=1)
    bend=norm(a)*norm(b)*norm(a+b)/np.maximum(2*norm(np.cross(a,b)),1e-12)
    return length,cut,r,float(bend.min(initial=1e6))


def matrix(data):
    pins,parts,links,bonds=design()
    assert json.loads(json.dumps(pins))==data['terminals']
    assert bonds==data['bonds'] and json.loads(json.dumps(parts))==data['parts']
    wires={w['name']:w for w in data['wires']}
    assert len(wires)==len(links)+1==len(data['wires'])
    for link in links:
        w=wires[link['name']]
        assert all(w[k]==v for k,v in link.items()),w['name']
        for k,i in [('start',0),('end',-1)]:
            pin=pins[w[k]]
            assert pin['net']==w['net'] and np.allclose(pin['point'],w['points'][i]),w
    assert {w['net'] for w in wires.values() if w['start'].endswith('.5') and w['start'][0] in 'LMS' and len(w['start'])==3}=={'V5','VM','VS'}
    for name in 'LMS':
        for i in range(2,6):
            term=name+'.'+str(i)
            w,=[w for w in wires.values() if term in (w['start'],w['end'])]
            assert not (w['start'].startswith(name+'.') and w['end'].startswith(name+'.'))
    return wires


def components(data,wires,master=True,cut=True,skip=None):
    # Hard contacts and copper only. Never merge terminals just because a
    # string on the drawing matches. No implicit path through a regulator.
    roots={key:key for key in data['terminals']}
    def find(k):
        while roots[k]!=k: k=roots[k]
        return k
    def bond(*keys):
        for other in keys[1:]: roots[find(other)]=find(keys[0])
    for a in data['bonds']: bond(*a)
    for key in 'LMS': bond(key+'.3',key+'.4')
    bond('J2.1','J2.2')
    bond('PER.J1.1','PER.J2.2','PER.J2.3')
    bond('PCA.RET','PCA.GND',*[f'CH{i}.2' for i in range(3)])
    bond('PCA.VS',*[f'CH{i}.1' for i in range(3)])
    for d in ('DRVL','DRVR'): bond(d+'.PG',d+'.SG')
    for w in wires.values():
        if w['name'] not in (skip,'RF'): bond(w['start'],w['end'])
    # Look for cross-net shorts before introducing fuse, shunt and switches.
    names={}
    for k,pin in data['terminals'].items():
        assert names.setdefault(find(k),pin['net'])==pin['net'],k
    if skip is None:
        for n in set(names.values()):
            assert list(names.values()).count(n)==1,n
    bond('F1.IN','F1.OUT')
    bond('INA.IN','INA.OUT')
    if master: bond('MASTER.FUSED','MASTER.SW')
    if cut:
        bond('CUT.RAW','CUT.ACT')
        bond('CUT.V33','CUT.RUN_OK')
    return {k:find(k) for k in roots}


def continuity(data,wires):
    for master,cut in product((False,True),repeat=2):
        c=components(data,wires,master,cut)
        assert (c['BAT.PACK']==c['L.2'])==master
        for k in 'MS': assert (c['BAT.PACK']==c[k+'.2'])==(master and cut)
        assert (c['J2.1']==c['PER.J1.6'])==cut
        assert len({c[k] for k in ('BAT.PACK','BAT.GND','L.5','S.5','M.5','J2.1')})==6
        for station,node in [('L','J2.21'),('S','PCA.VS'),('M','DRVR.VIN'),('M','DRVL.VIN')]:
            assert c[station+'.5']==c[node]
            assert c[station+'.4']==c[station+'.3']==c['BAT.GND']
        for key in ['IMU','TEMP','INA','PCA','MAG']:
            for i,n in [(19,'SDA'),(20,'SCL')]:
                assert c[key+'.'+n]==c['J2.'+str(i)]
            assert c[key+'.V33']==c['J2.1']
        for i,wheel in enumerate(('FL','FR','RL','RR')):
            d='DRV'+wheel[1]+'.'+('A' if i<2 else 'B')
            for j,letter in enumerate('AB'):
                assert c[d+'IN'+str(j+1)]==c['J2.'+str(4+2*i+j)]
                assert c[d+'OUT'+str(j+1)]==c[wheel+'.'+letter]
        assert c['J4.4']==c['BLE.TX'] and c['J4.5']==c['BLE.RX']
        assert c['J4.8']==c['DRVL.FLT']==c['DRVR.FLT']
        assert c['PER.J2.1']==c['DRVL.SLP']==c['DRVR.SLP']
        assert c['PER.J2.4']==c['PCA.PWM_OE']
    rows=[]
    for k,w in wires.items():
        if k=='RF': continue
        c=components(data,wires,skip=k)
        rows.append([k,w['start'],w['end'],int(c[w['start']]==c[w['end']])])
    return rows


N_PATH=.0065  # N acceptance ceiling including monitor package, pads and copper
LOGIC=[('J2.21','J2.22',.5),('CAM.V5','CAM.GND',.28),('FAN.V5','FAN.GND',.17),
       ('PER.J1.3','PER.J1.1',.02),('PING.V5','PING.GND',.02),('U5.V5','U5.GND',.01)]


def passive(data,wires,ocv,resistance,contact,legacy,rmon):
    # Modified nodal analysis with controlled current sinks at converter
    # inputs. Outputs share returns with their own input, never with VOUT.
    edges=[]
    def add(a,b,r,emf=0): edges.append((a,b,r,emf))
    for w in wires.values():
        if w['net'] in ('PACK','FUSED','SW','RAW','ACT','VM','V5','VS','GND'):
            add(w['start'],w['end'],measure(w)[2])
    for chain in data['bonds']:
        if data['terminals'][chain[0]]['net'] not in ('PACK','VM','GND','RAW','ACT','V5'):continue
        for a,b in zip(chain,chain[1:]): add(a,b,.001)
    for a,b,r in [('F1.IN','F1.OUT',.018 if legacy else .014),('MASTER.FUSED','MASTER.SW',contact),
                  ('INA.IN','INA.OUT',rmon),('CUT.RAW','CUT.ACT',contact),
                  ('PCA.GND','PCA.RET',.004),('PER.J1.1','PER.J2.2',.004),
                  ('PER.J1.1','PER.J2.3',.004),('DRVL.SG','DRVL.PG',.003),
                  ('DRVR.SG','DRVR.PG',.003)]: add(a,b,r)
    for i in range(3):
        add('PCA.VS',f'CH{i}.1',.012)
        add('PCA.RET',f'CH{i}.2',.005)
    add('BAT.PACK','BAT.GND',resistance,ocv)
    return edges


def stamp(edges):
    nodes=sorted(set(x for e in edges for x in e[:2]))
    idx={x:i for i,x in enumerate(nodes)}
    A=np.zeros((len(nodes),len(nodes)))
    rhs=np.zeros(len(nodes))
    for a,b,r,emf in edges:
        i,j=idx[a],idx[b]
        A[i,i]+=1/r; A[j,j]+=1/r
        A[i,j]-=1/r; A[j,i]-=1/r
        rhs[i]+=emf/r; rhs[j]-=emf/r
    A[idx['BAT.GND'],idx['BAT.GND']]+=1e5
    return idx,A,rhs


def dc(data,wires,ocv,vm,vs,logic,resistance=None,*,legacy=False,revision="L",
       contact=None,efficiency=.90,servo_v=5.,split=(1/3,1/3,1/3)):
    # L specifies a new supplier-built source and screens both external
    # disconnects by four-wire measurement. K and the old 5 A control keep
    # the original source and contact assumptions for paired comparisons.
    buffered=not legacy and revision in ("L","N")
    if resistance is None: resistance=.050 if buffered else .115
    if contact is None: contact=.004 if buffered else .012
    rmon=N_PATH if revision=="N" else .010
    edges=passive(data,wires,ocv,resistance,contact,legacy,rmon)
    assert len(split)==3 and min(split)>=0 and abs(sum(split)-1)<1.e-9
    loads=[('L',logic,5.,efficiency),('M',vm,3.3,.86),('S',vs,servo_v,efficiency)]
    for key,current,v,eff in loads:
        edges.append((key+'.3',key+'.4',.002,0))
        edges.append((key+'.5',key+'.4',.014,v))
    idx,A,rhs=stamp(edges)
    vin=dict.fromkeys('LMS',ocv)
    for _ in range(24):
        rhs1=rhs.copy()
        def sink(a,b,current):
            rhs1[idx[a]]-=current
            rhs1[idx[b]]+=current
        for key,current,v,eff in loads:
            sink(key+'.2',key+'.3',current*v/(max(4,vin[key])*eff))
        for a,b,fraction in LOGIC:sink(a,b,logic*fraction)
        for side in ('L','R'):sink('DRV'+side+'.VIN','DRV'+side+'.PG',vm/2)
        for k,fraction in zip(['PAN','JAW_R','JAW_L'],split):sink(k+'.VS',k+'.GND',vs*fraction)
        sol=np.linalg.solve(A,rhs1)
        def diff(a,b): return sol[idx[a]]-sol[idx[b]]
        vin={k:diff(k+'.2',k+'.3') for k in 'LMS'}
    assert np.max(abs(A@sol-rhs1))<1e-7
    out={'ocv':ocv,'load5':logic,'loadVM':vm,'loadVS':vs,
         'pack_A':diff('INA.IN','INA.OUT')/rmon,'shunt_V':diff('INA.OUT','INA.GND'),
         'battery_ref_V':diff('INA.OUT','BAT.GND'),'return_lift_V':diff('INA.GND','BAT.GND'),
         'logic_in':vin['L'],'drive_in':vin['M'],'servo_in':vin['S'],
         'esp':diff('J2.21','J2.22'),'cam':diff('CAM.V5','CAM.GND'),
         'vm_min':min(diff(k+'.VIN',k+'.PG') for k in ('DRVL','DRVR')),
         'servo_min':min(diff(k+'.VS',k+'.GND') for k in ('PAN','JAW_R','JAW_L')),
         'peak_signal_ground_A':max(abs(diff(k+'.PG',k+'.SG')/.003) for k in ('DRVL','DRVR'))}
    # After dropout the regulated values are only hypothetical.
    # Approximate D24V50F5 dropout rises from 0.7 V to 1.5 V at 5 A.
    # K adds a 50 mV modelling allowance above the dropout estimate.
    def minimum(amps): return 6 if legacy else max(6,5.75+.16*amps)
    out['servo_margin']=vin['S']-max(6.,minimum(vs)+servo_v-5.)
    out['input_margin']=min(out['servo_margin'],vin['L']-minimum(logic),vin['M']-4.5)
    out['pack_margin']=(5 if legacy else 10)-out['pack_A']
    rails=(out['input_margin']>=0 and out['shunt_V']>=6.4 and vm<=2.5
           and max(logic,vs)<=5 and min(out['esp'],out['cam'],out['servo_min'])>=4.75)
    if buffered:
        rails=rails and out['shunt_V']>=(6.85 if out['pack_A']>4.5 else 6.70)
    out['screen']=int(rails and out['pack_A']<=4.5)
    out['pulse']=int(rails and out['pack_A']<=(4.5 if legacy else 5.65))
    return {k:round(float(v),5) for k,v in out.items()}


def distances(wires):
    # Split long edges without changing the original polyline. Compute the
    # minimum between finite segments, including interior skew pairs.
    segments=[]
    for w in wires:
        p=np.array(w['points'])
        n=np.ceil(np.linalg.norm(np.diff(p,axis=0),axis=1)/.8).astype(int).clip(1)
        t=np.arange(n.sum())
        index=np.repeat(np.arange(len(n)),n)
        frac=((t-np.repeat(n.cumsum()-n,n))/n[index])[:,None]
        segments.append(np.vstack((p[index]+frac*(p[index+1]-p[index]),p[-1])))
    u=np.vstack([a[:-1] for a in segments])
    delta=np.vstack([np.diff(a,axis=0) for a in segments])
    ids=np.repeat(np.arange(len(wires)),[len(a)-1 for a in segments])
    r=np.array([w['width'] for w in wires])[ids]
    a,b=cKDTree(u+.5*delta).query_pairs(3.35,output_type='ndarray').T
    distinct=ids[a]!=ids[b]
    a,b=a[distinct],b[distinct]
    base=u[a]-u[b]
    x,y=delta[a],delta[b]
    dot=lambda f,g:np.einsum('ij,ij->i',f,g)
    xx,yy,xy=dot(x,x),dot(y,y),dot(x,y)
    px,py=dot(base,x),dot(base,y)
    det=xx*yy-xy**2
    t=(xy*py-yy*px)/np.maximum(det,1e-20)
    s=(xx*py-xy*px)/np.maximum(det,1e-20)
    def distance(t,s):
        v=base+x*t[:,None]-y*s[:,None]
        return np.sqrt(dot(v,v))
    best=np.where((t>=0)&(s>=0)&(t<=1)&(s<=1)&(det>1e-20),distance(t,s),np.inf)
    for j in (np.zeros_like(s),np.ones_like(s)):
        best=np.minimum(best,distance(j,((py+xy*j)/yy).clip(0,1)))
        best=np.minimum(best,distance(((xy*j-px)/xx).clip(0,1),j))
    gap=best-r[a]-r[b]
    i=gap.argmin()
    return round(float(gap[i]),5),[wires[ids[t[i]]]['name'] for t in (a,b)]


def table(file,header,rows):
    with file.open('w',newline='',encoding='utf8') as f:
        w=csv.writer(f,lineterminator='\n')
        w.writerow(header)
        w.writerows(rows)


def pulse_test(demand,buffered=True,*,metered=False,three_series=False):
    # Exercise the same C++ controller as the target. Refresh the link
    # while maintaining demand to isolate the supply trip from timeouts.
    from control import Controller
    c=Controller(rl809=True)
    if three_series: c.use_three_series()
    elif metered: c.use_metered()
    elif buffered: c.use_buffered()
    assert c.send(0,1)
    for ms in range(0,301,10):
        if ms%50==0: assert c.send(ms,2,(.3,0,0,0,.3))
        c.tick(ms,v=demand['shunt_V'],a=demand['pack_A'])
        if c.state!=1:
            assert not any(c.out)
            return ms,c.state
    return None,1


def run():
    data=json.loads(SOURCE.read_text())
    wires=matrix(data)
    faults=continuity(data,wires)
    table(OUT/'open-wires.csv',['wire','start','end','parallel_path_remains'],faults)
    rows=[]
    for key,w in sorted(wires.items()):
        length,cut,r,bend=measure(w)
        rows.append([key,w['group'],w['start'],w['end'],w['net'],w['awg'] or 'coax',
                     round(length,2),cut,round(r*1000,3) if r else '',round(bend,3) if bend else ''])
    table(BASE/'electronics/circuit.csv','wire group contact_A contact_B signal AWG path_mm allowance_cut_mm hot_mOhm bend_screen_mm'.split(),rows)
    tests=[dc(data,wires,v,*q) for v in (8.4,7.4,6.8,6.4)
           for q in [(.45,.40,.95),(.95,1.5,1.25),(2.3,3.0,1.5)]]
    for t in tests:
        t['disable_ms'],t['controller_state']=pulse_test(t)
    corners=[]
    for v,r,case in product((8.4,7.4,7.2,6.8,6.4),(.04,.05,.065,.08,.115,.15,.20),range(3)):
        t=dc(data,wires,v,*[(.45,.4,.95),(.95,1.5,1.25),(2.3,3.,1.5)][case],resistance=r)
        t['pack_ohms']=r
        t['disable_ms'],t['controller_state']=pulse_test(t)
        corners.append(t)
    table(OUT/'pack-sensitivity.csv',corners[0].keys(),[t.values() for t in corners])
    stress=[]
    for v,r,sw,eff in product((8.4,7.6,7.4,7.2,7.0,6.8),(.04,.05,.065,.115),(.004,.008,.012),(.85,.90,.95)):
        t=dc(data,wires,v,2.3,3.,1.5,resistance=r,contact=sw,efficiency=eff)
        t.update(pack_ohms=r,switch_ohms=sw,buck_efficiency=eff)
        t['disable_ms'],t['controller_state']=pulse_test(t)
        stress.append(t)
    table(OUT/'servo-corners.csv',stress[0].keys(),[t.values() for t in stress])
    # Account for unequal loads and the supplier's full 4% setpoint range.
    # A selected module must also meet the terminal voltage requirement.
    outputs=[]
    for volts,eff,j in product((4.80,4.98,5.,5.02,5.20),(.85,.90,.95),range(4)):
        currents=[1.,1.,1.]
        if j<3: currents=[1.5 if i==j else .75 for i in range(3)]
        t=dc(data,wires,7.4,2.3,3.,1.5,efficiency=eff,servo_v=volts,
             split=[amps/3 for amps in currents])
        t.update(setpoint_V=volts,buck_efficiency=eff,pan_A=currents[0],right_A=currents[1],left_A=currents[2])
        outputs.append(t)
    table(OUT/'servo-output.csv',outputs[0].keys(),[t.values() for t in outputs])
    table(OUT/'load-flow.csv',tests[0].keys(),[t.values() for t in tests])
    sweep=[]
    # At nominal open-circuit voltage, sweep actual requested currents on all
    # three converters together. Percent is interpolation, not PWM duty.
    for pct in range(0,101,2):
        u=pct/100
        t=dc(data,wires,7.4,.45+1.85*u,.40+2.60*u,.95+.55*u)
        sweep.append([pct,t['pack_A'],t['shunt_V'],t['drive_in'],t['servo_in'],t['screen'],t['pulse']])
    clearance,pair=distances(list(wires.values()))
    assert clearance>=.40,(clearance,pair)
    result=dict(sha256=hashlib.sha256(SOURCE.read_bytes()).hexdigest(),
                circuits=len(rows),pin_pairs=len(faults),opens_with_alternate_path=sum(f[-1] for f in faults),
                conductor_m=round(sum(row[6] for row in rows)/1000,3),switch_states=4,
                min_segment_gap_mm=clearance,nearest_pair=pair,
                pack_rating_A=10,peak_trip_A=5.65,continuous_trip_A=4.5,
                previous_pack=dc(data,wires,7.4,2.3,3.,1.5,legacy=True),
                revision_k=dc(data,wires,7.4,2.3,3.,1.5,revision="K"),
                revision="L",source_mOhm=50,switch_mOhm=4,servo_corners=len(stress),
                corner_count=len(corners),min_pack_margin_A=min(t['pack_margin'] for t in corners),
                pulse_passes=int(sum(t['pulse'] for t in tests)),
                load_cases=len(tests),inside_screen=int(sum(t['screen'] for t in tests)),sweep=sweep,working=tests[4],heavy=tests[5])
    (OUT/'harness-check.json').write_text(json.dumps(result,indent=2)+'\n')
    print({k:v for k,v in result.items() if k not in ('sweep','working','heavy')})
    return result


if __name__=='__main__': run()
