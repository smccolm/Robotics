"""Check the exact reversible slider motion against the Compact nominal geometry."""
import json
import math
import subprocess
from hashlib import sha256

from compact_wheel import parts, HANDS
from deck import ROOT, OUT, FAB, save
from mecanum_cad import tube,O,Y,Z


def positions():
    # Sample the actual JS expressions, including the two slider endpoints.
    js = """
        import fs from 'node:fs';
        const code=fs.readFileSync('web/wheel_sequence.js').toString('base64');
        const {explodedPose}=await import('data:text/javascript;base64,'+code);
        process.stdout.write(JSON.stringify(Array.from({length:1001},(_,i)=>explodedPose(i/1000))));
    """
    return json.loads(subprocess.check_output(["node","--input-type=module","-e",js],cwd=ROOT))


def check(m):
    """Offsets in local Z except the bearing and pin along their own axis."""
    epsilon=1.e-7
    pin, lift, bearing = m['pin'],m['lift'],m['bearing']
    rim, hub, face = (m['body'][k] for k in ('Rim','Hub','Spider'))
    assert lift>=0 and bearing>=0 and rim>=0 and hub<=0 and face>=rim
    # Screw phases continue from the engaged thread datum until the last turn.
    assert abs(m['pinAngle']/math.tau-min(5,pin/.45))<epsilon, "pin pitch"
    assert abs(m['boltAngle']/math.tau-max(-13,m['bolt']/.40))<epsilon, "rim pitch"
    if lift>0:
        assert pin-16.55>18.10, "journal still in post"
    if bearing>0:
        assert 24.8+lift-2.50>30, "bearing through post"
        assert pin-16.55>13.90+bearing, "bearing through pin"
    if rim>0 or hub<0:
        assert 24.8+lift-5.21>30, "roller through separating rim"
        assert m['bolt']+5.2<hub-15.31, "screw through split"
    # A cylinder about each 45 degree roller axis also encloses both bearings
    # and the moving pin. Infinite-line spacing is smallest for adjacent axes.
    half=math.pi/9
    gap=2*(24.8+lift)*math.sin(half)/math.sqrt(1+math.cos(half)**2)-2*5.21
    assert gap>0
    # Central stack: maintain contact while decompressing and preserve order
    # as the spring exits the guide cup and the threaded drawbar withdraws.
    a=m['axle']
    def z(key):return a['Axle_'+key][0]
    assert a['Axle_lock_ring']==a['Axle_locknut']
    turns=a['Axle_locknut'][1]/math.tau
    assert abs(turns-min(8,(z('locknut')-z('long_drawbar'))/.35))<epsilon, "nut pitch"
    assert z('locknut')+epsilon>=z('cup')
    assert z('cap')>=face
    assert z('long_drawbar')<=a['encoder'][0]+epsilon
    assert a['encoder'][0]<=a['shaft'][0]+epsilon
    assert a['shaft'][0]<=z('sleeve')+epsilon
    def shift(key,at):return z(key)+at*(a['Axle_'+key][2]-1)
    assert z('cup')+epsilon>=shift('spring',19.4)
    assert shift('spring',14.6)+epsilon>=z('cap')
    assert hub+epsilon>=shift('cushion',-10.8)
    assert shift('cushion',-12.6)+epsilon>=z('sleeve')
    return gap


def audit():
    data=parts()
    # The full annulus must contain rim material and clear the cap pilot.
    witness=tube(4.,7.8,9.6,1.72).val()
    web={}
    for w in HANDS:
        d=data[w]
        insert=d['Spider_1']
        rim=d['Rim_1']
        missing=abs(witness.cut(rim).Volume())
        assert missing<1e-6 and insert.isValid() and len(insert.Solids())==1
        assert abs(insert.Volume()-1631.70)<.04
        assert abs(rim.intersect(d['Axle_cap']).Volume())<1e-6
        assert abs(insert.intersect(rim).Volume())<1e-6
        assert abs(insert.intersect(d['Axle_cap']).Volume())<1e-6
        # The insert clears the rolled lip throughout its straight withdrawal.
        assert abs(rim.intersect(tube(14.81,9.6001,15.32).val()).Volume())<1e-6
        web[w]=dict(filled_mm3=witness.Volume(),missing_mm3=missing)
    path=positions()
    gaps=[check(m) for m in path]
    # Check the envelope assumptions against the exported solids, including
    # the round tread bonded to its core. Both hands retain right-hand threads.
    for station in ("FL","FR"):
        d=data[station]
        sleeve=tube(5.21,-17,18).val().rotate(O,Y,HANDS[station]*45).translate((0,24.8,0))
        for item in ("Roller_1","Core_1","Outer_bearing_1","Blind_bearing_1","Wheel_pin_1"):
            assert abs(d[item].cut(sleeve).Volume())<1.e-6,item
        for item in ("Hub_1","Rim_1"):
            assert abs(d[item].cut(tube(30,-16,16).val()).Volume())<1.e-6,item
        for tick in (0,19,45,91,130):
            axle=path[tick]["axle"]
            offset,angle=axle["Axle_locknut"]
            relative=offset-axle["Axle_long_drawbar"][0]
            for item in ("Axle_locknut","Axle_lock_ring"):
                nut=d[item].rotate(O,Z,math.degrees(angle)).translate((0,0,relative))
                assert abs(nut.intersect(d["Axle_long_drawbar"]).Volume())<1.e-6,(station,item,tick)
    assert path[0]['pin']==path[0]['lift']==0
    assert path[-1]['pin']==46 and path[-1]['lift']==34 and path[-1]['body']['Rim']==16
    def digest(file):return sha256(file.read_bytes()).hexdigest()
    result=dict(web=web,steps=len(path),nut_samples=[0,19,45,91,130],axis_envelope_gap_mm=min(gaps),
         step=json.loads((OUT/'af-installed.json').read_bytes())['step'],
         sequence=digest(ROOT/'web/wheel_sequence.js'),
         cap={p.name:digest(p) for p in (FAB/'Compact-cap.step',FAB/'Compact-cap.stl')})
    save('compact-explosion.json',result)
    print(result)


if __name__=='__main__':audit()
