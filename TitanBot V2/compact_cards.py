"""Compact V2 daughterboards. Export inspection meshes, never edit CAM or STEP."""
from collections import Counter, defaultdict
from hashlib import sha256
from math import atan2, ceil, cos, hypot, pi, sin
import csv
import json
import re

import numpy as np
import shapely as sh
from shapely.affinity import translate

from compact_display import FAB, OUT, ROOT, read, stamp
from compact_pcb import TOL, disk, mesh_writer

BINARY = FAB/"cards.bin"
MANIFEST = OUT/"compact-cards.json"
CAM = ROOT/"exports/cam"
PLOTS = {"F.Cu":"gtl", "In1.Cu":"g1", "In2.Cu":"g2", "B.Cu":"gbl",
         "F.Mask":"gts", "B.Mask":"gbs", "F.SilkS":"gto", "B.SilkS":"gbo"}
POINT = re.compile(r"X(-?\d+)Y(-?\d+)(?:I(-?\d+)J(-?\d+))?D0([123])\*")


def union(pieces):
    return sh.union_all(list(pieces), grid_size=TOL)


def rect(x,y,w,h):
    return sh.box(x-w/2,y-h/2,x+w/2,y+h/2)


def outline(path):
    points = [(int(m[1])/1e6,int(m[2])/1e6) for line in path.read_text().splitlines()
              if (m:=POINT.fullmatch(line))]
    shape = sh.Polygon(points)
    assert len(points)==5 and points[0]==points[-1] and shape.equals(shape.envelope)
    x,y = shape.centroid.coords[0]
    return (round(x,6),round(y,6)), translate(shape,-x,-y)


def drill_file(path,origin):
    tools,holes = {},{}
    for line in path.read_text().splitlines():
        if line.startswith("; #@! TA.AperFunction,"):
            kind = "via" if "ViaDrill" in line else "mount" if "NonPlated" in line else "pad"
        elif line.startswith("T") and "C" in line:
            number,d = line.split("C")
            tools[number] = float(d),kind
        elif line.startswith("T"):
            tool = tools[line]
        elif line.startswith("X"):
            x,y = map(float,line[1:].split("Y"))
            center = round(x-origin[0],6),round(y-origin[1],6)
            assert center not in holes
            holes[center] = tool
        elif not line.startswith((";", "M48", "FMAT,2", "METRIC", "%", "G90", "G05", "M30")):
            raise ValueError(line)
    return holes


def plot(path,origin):
    """Decode the metric KiCad plots in this build, including X2 net tags.
    Fail closed on new aperture macros, polarity or interpolation commands.
    """
    text = path.read_text()
    assert "%FSLAX46Y46*%" in text and "%MOMM*%" in text
    text = re.sub(r"%AMRoundRect\*[^%]*%", "", text)
    apertures,pieces = {},defaultdict(list)
    net,region,arc = "",None,False
    for line in text.splitlines():
        if line.startswith("G04 #@! TO.N,"):
            net = line.split(',',1)[1][:-1].lstrip("/")
        elif line=="G04 #@! TD*":
            net = ""
        elif line.startswith(("G04", "%FS", "%MO")) or line in ("","%LPD*%", "M02*", "G75*"):
            continue
        elif line.startswith("%ADD"):
            code,kind,params = re.fullmatch(r"%ADD(\d+)(C|R|RoundRect),([^*]+)\*%",line).groups()
            values = list(map(float,params.split("X")))
            if kind=="C":
                aperture = disk((0,0),*values)
            elif kind=="R":
                aperture = rect(0,0,*values)
            else:
                radius,*coords = values
                if len(coords)==9:
                    assert coords.pop()==0
                aperture = sh.Polygon(np.array(coords).reshape(4,2)).buffer(radius,quad_segs=16)
            apertures[int(code)] = aperture,values[0] if kind=="C" else None
        elif line.startswith("D"):
            aperture,width = apertures[int(line[1:-1])]
        elif line in ("G01*","G02*"):
            arc = line=="G02*"
        elif line=="G36*":
            region = []
        elif line=="G37*":
            # Doubled zero-width links in a poured zone delimit its voids.
            pieces[net].append(sh.Polygon(region).buffer(0))
            region = None
        else:
            m = POINT.fullmatch(line)
            if not m:
                raise ValueError((path,line))
            p = int(m[1])/1e6-origin[0],int(m[2])/1e6-origin[1]
            if region is not None:
                assert not arc and m[5] in "12"
                region.append(p)
            elif m[5]=="3":
                pieces[net].append(translate(aperture,*p))
            elif m[5]=="1":
                assert width is not None
                pts = [prev,p]
                if arc:
                    cx,cy = prev[0]+int(m[3])/1e6,prev[1]+int(m[4])/1e6
                    r = hypot(prev[0]-cx,prev[1]-cy)
                    a,b = [atan2(y-cy,x-cx) for x,y in pts]
                    sweep = (a-b)%(2*pi) or 2*pi
                    pts = [(cx+r*cos(t),cy+r*sin(t)) for t in np.linspace(a,a-sweep,1+ceil(48*sweep))]
                pieces[net].append(sh.LineString(pts).buffer(width/2,quad_segs=24))
            prev = p
    assert region is None
    return {net:union(shapes) for net,shapes in pieces.items()}


class Library:
    def __init__(self):
        self.payload,self.meshes = bytearray(),[]
        self.boards,self.mounts,self.sources,self.replaced = {},{},{},{}
        self.model = read("af-model")
        self.parts = {p[0]:p for p in self.model["parts"]}
        self.buf = (FAB/"compact.bin").read_bytes()
        assert sha256(self.buf).hexdigest()==self.model["sha256"]

    def source(self,path):
        self.sources[path.relative_to(ROOT).as_posix()] = stamp(path)
        return path

    def mount(self,key,name,center,axes=np.eye(3),replace=()):
        assert key in self.boards and name in self.parts and name not in self.mounts
        matrix = np.column_stack((np.array(axes).T,center))
        self.mounts[name] = [key,matrix.round(10).flatten().tolist()]
        for pattern in replace:
            matches = [n for n in self.parts if re.fullmatch(pattern,n)]
            assert matches,pattern
            for n in matches:
                assert n not in self.replaced,n
                self.replaced[n] = name

    def stack(self,key,label,shape,holes,layers,source,notes,color="#005560",custom=True):
        """Layers are ordered from the component face downwards in board space."""
        mesh = mesh_writer(self.payload,self.meshes,holes)
        thickness = round(sum(row[2] for row in layers),7)
        profile = mesh(shape,True)
        z = thickness/2
        result = []
        for name,kind,d,geometry in layers:
            parts = [[profile,""]] if kind=="Dielectric" else [
                [mesh(g),net] for net,g in sorted(geometry.items()) if not g.is_empty]
            # An untracked copper face can be entirely etched away (Hub).
            if parts or (kind=="Copper" and d>0):
                result.append(dict(name=name,type=kind,thickness=d,z=round(z-d/2,7),parts=parts))
            else:
                assert d==0,(name,key)
            z -= d
        self.boards[key] = dict(label=label,outline=shape.bounds,thickness=thickness,layers=result,
            holes=[[x,y,d,k] for (x,y),(d,k) in holes.items()],source=source,notes=notes,
            counts=Counter(k for d,k in holes.values()),color=color,custom=custom)

    def cam(self,key,label,folder,notes,finish=0,*,pcb=None):
        root = CAM/folder
        jobpath = self.source(next(root.glob("*-job.gbrjob")))
        job = json.loads(jobpath.read_bytes())
        name = jobpath.stem.split("-")[0]
        self.source(pcb or next((ROOT/"electronics").rglob(name+".kicad_pcb")))
        origin,shape = outline(self.source(next(root.glob("*.gm1"))))
        holes = drill_file(self.source(root/(name+".drl")),origin)
        layers,coats,openings = [],{},{}
        depth = 0
        for entry in job["MaterialStackup"]:
            typ = entry["Type"]
            if typ=="SolderPaste":
                continue  # stencil is process tooling, not a laminate
            d = entry.get("Thickness",0)
            if typ=="Dielectric":
                depth += 1
                layer,art = "FR4."+str(depth),{}
            else:
                side = "F" if entry["Name"].startswith("Top") else "B"
                layer = entry["Name"] if typ=="Copper" else side+(".Mask" if typ=="SolderMask" else ".SilkS")
                files = list(root.glob("*."+PLOTS[layer]))
                if not files:
                    assert typ=="Legend"
                    continue
                art = plot(self.source(files[0]),origin)
                if typ=="SolderMask":
                    openings[side] = union(art.values())
                    art = {"":shape.difference(openings[side])}
                elif typ=="Copper":
                    coats[layer] = art
            layers.append((layer,typ,d,art))
        spec = job["GeneralSpecs"]
        assert len(coats)==spec["LayerNumber"] and abs(sum(t[2] for t in layers)-spec["BoardThickness"])<1e-6
        self.stack(key,label,shape,holes,layers,name+" · KiCad / Gerber / Excellon",notes)
        board = self.boards[key]
        # Exposed finishes bridge the installed package datum. Do not
        # turn solder paste into an imaginary continuous copper plane.
        if finish:
            mask = next(row[2] for row in layers if row[0]=="F.Mask")
            exposed = union(coats["F.Cu"].values()).intersection(openings["F"])
            surface = mesh_writer(self.payload,self.meshes,holes)
            board["finish"] = [surface(exposed),round(finish+mask,6),spec["BoardThickness"]/2-mask]
        if key in ("AGL","AGS"):
            # Filled/capped microvias under the module. Keep the bore cut
            # in the inspection stack so all drill positions can be seen.
            capped = [disk(p,d) for p,(d,k) in holes.items()
                      if k=="via" and openings["F"].covers(sh.Point(p))]
            assert len(capped)>=8
            board["caps"] = [mesh_writer(self.payload,self.meshes,{})(union(capped)),len(capped)]

    def save(self):
        result = dict(boards=self.boards,mounts=self.mounts,replaced=self.replaced,meshes=self.meshes,
                      model=self.model["sha256"],sources=self.sources,sha256=sha256(self.payload).hexdigest())
        BINARY.write_bytes(self.payload)
        MANIFEST.write_text(json.dumps(result,separators=(",",":"))+"\n",encoding="utf-8",newline="\n")
        print(len(self.boards),"designs,",len(self.mounts),"instances,",len(self.meshes),"meshes,",len(self.payload),"bytes")

def lettering(text,x,y,h,angle=0):
    """Inspection legends on supplier models are illustrative."""
    from matplotlib.textpath import TextPath
    from shapely.affinity import rotate,scale
    glyphs = sh.Polygon()
    for pts in TextPath((0,0),text,size=1).to_polygons():
        glyphs = glyphs.symmetric_difference(sh.Polygon(pts).buffer(0))
    a,b,c,d = glyphs.bounds
    glyphs = translate(glyphs,-(a+c)/2,-(b+d)/2)
    return translate(rotate(scale(glyphs,h,h,origin=(0,0)),angle,origin=(0,0)),x,y)


class Surface:
    """A measured envelope and external features, no invented internal routing."""
    def __init__(self,w,h,t,r=.16):
        self.shape = rect(0,0,w-2*r,h-2*r).buffer(r,quad_segs=24)
        self.holes,self.t = {},t
        self.pads,self.ink,self.guides = {"F":[],"B":[]},[],[]
        self.rings = []

    def hole(self,x,y,d,kind="pad",land=1.72):
        pt = (round(x,5),round(y,5))
        self.holes[pt] = d,kind
        if kind!="mount":
            self.rings.append(disk(pt,land))
            for face in self.pads:
                self.pads[face].append(self.rings[-1])

    def placement_marks(self,lib,pattern,center,axes=np.eye(3),metals=False,face="F"):
        """Use installed package faces for guide ink or exposed metal.
        Never convert a whole IC body into an electrical pad.
        """
        for name,part in lib.parts.items():
            if not re.fullmatch(pattern,name):
                continue
            _,_,_,n,size,lo,step,off,idx = part
            v = np.frombuffer(lib.buf,"<u2",3*n,off).reshape(-1,3)*step+lo
            v = (v-center) @ np.asarray(axes).T
            tri = np.frombuffer(lib.buf,"<u2" if n<65536 else "<u4",size,idx).reshape(-1,3)
            height = self.t/2*(1 if face=="F" else -1)
            contact = tri[(abs(v[tri,2]-height)<.0008).all(axis=1)]
            if not len(contact):
                continue
            surface = union(sh.polygons(v[contact,:2])).buffer(0)
            if metals:
                self.pads[face].append(surface)
                continue
            feet = list(sh.get_parts(surface))
            # Separate pin faces exist on the QFN and leaded packages in
            # the Pololu STEP files. Project only those feet onto the mask.
            if name.startswith(("AWL_","AV_")) and len(feet)>1:
                for foot in feet:
                    x0,y0,x1,y1 = foot.bounds
                    self.pads[face].append(rect((x0+x1)/2,(y0+y1)/2,
                        max(.22,x1-x0),max(.22,y1-y0)).buffer(.035))
                continue
            for area in feet:
                if area.area<=.07:
                    continue
                self.guides.append(area.buffer(.105).difference(area.buffer(.04)))
                # Two-terminal STEP packages are one envelope. Reconstruct
                # the end metallization, leaving a dielectric gap between ends.
                if name.startswith(("AWL_component","AV_package")) and n in (48,52):
                    x0,y0,x1,y1 = area.bounds
                    w,h = x1-x0,y1-y0
                    for side in (-1,1):
                        x = (x0+x1)/2+(side*w*.38 if w>h else 0)
                        y = (y0+y1)/2+(side*h*.38 if h>w else 0)
                        self.pads[face].append(rect(x,y,w*.24 if w>h else w,h*.24 if h>w else h).buffer(.043))

    def label(self,*args):
        self.ink.append(lettering(*args))

    def export(self,lib,key,label,source,color,notes,finish=0):
        layers = []
        # Use thin illustrative surface films, preserving the total installed
        # thickness. A blank side means that no contacts are documented.
        foils = {side:union(pads).intersection(self.shape) for side,pads in self.pads.items() if pads}
        for side in ("F","B"):
            if side=="B":
                layers.append(("Body","Dielectric",self.t-.012*2-.025*len(foils),{}))
            artwork = foils.get(side,sh.Polygon())
            mask = self.shape.difference(artwork.buffer(.035))
            if side=="F" and self.ink:
                ink = union(self.ink)
                if self.guides:
                    ink = ink.union(union(self.guides).difference(ink.buffer(.14)))
                layers.append(("F.SilkS","Legend",0,{"":ink.intersection(mask)}))
            if side=="F":
                layers.append(("F.Mask","SolderMask",.012,{"":mask}))
            if side in foils:
                layers.append((side+".Cu","Copper",.025,{"":artwork}))
            if side=="B":
                layers.append(("B.Mask","SolderMask",.012,{"":mask}))
        lib.stack(key,label,self.shape,self.holes,layers,source,notes,color,False)
        if finish:
            face = union(self.rings)  # raised solder at the headers only
            lib.boards[key]["finish"] = [mesh_writer(lib.payload,lib.meshes,self.holes)(face),
                                         finish+.012,self.t/2-.012]


def purchased(lib, *, motor5=False):
    lib.source(ROOT/"vendor/pololu/2130.step")
    lib.source(ROOT/"vendor/pololu/2862.step")
    b = Surface(20.32,12.7,1.5748,.38)
    for side,row in ((1,"FLT SLP AIN1 AIN2 BIN2 BIN1 VMM SG"),(-1,"BIS AIS AO1 AO2 BO2 BO1 VIN PG")):
        for j,pin in enumerate(row.split()):
            x = -8.89+j*2.54
            b.hole(x,side*5.08,1.016)
            b.label(pin,x,side*3.78,.67)
    b.placement_marks(lib,r"AWL_(component\d+|DRV8833)",(65,14,47.7874))
    b.export(lib,"B09","Dual H-bridges","Pololu 2130 · DRV8833","#145330",
             "Sixteen header holes per carrier. Contact shapes follow component feet and estimated passive end bands.",.025)
    for side,sign in (("L",1),("R",-1)):
        lib.mount("B09","AW"+side+"_card",(65,14*sign,47.7874),replace=["AW"+side+"_pad_.*"])

    b = Surface(12.7,20.32,1.016,.34)
    b.hole(3.81,-7.62,2.1844,"mount")
    for i,pin in enumerate(("VDD","VIN","GND","SDA","SCL")):
        x = -5.08+i*2.54
        b.hole(x,8.89,1.016)
        b.label(pin,x,7.4 if i!=2 else 5.03,.64)
    b.hole(0,6.35,1.016)
    b.label("SA0",-2.3,6.22,.61)
    b.label("MinIMU-9  v6",-2.01,-9.82,.55)
    b.placement_marks(lib,r"AV_(package\d+|LSM6DSO|LIS3MDL)",(-35.71,20.61,49.008))
    b.export(lib,"AV02","Motion sensor","Pololu 2862 · MinIMU-9 v6","#155135",
             "Six header pads and the M2 seat follow the installed carrier. Surface lands are reconstructed from package feet.",.025)
    lib.mount("AV02","AV_board",(-35.71,20.61,49.008),replace=["AV_pad_.*"])

    b = Surface(17.78,17.78,1.5748,.35)
    for i,pin in enumerate(("EN","VIN","GND","GND","OUT")):
        y = -3.175+2.54*i
        b.hole(7.62,y,1.016)
        b.label(pin,6.04,y+(.49 if i<2 else 0),.44)
    for s in (-1,1):
        b.hole(6.731*s,-6.731*s,2.1844,"mount")
    for x,y in ((5.817,1.168),(2.413,-3.429)):
        b.hole(x,y,.508,"via",.83)
    b.label("D24V25F5" if motor5 else "D24V25F3",0,-8.15,.67)
    for face in ("F","B"):
        b.placement_marks(lib,"Base/R2849_contacts_1",(-98,0,53.7874),metals=True,face=face)
    b.placement_marks(lib,"Base/R2849_(choke|silicon|MLCC)_1",(-98,0,53.7874))
    b.export(lib,"B56","Motor buck","Pololu 2850 · D24V25F5" if motor5 else "Pololu 2849 · D24V25F3","#164a36",
             "Five header positions, two smaller bores and two mounting holes from the installed model.")
    lib.mount("B56","Base/R2849_PCB_1",(-98,0,53.7874))

    b = Surface(62.865,25.4,1.6,.31)
    dx = 34.63-62.865/2
    for row in csv.DictReader(lib.source(ROOT/"sourcing/devkit-drill.csv").open()):
        b.hole(34.63-float(row["dxf_y"])-dx,float(row["dxf_x"])-12.7,float(row["hole_mm"]))
    for row in csv.DictReader(lib.source(ROOT/"sourcing/devkit-top.csv").open()):
        x,y,w,h = (float(row[k]) for k in ("x","y","width","length"))
        b.pads["F"].append(rect(34.63-y-dx,x-12.7,h,w))
    for quad in lib.model["screen"]:
        b.ink.append(sh.Polygon([(x-dx,y) for x,y,z in quad]).buffer(0))
    for text,u,v,z,h,finish in lib.model["legends"]:
        if finish=="ink" and z<58.7:
            b.label(text,34.63-v-dx,u-12.7,h,90)
    # WROOM-1U. The castellated perimeter is open to the edge.
    radio = Surface(19.2,18,.8,.14)
    edges = [(-9.6+1.19+i*1.27,s*9) for s in (-1,1) for i in range(14)]
    edges += [(9.6,(i-5.5)*1.27) for i in range(12)]
    for x,y in edges:
        radio.shape = radio.shape.difference(disk((x,y),.55))
        for side in radio.pads:
            radio.pads[side].append(disk((x,y),.94))
        b.pads["F"].append(rect(x-18.61-dx,y,1.35 if x==9.6 else .74,.74 if x==9.6 else 1.35))
    b.export(lib,"B10","Controller","Espressif DevKitC-1U v1.1 · DXF","#222532",
             "44 header holes, DXF pads, module footprint and reconstructed markings.")
    lib.mount("B10","Base/ESP32_S3_1U_1",(dx,0,57.85))
    radio.export(lib,"AQ","Controller radio","ESP32-S3-WROOM-1U · AQ model","#143d33",
                 "40 castellated contacts. The shield conceals the RF circuit.")
    lib.mount("AQ","AQ_PCB",(-18.61,0,59.05))

    # Same tilted datum as the B14 camera assembly. Local +u is +Y,
    # +v is up the card and +w points through the optical axis.
    from pan_route import FRAME,ORIGIN
    normal,across,up = FRAME.T
    axes = [across,up,normal]
    b = Surface(27,40.5,1,.12)
    for side,labels in ((-1,"5V G 12 13 15 14 2 4"),(1,"3V 16 0 G V RX TX G")):
        for j,pin in enumerate(labels.split()):
            y = 4.61+2.54*j-20.25
            b.hole(side*11.43,y,.9,land=1.5)
            b.label(pin,side*9.67,y,.91)
    camera = ORIGIN+.5*normal+20.25*up
    b.placement_marks(lib,"AM_reg_(pin_.*|tab)",camera,axes,True,"B")
    b.placement_marks(lib,"AM_(microSD|flash|FPC_socket)",camera,axes)
    b.placement_marks(lib,"AM_FPC_contact_.*",camera,axes,metals=True)
    b.export(lib,"B14","Pan camera","ESP32-CAM · B14 installed layout","#143338",
             "16 solder positions on 2.54 mm centers. Layout follows the tilted camera assembly.",.035)
    lib.mount("B14","AM_PCB",camera,axes,["AM_pad_.*"])
    b = Surface(18,25.5,.62,.12)
    path = [(-7,34.2),(-7,38.9),(-4,38.9),(-4,35.4),(-1,35.4),(-1,38.9),
            (2,38.9),(2,35.4),(5,35.4),(5,38.9),(7,38.9)]
    b.pads["F"].append(sh.LineString([(-x,y-27.25) for x,y in path]).buffer(.27))
    b.export(lib,"B14R","Camera radio","ESP32-CAM · antenna face","#173f36",
             "Illustrative antenna from the camera model. No RF performance inferred.")
    lib.mount("B14R","AM_radio_pcb",ORIGIN-.31*normal+27.25*up,[-across,up,-normal],["AM_antenna"])

    b = Surface(45.5,20,1.6,.22)
    for i,pin in enumerate(("GND","ECHO","TRIG","VCC")):
        x = -3.81+2.54*i
        b.hole(x,7,1.02,land=1.73)
        b.label(pin,x,8.58,.61)
    for x in (-13,13):
        b.ink.append(disk((x,0),16.6).difference(disk((x,0),16.34)))
    b.label("HC-SR04",0,2.98,1.38)
    b.export(lib,"B15","Front sonar","HC-SR04 · B15 terminal model","#155796",
             "Four fitted wire ends. Pad sizes and print are estimates. Module versions vary.")
    lib.mount("B15","Base/Sonar_board_1",(129,0,25),[(0,1,0),(0,0,1),(1,0,0)])

    b = Surface(26.9,13,2.2,.21)
    for j,pin in enumerate(("VCC","GND","TX","RX")):
        y = -4+j*2.54
        b.pads["F"].append(rect(12.62,y,1.66,1.25))
        b.label(pin,10.45,y,.83)
    meander = [(-7.1,-5),(-12.5,-5),(-12.5,-3),(-8.8,-3),(-8.8,-1),
               (-12.5,-1),(-12.5,1),(-8.8,1),(-8.8,3),(-12.5,3),(-12.5,5)]
    b.pads["F"].append(sh.LineString(meander).buffer(.29))
    b.label("HM-10",2,4.8,1.35)
    b.export(lib,"B13","Bluetooth","HM-10 · B13 connection model","#155183",
             "Envelope includes components. Only fitted harness lands shown. Verify pin order and antenna on the purchased module.")
    lib.mount("B13","Base/BLE_module_1",(-86,-27,75.1))

def routed(lib):
    for side,y,rail in (("L",-22.5,"Logic"),("S",22.5,"Servo")):
        key = "AG"+side
        lib.cam(key,rail+" buck",key,"Drill view shows the filled thermal vias open. Caps are fitted in the assembly.",.055)
        lib.mount(key,"AG_"+side+"_Board",(-98,y,53.7874),replace=["AG_"+side+"_Lands"])
    lib.cam("AA01","Servo controller","edge","J3 receives the servo supply. J4 to J6 feed the servos.")
    lib.mount("AA01","Servo/AA01_laminate_1",(61,0,58.785),replace=[r"Servo/AA01_land_.*"])
    lib.cam("AK01","Servo bypass","AK","Three identical taps serve pan and both jaws.")
    for site,x,y,z in (("PAN",117.7,1,78.18),("JAW_L",127.7,23,48.18),("JAW_R",127.7,-21,48.18)):
        prefix = "AK_"+site+"_"
        lib.mount("AK01",prefix+"PCB",(x,y,z),replace=[prefix+r"(barrel\d|[CJ]1_(VS|GND))"])
    from monitor_board import COPPER_UM, ROUTE
    with lib.source(FAB/"make.csv").open(encoding="utf-8") as f:
        monitor, = (r for r in csv.DictReader(f) if r["id"]=="TB-N01")
    if monitor["route"] != ROUTE:
        raise ValueError("Regenerate the TB-N01 build list before rendering")
    # The mounted finish bridges the mask opening to the lead seating plane
    # at Z=53.97. It is solder, separate from the etched copper layers.
    lib.cam("N01","Current monitor","monitor",
            f"{COPPER_UM} µm finished copper on both faces. Verify the complete hot path at J1 with a four-wire measurement (≤ 6.5 mΩ).",
            finish=round(53.97-53.90,3))
    foils = {l["name"]:l["thickness"] for l in lib.boards["N01"]["layers"] if l["type"]=="Copper"}
    if foils!={"F.Cu":COPPER_UM/1000,"B.Cu":COPPER_UM/1000}:
        raise ValueError("N01 CAM stack differs from the build list")
    lib.mount("N01","Base/Monitor_PCB_1",(-65,22,53.1),replace=[r"Base/Monitor_(Copper|Barrel)_.*"])
    lib.cam("Q01","Temperature probes","paired","J1 connects to the deck. J2 to J11 receive the ten probe pairs.",.035)
    lib.mount("Q01","Thermal/Q01",(100,0,48.2),replace=[r"Thermal/J\d+-\d+"])
    lib.cam("Z02","Interlock return","return","The installed return revision carries the AHCT132 gate.")
    lib.mount("Z02","Permit/Permit_PCB_1",(86.5,0,61.8))
    lib.cam("ENC","Axle encoders","encoder","Two vertical boards. Component faces point toward their respective axles.",.04)
    for i,sign in enumerate((-1,1),1):
        lib.mount("ENC","Base/Encoder_board_"+str(i),(sign*43.9,0,18.8),[(0,sign,0),(0,0,1),(sign,0,0)])
    for n,p in lib.parts.items():
        if n.startswith(("Base/Encoder_pad_","Base/Encoder_land_")):
            lib.replaced[n] = "Base/Encoder_board_"+("1" if p[5][0]<0 else "2")


def build():
    lib = Library()
    routed(lib)
    purchased(lib)
    lib.save()


if __name__=="__main__":
    build()
