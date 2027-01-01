"""Nominal extraction corridors with the deck isolated, roof removed and cables parked."""
from service_cad import *
from compact_audit import installed

def verify():
    record,parts=installed()
    rows=[]
    # Replace superseded TT bodies, cradle feet and stock plate with the
    # same solids used by the station STEP and the deployed mesh.
    parts={k:v for k,v in parts.items() if not re.search('/TT_|^AH01-|^Bay/Y01_',k)}
    def current(name):
        return cq.importers.importStep(str(out/(name+".step"))).val()
    from compact4195 import battery_cad
    parts={k:v for k,v in parts.items() if not k.startswith(battery_cad.REPLACE)}
    parts.update({k:v for k,c,v in battery_cad.parts()})
    parts["Bay/Y01"]=current("Y01")
    housing=current("TT-gearbox")
    for key in corners:
        parts["AH01-"+key]=current(key+"-Cradle")
        parts[key+"/TT_housing"]=motor.gearbox(housing,key)
        parts[key+"/TT_tail"]=cq.Compound.makeCompound([p for _,_,p in motor.solids(key)])
    bounds={n:p.BoundingBox() for n,p in parts.items()}
    def examine(tag,tool,accept,shift=None):
        hits=[]
        gap=10
        count=0
        b=tool.BoundingBox()
        nearby=[]
        for n,p in parts.items():
            if not accept(n):continue
            if shift and shift(n):
                p=p.translate((0,0,25))
                c=p.BoundingBox()
            else:c=bounds[n]
            lower=max(0,b.xmin-c.xmax,c.xmin-b.xmax,b.ymin-c.ymax,c.ymin-b.ymax,b.zmin-c.zmax,c.zmin-b.zmax)
            nearby.append((lower,n,p))
        for lower,n,p in sorted(nearby):
            if count and lower>gap+1e-5:break
            count+=1
            d=p.distance(tool)
            gap=min(gap,d)
            if d<1e-5:
                v=tool.intersect(p).Volume()
                if v>1e-5:hits.append([n,round(v,4)])
        rows.append(dict(path=tag,compared=count,gap_mm=round(gap,4) if gap<10 else None,overlaps=hits))
        print(tag,count,rows[-1]['gap_mm'],hits[:3],flush=True)
    def fixed(n):
        return (n.startswith(('Base/Pillar40','Post_','PostBase','Bay/','AH01-','AH_','Base/Fork_support',
                       'Base/M3x8_','Base/Sonar_base')) or
                n[:3] in ('FL/','FR/','RL/','RR/') and not re.search('Encoder|TT_shaft|TT_terminal|Axle_long_drawbar',n))
    for name in corners:
        sx=1 if name[0]=="F" else -1
        sy=1 if name[1]=="L" else -1
        x,z=60.4*sx,(15.1 if HANDS[name]==-1 else 15.2)
        def moving(n):return n.startswith(name+"/") and not re.search("TT_|Encoder|Axle_long_drawbar",n)
        def swept(width,low,high,inner,outer):
            def tube(r):
                return cq.Solid.makeCylinder(r,outer-inner,(x,sy*inner,z),(0,sy,0))
            return tube(math.hypot(width/2,high)).cut(tube(low))
        # Axisymmetric swept volumes include every roller angle.
        examine(name+" pickup",swept(6,5.925,12.925,46.65,47.45),moving)
        examine(name+" pickup wing",swept(7.2,5.7,15.9,35.05,46.55),moving)
        # Grip the exposed flange across X. Keep the sleeve outside the
        # shroud. The internal contact stroke is tested in check_service.
        x,y,_=motor.terminal(name,0)
        pull=block(x,y+sy*(1-motor.PULL)/2,z,6.5,1+motor.PULL,15.8)
        other=lambda n:fixed(n) and n!=name+"/TT_tail"
        examine(name+" PH pull",pull,other)
        examine(name+" tail",parts[name+"/TT_tail"],other)
    for end,s in [('F',1),('R',-1)]:
        # Move vertically with plugs attached. Screws are out before lifting.
        examine(end+" axle board",block(s*43.9,0,36.8,1.6,27.8,66),fixed)
        for j,y in enumerate([-10.6,10.6]):
            examine(end+str(j)+" ZH",block(s*48.7,y,43.5,8,4.6,52.6),fixed)
    # The underside connectors rise with the freed deck. At +25 mm the
    # pull tool enters from below the raised connector and withdraws 9 mm.
    for k in ('FL','FR','RL','RR','ENCF','ENCR','PING'):
        b=bounds["Plug_"+k]
        x,y=(b.xmin+b.xmax)/2,(b.ymin+b.ymax)/2
        examine(k+" XH tool",block(x,y,59,b.xlen+2,b.ylen+2,17.6),lambda key:
                fixed(key) or (key.startswith("Plug_") and key!="Plug_"+k),lambda key:key.startswith("Plug_"))
    # Socket modules are removed sequentially after upper service assemblies.
    for k,y in [('L',14),('R',-14)]:
        examine(k+" bridge lift",block(65,y,62,20.9,13.2,18),lambda key:
                key.startswith(('Base/ESP32','Base/DevKit','Header_','Plug_','Base/Permit_pillar','Base/22_way','Base/MG90D_','Base/Local_')))
    for n,x,y,w,d in [('AGL',-98,-22.5,20.32,17.78),('VM',-98,0,17.78,17.78),('AGS',-98,22.5,20.32,17.78),('N01',-65,22,20,20)]:
        # Straight lift with its local probe plug after lifting the cooler.
        examine(n+" lift",block(x,y,63.5,w+.5,d+.5,21),lambda key:
                (key in ('AG_L_Board','AG_S_Board','Base/R2850_PCB_1','Base/Monitor_PCB_1') and key!={'AGL':'AG_L_Board','VM':'Base/R2850_PCB_1','AGS':'AG_S_Board','N01':'Base/Monitor_PCB_1'}[n]) or key.startswith(('AF01','Base/ESP32','Base/DevKit','Header_','Plug_','Base/Permit_pillar','Base/22_way','Base/MG90D_')))
    # Take off D034 as a unit with pan servo 3 and camera after releasing
    # the loom, horns and four top screws. Leave both jaw servos in situ.
    def fixed_jaws(key):
        return key.startswith(("Base/MG90D_shell_1","Base/MG90D_shell_2",
                               "Base/MG90D_boss_1","Base/MG90D_boss_2"))
    examine("Pan lift",block(100.85,0,102,32,13,52),fixed_jaws)
    for label,x,y,w,d in [("Q01",99.25,.5,33.5,17),("Z02",84.75,0,19.5,58),("IMU",-35.75,20.6,12.7,20.4)]:
        # Q01 comes out after Z02. The camera assembly is above both.
        examine(label+" lift",block(x,y,72,w+.4,d+.4,50),lambda key:
                fixed_jaws(key) or key.startswith(('Base/ESP32','Base/DevKit','Header_','Plug_','Base/22_way','Base/Tool_column_')))
    put(HERE/'checks/access.json',json.dumps(dict(source_step=record["step"],trials=rows),indent=2)+"\n")
    assert not any(r["overlaps"] for r in rows)
if __name__=="__main__":verify()
