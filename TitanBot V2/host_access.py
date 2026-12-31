"""BD insertion sweep. Use the fitted STEP and the bent, unsoldered cores."""
import cadquery as cq
import numpy as np
import json
from deck import OUT,table,save
from compact_audit import installed,route_hash
from compact_ends import spans,swept
from host_leads import spec,TAGS

LIFT=12.


def limits(s):
    b=s.BoundingBox()
    return np.array([[b.xmin,b.ymin,b.zmin],[b.xmax,b.ymax,b.zmax]])


def verify_joints(shapes):
    """Measure the contact faces on the reimported STEP, independently of routing."""
    deck=shapes["AF01"]
    pads={k:shapes["Servo/AA01_land_J1."+k[-1]+"_1"] for k in TAGS}
    laps={k:shapes["AZ_"+k+"_B"] for k in TAGS}
    for k in TAGS:
        a=shapes["AZ_"+k+"_A"]
        wire=shapes["Leads/"+k]
        b,j=laps[k],pads[k]
        bounds=j.BoundingBox()
        np.testing.assert_allclose([bounds.xlen,bounds.ylen,bounds.zmax],
                                   [1.70,2.20,59.57],rtol=0,atol=1.e-5)
        gaps=[a.distance(deck),a.distance(wire),wire.distance(b),b.distance(j)]
        if max(gaps)>1.e-5:raise ValueError((k,"disconnected",gaps))
        gap=min(b.distance(part[t]) for part in (pads,laps) for t in TAGS if t!=k)
        if gap<1.:raise ValueError((k,"adjacent land or fillet",gap))
        top=max(j.Faces(),key=lambda face:face.Center().z)
        sole=min(b.Faces(),key=lambda face:face.Center().z)
        area=top.intersect(sole).Area()
        target=(1.24 if k=="AA1.1" else .94)*1.81
        if abs(area-target)>1.e-5:raise ValueError((k,"lap area",area,target))
        print(k,"J1 footprint mm2",round(area,5),"adjacent J1 gap mm",round(gap,5))


def access(fitted):
    record,shapes=fitted
    verify_joints(shapes)
    wires={w["name"]:w for w in json.loads((OUT/"af-wires.json").read_bytes())}
    static={n:limits(s) for n,s in shapes.items()}
    channels=tuple(prefix+w['name'] for w in wires.values() if w['start'].startswith('CH')
                   for prefix in ('Leads/','AZ_'))
    rows=[]
    cones=[]
    for name in TAGS:
        w=wires[name]
        x,y,z=w["control"][0]
        tx,ty,tz=w["control"][-1]
        r=spec(name)[2]
        # The preform drops onto the fixed servo board before adjacent
        # harnesses. Include the other four completed wires as obstacles.
        copper=spans(w)
        tail=cq.Solid.makeCylinder(r,2.72+LIFT,(x,y,z-2.02))
        installed_parts={k:v for k,v in static.items() if k not in (
             "Leads/"+name,"AZ_"+name+"_A","AZ_"+name+"_B")}
        open_top={k:v for k,v in installed_parts.items() if not k.startswith("Base/Tool_bridge")}
        obstacles={k:v for k,v in open_top.items() if not k.startswith(("AK_","ServoPlug_",*channels))}
        for kind,shape in [("through",tail),("jacket",shapes["Leads/"+name]),
                           ("lap",swept(copper[2],r))]:
            low,high=limits(shape)
            if kind!="through":high[2]+=LIFT
            nearest=[]
            for k,(lo,hi) in obstacles.items():
                # Box separation is a conservative lower bound for this
                # entire translation. Check overlapping boxes on the STEP.
                d=float(np.linalg.norm(np.maximum(np.maximum(lo-high,low-hi),0.)))
                if d<1.e-5:
                    sweep=tail if kind=="through" else cq.Solid.makeBox(*map(float,high-low),tuple(low))
                    d=sweep.distance(shapes[k])
                    if d<1.e-5:raise ValueError((name,k,kind,d))
                nearest.append((d,k))
            distance,closest=min(nearest)
            rows.append([name,kind,closest,round(distance,6),len(nearest)])
        # Vertical tool envelope touching the top of the tinned end.
        # A deliberately wide gauge is a negative control. The selected
        # wire itself is excluded because the tip must contact it.
        # Conservative loose-deck check. Retain even the neighbouring
        # installed cables. Only remove the FR drive and its cradle below.
        loose={k:v for k,v in obstacles.items() if not k.startswith(("FR/","AH01-FR-"))}
        for step,parts,tip,axis in (
                ("loose deck",loose,(x,y,z-2.02),(0,0,-1)),
                ("on chassis",installed_parts,(x,y,z-2.02),(0,0,-1)),
                ("before plugs",obstacles,(tx,-29.21,tz+r),(0,0,1)),
                ("after plugs",open_top,(tx,-29.21,tz+r),(0,0,1)),
                ("built",installed_parts,(tx,-29.21,tz+r),(0,0,1))):
            for diameter in (2.,3.,5.5):
                g=cq.Solid.makeCylinder(diameter/2,24.,tip,axis)
                low,high=limits(g)
                hits=[]
                for k,(lo,hi) in parts.items():
                    if np.all(lo<=high) and np.all(hi>=low) and g.distance(shapes[k])<1.e-5:
                        hits.append(k)
                cones.append([name,step,diameter,int(not hits),"|".join(sorted(hits)),*tip,axis[2]])
    return dict(source=route_hash(),step=record["step"],lift_mm=LIFT,travel=rows,tools=cones)


def run(fitted=None):
    data=access(fitted or installed())
    table(OUT/"bd-seat.csv","lead segment nearest lower_bound_mm obstacles".split(),data["travel"])
    table(OUT/"bd-tool.csv","lead phase diameter_mm clear blocked_by x_mm y_mm z_mm direction_z".split(),data["tools"])
    save("bd-access.json",data)
    print("Host seats",min(x[3] for x in data["travel"]),[v[3] for v in data["tools"]])


if __name__=="__main__":run()
