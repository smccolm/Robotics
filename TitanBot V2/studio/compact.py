"""Render the compact robot using the same scene scale and optics as AE."""
import bpy
import math
import numpy as np
import json
import struct
import sys
import hashlib
from pathlib import Path
from mathutils import Vector, Euler
from functools import lru_cache

ROOT = Path(__file__).resolve().parents[1]
args = sys.argv[sys.argv.index("--") + 1 :] if "--" in sys.argv else []
draft = "draft" in args
out = ROOT / (".cache" if draft else "renders")
out.mkdir(exist_ok=True)
bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene
scene.render.engine = "CYCLES"
prefs = bpy.context.preferences.addons["cycles"].preferences
for backend in ("OPTIX", "CUDA", "METAL", "HIP"):
    try:
        prefs.compute_device_type = backend
        prefs.refresh_devices()
        if any(d.type == backend for d in prefs.devices):
            for d in prefs.devices:
                d.use = d.type == backend
            scene.cycles.device = "GPU"
            break
    except (TypeError, RuntimeError):
        pass
scene.cycles.samples = 10 if draft else 48
scene.cycles.use_denoising = True
scene.cycles.max_bounces = 7
scene.cycles.sample_clamp_indirect = 3
scene.cycles.adaptive_threshold = 0.045 if draft else 0.012
scene.render.resolution_x = 1152 if draft else 2400
scene.render.resolution_y = 768 if draft else 1600
scene.render.resolution_percentage = 100
scene.render.image_settings.file_format = "PNG"
scene.view_settings.view_transform = "AgX"
scene.view_settings.look = "AgX - Medium High Contrast"
scene.unit_settings.system = "METRIC"
scene.unit_settings.scale_length = 0.01
scene.world = bpy.data.worlds.new("Dusk")
scene.world.color = (0.16, 0.195, 0.24)
S = 0.1


def mm(v):
    return Vector(v) * S


def rgb(hex):
    return tuple((int(hex[j : j + 2], 16) / 255) ** 2.2 for j in (1, 3, 5)) + (1.0,)


@lru_cache(None)
def mat(color, metall=0.0, rough=0.46, grain=""):
    m = bpy.data.materials.new(color + grain)
    if not m.use_nodes:
        m.use_nodes = True
    nt = m.node_tree
    p = nt.nodes.get("Principled BSDF")
    p.inputs["Base Color"].default_value = rgb(color)
    p.inputs["Metallic"].default_value = metall
    p.inputs["Roughness"].default_value = rough
    if grain:
        coord = nt.nodes.new("ShaderNodeTexCoord")
        noise = nt.nodes.new("ShaderNodeTexNoise")
        nt.links.new(coord.outputs["Object"], noise.inputs["Vector"])
        noise.inputs["Scale"].default_value = {
            "rubber": 48,
            "floor": 3,
            "polymer": 50,
            "anodized": 80,
            "mould": 150,
            "silicone": 105,
        }.get(grain, 38)
        noise.inputs["Detail"].default_value = 2.4
        bump = nt.nodes.new("ShaderNodeBump")
        bump.inputs["Strength"].default_value = {"mould": 0.045, "silicone": 0.16}.get(grain, 0.32)
        bump.inputs["Distance"].default_value = 0.006 if grain in ("polymer", "floor") else 0.0027
        nt.links.new(noise.outputs["Fac"], bump.inputs["Height"])
        nt.links.new(bump.outputs["Normal"], p.inputs["Normal"])
        if grain != "floor":
            edge = nt.nodes.new("ShaderNodeBevel")
            edge.inputs["Radius"].default_value = (
                0.012 if grain in ("polymer", "anodized") else 0.005
            )
            edge.samples = 3
            nt.links.new(edge.outputs["Normal"], bump.inputs["Normal"])
    return m


steel = mat("#cfd5dd", 0.91, 0.26, "metal")
gold = mat("#e7ad4e", 0.83, 0.29, "metal")
pcb = mat("#075549", 0.23, 0.31, "epoxy")
black = mat("#121417", 0.06, 0.4, "polymer")
ink = mat("#f1eee1", 0.03, 0.49)
graphite = mat("#50535a", 0.57, 0.47, "anodized")
tire = mat("#202125", 0.01, 0.67, "rubber")
amber = mat("#e86715", 0.03, 0.57, "polymer")
blue = mat("#145281", 0.16, 0.35, "epoxy")
brass = mat("#bd7e2b", 0.84, 0.32, "metal")
board_omit = []


def setup(name, mesh, material, position, rotation=(0, 0, 0), omit=False):
    obj = bpy.data.objects.new(name, mesh)
    scene.collection.objects.link(obj)
    obj.location = mm(position)
    obj.rotation_euler = Euler(tuple(math.radians(a) for a in rotation), "XYZ")
    if not mesh.materials:
        mesh.materials.append(material)
    if omit:
        board_omit.append(obj)
    return obj


def cable(name,points,radius,finish,omit):
    crv=bpy.data.curves.new(name, "CURVE")
    crv.dimensions="3D"
    crv.bevel_depth=radius*S
    crv.bevel_resolution=4
    crv.use_fill_caps=True
    line=crv.splines.new("POLY")
    line.points.add(len(points)-1)
    for v,p in zip(line.points,points):
        v.co=(*mm(p),1)
    setup(name,crv,finish,(0,0,0),omit=omit)



def point(o, dest):
    o.rotation_euler = (mm(dest) - o.location).to_track_quat("-Z", "Y").to_euler()


def softbox(pos, target, width, height, power, color):
    lamp = bpy.data.lights.new("Softbox", "AREA")
    lamp.shape = "RECTANGLE"
    lamp.size = width * S
    lamp.size_y = height * S
    lamp.energy = power
    lamp.color = color
    o = bpy.data.objects.new("Softbox", lamp)
    scene.collection.objects.link(o)
    o.location = mm(pos)
    point(o, target)
    return o


softbox((120, -330, 440), (35, 0, 0), 520, 240, 34500, (1, 0.91, 0.82))
softbox((-170, 250, 260), (-65, 0, 50), 450, 65, 22800, (0.8, 0.89, 1))
softbox((450, 120, 116), (98, 0, 80), 190, 290, 14200, (1, 0.87, 0.71))
softbox((-380, -120, 160), (-65, 0, 50), 120, 250, 15000, (0.66, 0.79, 1))
cam = bpy.data.cameras.new("Studio")
scene.camera = bpy.data.objects.new("Studio", cam)
scene.collection.objects.link(scene.camera)
cam.clip_end = 3000

buf=(ROOT/"fabrication/compact/compact.bin").read_bytes()
data=json.loads((ROOT/"results/af-model.json").read_bytes())
assert data["sha256"]==hashlib.sha256(buf).hexdigest()
base=1e3
for n,g,c,nv,nt,lo,step,off,idx in data["parts"]:
    v=np.frombuffer(buf,"<u2",3*nv,off).reshape(-1,3)*step+lo
    t=np.frombuffer(buf,"<u2" if nv<65536 else "<u4",nt,idx)
    mesh=bpy.data.meshes.new(n)
    mesh.vertices.add(nv)
    mesh.vertices.foreach_set("co",(v*S).astype(np.float32).reshape(-1))
    mesh.loops.add(nt)
    mesh.loops.foreach_set("vertex_index",t.astype(np.int32))
    mesh.polygons.add(nt//3)
    mesh.polygons.foreach_set("loop_start",np.arange(0,nt,3,dtype=np.int32))
    mesh.update()
    mesh.shade_smooth()
    mesh.set_sharp_from_angle(angle=math.radians(29))
    base=min(base,v[:,2].min())
    m=mat(c,.06,.36,"polymer")
    if any(word in n for word in ("M3x","_M2","Axle","screw","nut","bearing","Pillar","Post","UFL_","lever","washer","bushing","AF03","AF04","Pin_","Link_","M1.6")):m=steel
    if "Roller_" in n:m=tire
    if "Spider_" in n:m=mat("#fbfbf4",.12,.23,"polymer")
    if "PCB" in n or n=="AF01":m=mat(c,.12,.33,"epoxy")
    if "land_" in n or "pin_" in n:m=gold
    if n=="AF02":m=mat("#2e404c",.06,.32,"polymer")
    if n.startswith("AH_"):m=steel
    if n.startswith("AH01"):m=mat("#343d46",.035,.43,"polymer")
    if "/TT_housing" in n:m=mat("#f7b818",.03,.39,"mould")
    if "/TT_motor_can" in n:m=steel
    if "/TT_terminal" in n:m=brass
    if n.startswith(("Servo/BA_","Servo/AA01_J3_")) and n!="Servo/AA01_J3_1":m=steel
    if n.startswith("Servo/BA_bar_"):m=brass
    if n.startswith("AZ_"):m=black if c=="#30383e" else brass if c=="#cf9f51" else steel
    if n.startswith(("Pin_","Terminal_","Core_")):m=steel
    if "/TT_end_cap" in n:m=black
    if n.startswith("AM_"):
        if n=="AM_01":m=mat(c,.04,.43,"polymer")
        if n.startswith(("AM_pad_","AM_FPC_contact","AM_antenna")):m=gold
        if n.startswith(("AM_microSD","AM_shield","AM_reg_pin","AM_solder","AM_reset")):m=steel
        if n=="AM_optics":m=mat("#0f2037",.54,.08)
        if n.startswith(("AM_relief_",)):m=mat(c,.04,.41,"silicone")
        if n in ("AM_flex","AM_sensor_flex"):m=mat(c,.28,.33,"epoxy")
    if n.startswith("AQ_"):
        if n=="AQ_PCB":m=pcb
        if n in ("AQ_shield","AQ_crimp","AQ_ferrule","AQ_toes","AQ_headers"):m=steel
        if n in ("AQ_pin","AQ_socket","AQ_lands","AQ_plug"):m=gold
    if n.startswith("AK_"):
        if "_J1_" in n or "_C1_" in n:m=gold
        if any(q in n for q in ("_joint_","_tab_","_fillet_","_barrel")):m=steel
        if n.endswith("_seal"):m=mat("#537d80",.04,.37,"rubber")
    if n.startswith("AG_"):
        if n.endswith("Board"):m=pcb
        if n.endswith("Lands"):m=gold
        if n.endswith("Metallization"):m=steel
    setup(n,mesh,m,(0,0,0),omit=g=="roof")
for w in json.loads((ROOT/"results/af-wires.json").read_bytes()):
    cable(w["name"],w.get("insulation",w.get("jacket",w["points"])),w["r"],mat(w["color"],.04,.43,"rubber"),w['group'] in ('BLE','FAN','CAM','PAN','RF'))

# Render the plated rings from the routed contact table.
verts=[]; faces=[]
for net,x,y,d,hole,alias in data["pads"].values():
    m=len(verts)
    for i in range(24):
        a=i*math.pi/12
        for r in (hole/2,d/2):verts.append(mm((x+r*math.cos(a),y+r*math.sin(a),46.014)))
        u=m+2*i
        v=m+2*((i+1)%24)
        faces.append((u,u+1,v+1,v))
rings=bpy.data.meshes.new("Plating")
rings.from_pydata(verts,[],faces)
rings.update()
setup("Plating",rings,gold,(0,0,0))
for text,x,y,z,h in (("CUT",-142,7,59.11,3.45),("MAIN",-142,-7,59.15,3.45),("TITANBOT    /    AF01",9,39,46.04,2.0)):
    f=bpy.data.curves.new(text,"FONT")
    f.body=text
    f.align_x="CENTER"
    f.align_y="CENTER"
    f.size=h*S
    setup(text,f,ink,(x,y,z))
optical=json.loads((ROOT/"results/am-motion.json").read_bytes())
normal=np.array(optical["forward"])
up=np.cross(normal,[0,1,0])
for i,pins in enumerate((("5V","G","12","13","15","14","2","4"),("3V","16","0","G","V","RX","TX","G"))):
    for j,legend in enumerate(pins):
        f=bpy.data.curves.new("B14 mark","FONT")
        f.body=legend
        f.align_x=f.align_y="CENTER"
        f.size=.91*S
        at=optical["eye"]-11.007*normal+(-8.39+j*2.54)*up+[0,(-1 if not i else 1)*9.67,0]
        setup("B14 mark",f,ink,at,(90-optical["pitch"],0,-90),omit=True)
# The module ID is a placement aid. No serial or certification is implied.
for name,x,size in (("ESP32-S3", -21.1, 1.65),("WROOM-1U",-18.7,1.65)):
    f=bpy.data.curves.new("AQ mark","FONT")
    f.body=name
    f.align_x=f.align_y="CENTER"
    f.size=size*S
    setup("AQ mark",f,graphite,(x,0,61.855),(0,0,90))
bpy.ops.mesh.primitive_plane_add(size=50000,location=(0,0,(base-.02)*S))
ground=bpy.context.object
bpy.context.object.data.materials.append(mat("#424d59",.2,.54,"floor"))
fill=softbox((160,-23,22),(128,-22,48),34,19,95,(.85,.92,1))
for key,pos,target,lens in (("motorAZ",(74,91,27),(108,31,16),59),
                             ("powerBA",(5,-38,89),(47.4,0,56.8),51),
                             ("hostBD",(43,-62,72),(59.4,-32.6,55.6),61),
                             ("servoAZ",(35,-85,118),(58,-19,60),65),
                             ("compactAF",(-457,-678,412),(5,0,69),73),
                             ("cameraAM",(265,-87,157),(104,-3,123.5),69),
                             ("terminalsAM",(-39,-74,150),(100,-6,125),62),
                             ("controlsAF",(-222,-79,305),(-124,0,62),79),
                             ("wiringAF",(-45,-131,605),(-4,0,48),54),
                             ("coaxAQ",(-68,-84,288),(-74,1,59),59),
                             ("socketAQ",(-44,-23,99),(-22,3,60.9),70),
                             ("cradleAH",(163,166,90),(79,26,16),68),
                             ("tapAK",(151,-38,70),(127.7,-21,48),82),
                             ("jointAK",(145,-33,30),(127.7,-21,47.5),68)):
    if args and key not in args and args!=["draft"]:continue
    for o in scene.objects:o.hide_render=False
    ground.location.z=(base-.02)*S
    fill.hide_render=key not in ("tapAK","jointAK")
    if key in ("wiringAF","coaxAQ","socketAQ","servoAZ"):
        for o in board_omit:
            o.hide_render=key in ("wiringAF","servoAZ") or not o.name.startswith(("AQ_","RF","Base/UFL_mast"))
    if key=="hostBD":
        for o in board_omit:o.hide_render=True
    if key=="powerBA":
        for o in scene.objects:
            if o.type not in ("MESH","FONT","CURVE") or o==ground:continue
            o.hide_render=not o.name.startswith(("Servo/","AZ_AA2","AA2.","AF01","Plating","C4_","C5_","Pin_ENCF","AWL_","AWR_"))
    if key=="motorAZ":
        for o in scene.objects:
            if o.type not in ("MESH","FONT","CURVE") or o==ground:continue
            o.hide_render=not o.name.startswith(("FL/TT_","FL1","FL2","AZ_FL","AH01-FL","AH02-FL","AH_FL_","Plug_FL","Sleeve_FL","Terminal_FL","Core_FL","Pin_FL"))
        ground.location.z=2.99*S
    if key=="cradleAH":
        for o in scene.objects:
            if o.type not in ("MESH","FONT","CURVE") or o==ground:continue
            o.hide_render=not o.name.startswith(("FL/TT_","AH01-FL","AH02-FL","AH_FL_"))
        ground.location.z=2.99*S
    if key in ("tapAK","jointAK"):
        for o in scene.objects:
            if o.type not in ("MESH","FONT","CURVE") or o==ground:continue
            # Show the entire right servo cable end. Remove the seal only
            # in the inverted inspection to expose the two solder joints.
            o.hide_render=not o.name.startswith(("AK_JAW_R_","Base/MG90D_shell_1","Base/MG90D_pigtail_1","W048","W049","W050","AZ_W048_B"))
            if key=="jointAK" and o.name.endswith("_seal"):o.hide_render=True
        ground.location.z=(45 if key=="tapAK" else 0)*S
    scene.camera.location=mm(pos)
    cam.lens=lens
    point(scene.camera,target)
    scene.render.filepath=str(out/(key+".png"))
    bpy.ops.render.render(write_still=True)
