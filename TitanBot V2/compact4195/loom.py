"""Installed 4195 board joints, connectors and formed local probe conductors."""
import numpy as np
from .local_ports import probe

DARK="#252d37"
GOLD="#cc9b4e"
TIN="#b4c4cd"
WHITE="#e7e6dc"
RED="#aa473d"
OUTLETS=(-14,14,-21,23,0)
GROUPS=("MON","SENSE","TEMP","ADC0","ADC1")

def padmap(pads):
    for i in range(10):
        x,y=probe(i)
        dx,dy={4:(1.4,0),7:(-.86,1.27)}.get(i,(.86,1.27))
        pads[f"QT{i}.1"][1:5]=[x,round(y,3),1.58,1.05]
        pads[f"QT{i}.2"][1:5]=[round(x+dx,3),round(y-dy,3),.65,.3]
        for pin in (1,2):pads[f"NT{i}.{pin}"][3:5]=[1.17,.7]

def hardware(pads,cube,socket,add):
    import cadquery as cq
    cube("AF09","power","#c8bca9",(-59,19,46.1),(5.8,12.2,.2),0)
    # SLW-01, TSW-05. Two keyed rows on the ADC card plus the 4-way I2C row.
    for port,ways in zip(GROUPS,[2,4,4,5,5]):
        for i in range(ways):
            key=f"QT{5*int(port[-1])+i}.1" if port.startswith("ADC") else f"{port}.{i+1}"
            _,x,y,*_=pads[key]
            root=f"Post/{port}/{i+1}/"
            socket(root+"socket","service",DARK,(x,y,48.285),(2.53,2.53,4.57),
                   [((1.04,1.04,3.6),(0,0,.6))])
            cube(root+"tail","service",GOLD,(x,y,45.345),(.635,.635,5.19),.03)
            cube(root+"pin","service",GOLD,(x,y,52.285),(.635,.635,8.51),.042)
            socket(root+"shoulder","service",DARK,(x,y,52.60),(2.53,2.53,2.54),
                   [((.64,.64,3),(0,0,0))])
            for side in (-1,1):
                cube(root+"spring"+str(side),"service",GOLD,(x+side*.388,y,48.91),(.141,.6,2.16),.025)
    for i,y in enumerate(OUTLETS):
        x=52 if i<2 else -81.5
        key=f"Dock/NT{i}/"
        # Top entry ZH. The fixed shell has a cavity for the removable plug.
        socket(key+"header","service",WHITE,(x,y,48.25),(3.50,7.50,4.5),
               [((2.88,6.73,4.15),(0,0,.48))])
        holes=[]
        for j in range(4):
            dy=2.25-1.5*j
            holes.append(((1.04,1.04,5.7),(0,dy,0)))
            cube(key+"pin"+str(j),"service",TIN,(x,y+dy,46.78),(.42,.42,6.58),.08)
            socket(key+"crimp"+str(j),"service",TIN,(x,y+dy,49.57),(.86,.86,4.5),
                   [((.55,.55,3.25),(0,0,-.73)),((.65,.65,1.31),(0,0,1.66))])
        socket(key+"plug","service","#f3f1df",(x,y,49.85),(2.76,6.59,4.10),holes)
        cube(key+"rib","service","#b9c9cb",(x+1.55,y,51.32),(.30,3.45,.8))
    # Keep the supply continuous. Form the two radial capacitor leads down to
    # the two insulated in-line joints, with flexible encapsulation over both.
    for site,x,y,z in (("PAN",117.7,1,77.1),("JAW_L",127.7,23,47.1),("JAW_R",127.7,-21,47.1)):
        key="AK_"+site+"_"
        x+=1.25
        cube(key+"C1","electronics","#9c5937",(x,y,z+5.8),(4,5.5,5.4),.65)
        for sign,label in ((-1,"VS"),(1,"GND")):
            a=(x,y+sign,z)
            b=(x,y+2.5*sign,z+2.5)
            d=cq.Vector(*np.subtract(b,a))
            rod=cq.Solid.makeCylinder(.25,d.Length,a,d.normalized())
            rod=rod.fuse(cq.Solid.makeCylinder(.25,1.5,b))
            add(key+"lead_"+label,"electronics",TIN,rod)
            add(key+"joint_"+label,"electronics",TIN,cq.Solid.makeCylinder(.47,2.6,(x-1.3,a[1],z),(1,0,0)))
            col=RED if sign<0 else DARK
            for side,xx,ln in (("tail",x-4.95,3.65),("exit",x+1.30,.65)):
                add(key+side+"_"+label,"electronics",col,cq.Solid.makeCylinder(.55,ln,(xx,a[1],z),(1,0,0)))
        cube(key+"seal","electronics","#384351",(x,y,z+1.28),(3.96,5.86,4.0),.68)

def route(k,source,tip,cube,add):
    """Four wires in a fixed order, with a short sleeved fanout at each bead."""
    import cadquery as cq
    from scipy.interpolate import CubicSpline
    i=int(k[1])
    j=2*(k[0]=="Q")+(k[2]=="B")
    d=1.5-j
    front=i<2
    x,y,z=source
    x+=-2.30 if front else 0
    z+=6.11 if front else .11
    if i in (0,2):y+=(1 if k[0]=="P" else -1)*(1.35 if front else 1.55)
    if front:
        path=[(x,y,z),(x-2,y,z+.50),(58.4,OUTLETS[i]+d*.92,56.6),
              (54.5,OUTLETS[i]+d*1.36,56.42),(52,tip[1],54.4),tip]
    else:
        lane=(-26.65,18.45,-4.1)[i-2]
        path=[(x,y,z),(x+1.6,y,z-1.45),(-95.8+d*.80,y-.6,50.2),
              (-94+d*.88,lane+d*.9,50.55),(-88.6,lane+d*.9,50.8),
              (-85.7,lane+d*.9,53.3),(-83.95,tip[1]-1.6,54.5),(-81.9,tip[1]-.1,54),tip]
    p=np.asarray(path)
    s=np.r_[0.,np.cumsum(np.linalg.norm(np.diff(p,axis=0),axis=1))]
    curve=CubicSpline(s,p,bc_type=((1,[-1 if front else 1,0,0]),(1,[0,0,-1])))
    # The fine portion is bonded to the replaceable module. The 30 AWG
    # jacket begins at its transition to the formed crimp lead.
    root="Probe/"+k+"/"
    cut=4.7 if front else 3.95
    v=curve(np.linspace(0,cut,15))
    trace=cq.Edge.makeSpline([cq.Vector(*a) for a in v])
    solid=cq.Workplane("YZ",origin=tuple(v[0])).circle(.093).sweep(cq.Wire.assembleEdges([trace]),isFrenet=True).val()
    add(root+"fine","service","#8f8372" if j%2 else "#869ca7",solid)
    vec=curve(cut,1)
    add(root+"boot","service","#3f4753",cq.Solid.makeCylinder(.31,1.3,tuple(curve(cut-.64)),cq.Vector(*vec).normalized()))
    return curve(np.linspace(cut,s[-1],int((s[-1]-cut)*3)+1)).round(5).tolist()
