"""Render the compact robot using the same scene scale and optics as AE."""
import bpy
import math
import numpy as np
import json
import struct
import sys
import hashlib
from pathlib import Path
from mathutils import Vector, Euler, Matrix
from functools import lru_cache

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / "studio"),str(ROOT)]
from compact4195.viewer_release import FAB, studio_revision
from installed import Installed, triangles
args = sys.argv[sys.argv.index("--") + 1 :] if "--" in sys.argv else []
draft = "draft" in args
out = ROOT/".cache" if draft else FAB/"renders"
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
            "dipped": 92,
        }.get(grain, 38)
        noise.inputs["Detail"].default_value = 2.4
        bump = nt.nodes.new("ShaderNodeBump")
        bump.inputs["Strength"].default_value = {"mould": 0.045, "silicone": 0.16, "dipped": .10}.get(grain, 0.32)
        bump.inputs["Distance"].default_value = 0.006 if grain in ("polymer", "floor") else 0.0027
        nt.links.new(noise.outputs["Fac"], bump.inputs["Height"])
        nt.links.new(bump.outputs["Normal"], p.inputs["Normal"])
        if grain not in ("floor","jacket","foil","glass","mask"):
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
    crv.bevel_resolution=12 if name in servo_ids else 4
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
softbox((450, 120, 220), (98, 0, 80), 190, 235, 12800, (1, 0.87, 0.71))
softbox((-380, -120, 160), (-65, 0, 50), 120, 250, 15000, (0.66, 0.79, 1))
cam = bpy.data.cameras.new("Studio")
scene.camera = bpy.data.objects.new("Studio", cam)
scene.collection.objects.link(scene.camera)
cam.clip_end = 3000

buf=(FAB/"compact.bin").read_bytes()
manifest=(FAB/"af-model.json").read_bytes()
harness=(FAB/"af-wires.json").read_bytes()
data=json.loads(manifest)
assert data["sha256"]==hashlib.sha256(buf).hexdigest()
installed=Installed(S)
revision=studio_revision()
base=1e3
servo_ids={f"W{i:03}" for i in range(42,51)}
def board_piece(name):
    return name.startswith(("Base/B10_","Base/ESP32_S3_1U_","Base/DevKit_","B10 mark")) or (
        name.startswith("AQ_") and name not in {"AQ_plug","AQ_crimp","AQ_ferrule"})
for n,g,c,nv,nt,lo,step,off,idx in data["parts"]:
    if n in installed.cards["replaced"]:
        continue
    if n=="AF01" or n in installed.cards["mounts"]:
        installed.board(n,g,setup,mat)
        continue
    transform=None
    if n in installed.info["instances"]:
        mesh,transform=installed.wheel_part(n)
        base=min(base,lo[2])
    else:
        v=np.frombuffer(buf,"<u2",3*nv,off).reshape(-1,3)*step+lo
        t=np.frombuffer(buf,"<u2" if nv<65536 else "<u4",nt,idx)
        mesh=triangles(n,v,t.reshape(-1,3),S)
        base=min(base,v[:,2].min())
    m=mat(c,.06,.36,"polymer")
    if any(word in n for word in ("M3x","_M2","Axle","screw","nut","bearing","Pillar","Post","UFL_","lever","washer","bushing","AF03","AF04","Pin_","Link_","M1.6")):m=steel
    if n.startswith("Post/AA"):
        if n.endswith(("/socket","/shoulder")):m=mat(c,.03,.38,"mould")
        elif "solder" not in n.lower():m=gold
    if n.startswith("Servo/R99_end"):m=steel
    if "Roller_" in n:m=tire
    if "Spider_" in n:m=mat("#fbfbf4",.12,.23,"polymer")
    if "PCB" in n:m=mat(c,.12,.33,"epoxy")
    if "land_" in n or "pin_" in n:m=gold
    if "/Wheel_pin_" in n:m=steel
    if "/Core_" in n:m=mat("#60869a",.03,.38,"polymer")
    if "/Axle_cushion_" in n:m=tire
    if "/Axle_lock_ring_" in n:m=mat("#171c24",.02,.43,"polymer")
    if "/Hub_" in n or "/Rim_" in n:m=mat("#34373c",.08,.31,"polymer")
    if n=="AF02":m=mat("#2e404c",.06,.32,"polymer")
    if n.startswith("AH_"):m=steel
    if n.startswith("AH01"):m=mat("#343d46",.035,.43,"polymer")
    if "/TT_housing" in n or "/TT_4195" in n:m=mat(c,.03,.39,"mould")
    if "/TT_motor_can" in n:m=mat(c,.82,.43)
    if "/PH " in n:m=steel if "crimp" in n or "blade" in n else mat(c,.02,.43,"mould")
    if n.startswith(("Servo/BA_","Servo/AA01_J3_")) and n!="Servo/AA01_J3_1":m=steel
    if n.startswith("Servo/BA_bar_"):m=brass
    if n.startswith("AZ_"):m=black if c=="#30383e" else brass if c=="#cf9f51" else steel
    if n.startswith(("Pin_","Terminal_","Core_")):m=steel
    if "/TT_end_cap" in n:m=mat(c,.05,.37,"mould")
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
        if n.endswith("_C1"):m=mat(c,.015,.27,"dipped")
        elif "_mark_" in n or "_CH" in n:m=mat(c,.02,.51)
        elif "_joint_" in n:m=mat(c,.89,.34,"metal")
        elif "_lead_" in n:m=steel
        elif n.endswith("_seal"):m=mat(c,.035,.54,"silicone")
    if n.startswith("Base/DevKit_pins_"):m=mat("#c8bda6",.85,.27,"metal")
    if n.startswith("Base/B10_"):
        role=n.split("_")[-1]
        if role in ("pad","lead","tail","bezel","shell","tab"):m=mat(c,.84,.30,"metal")
        elif role in ("contact","die"):m=gold
        elif role=="lens":m=mat(c,.02,.19)
        else:m=mat(c,.035,.48,"mould")
    if n=="AQ_shield":m=mat("#b9b4ab",.76,.44,"metal")
    if n.startswith("Base/MG90D_pigtail_") or (n.startswith("AK_") and ("_exit_" in n or "_tail_" in n)):
        m=mat(c,.04,.43,"jacket")
    if n.startswith("AG_"):
        if n.endswith("Board"):m=pcb
        if n.endswith("Lands"):m=gold
        if n.endswith("Metallization"):m=steel
    if transform is not None:
        key=installed.info["instances"][n][0]
        if key in installed.wheel["metal"]:m=mat(c,.79,.28,"metal")
        elif key=="silicone":m=mat(c,0,.52,"silicone")
        else:m=mat(c,.04,.28 if key.startswith("face-") else .38,"polymer")
    obj=setup(n,mesh,m,(0,0,0),omit=g=="roof")
    if transform is not None and key.startswith("face-") and len(mesh.materials)==1:
        mesh.materials.append(mat(installed.wheel["field"],.09,.22))
        split=installed.wheel["geometry"][key][-1]//3
        mesh.polygons.foreach_set("material_index",(np.arange(len(mesh.polygons))>=split).astype(np.int32))
    if transform is not None:obj.matrix_world=transform
for w in json.loads(harness):
    cable(w["name"],w.get("insulation",w.get("jacket",w["points"])),w["r"],mat(w["color"],.04,.43,"jacket" if w["name"] in servo_ids else "rubber"),w['group'] in ('BLE','FAN','CAM','PAN','RF'))

# Control labels belong to the printed switch guard, not the AF01 artwork.
for text,x,y,z,h in (("CUT",-142,7,59.11,3.45),("MAIN",-142,-7,59.15,3.45)):
    f=bpy.data.curves.new(text,"FONT")
    f.body=text
    f.align_x="CENTER"
    f.align_y="CENTER"
    f.size=h*S
    setup(text,f,ink,(x,y,z))
finishes={"ink":ink,"etch":mat("#635f56",.4,.49),"laser":mat("#a4a198",.08,.56)}
for name,u,v,z,size,finish in data["legends"]:
    if finish=="ink" and z<58.7:continue  # printed in the shared B10 legend
    f=bpy.data.curves.new("B10 mark","FONT")
    f.body=name
    f.align_x=f.align_y="CENTER"
    f.size=size*S
    setup("B10 mark",f,finishes[finish],(34.63-v,u-12.7,z),(0,0,90))
bpy.ops.mesh.primitive_plane_add(size=50000,location=(0,0,(base-.02)*S))
ground=bpy.context.object
bpy.context.object.data.materials.append(mat("#424d59",.2,.54,"floor"))
socket_light=softbox((45,-72,50),(59.6,-36,52),32,12,32,(.94,.97,1))
fill=softbox((160,-23,22),(128,-22,48),34,19,95,(.85,.92,1))
hatch_light=softbox((-100,-145,-228),(0,0,0),200,165,9800,(.95,.97,1))
edge_light=softbox((90,118,-95),(0,0,0),175,48,3850,(1,.92,.82))
views = (("hatchY11",(14,-65,-315),(0,0,0),60),
                             ("pcbAF",(-12,-36,98),(6,0,45.2),61),
                             ("wheelRoot",(82,148,48),(60.4,77,15.1),60),
                             ("wheelDome",(11,-18,67),(60.4,58,15.1),56),
                             ("wheelCompact",(149,201,68),(60.4,62,15.1),56),
                             ("motorAZ",(156,-57,48),(107,19,16),58),
                             ("feedback",(109,106,80),(68,22,22),42),
                             ("service",(-50,-105,114),(-87,-4,51),59),
                             ("powerBA",(2,-41,67),(42.25,0,52),68),
                             ("probeBE",(43,-45,81),(60.1,-14.2,55.85),66),
                             ("hostBD",(74,-90,70),(59.6,-36,53.6),68),
                             ("servoAZ",(35,-85,118),(58,-19,60),65),
                             ("compactAF",(-457,-678,412),(5,0,69),73),
                             ("cameraAM",(265,-87,157),(104,-3,123.5),69),
                             ("terminalsAM",(-39,-74,150),(100,-6,125),62),
                             ("controlsAF",(-222,-79,305),(-124,0,62),79),
                             ("wiringAF",(-45,-131,605),(-4,0,48),54),
                             ("coaxAQ",(-68,-84,288),(-74,1,59),59),
                             ("controllerB10",(78,85,139),(4,0,58.4),64),
                             ("socketAQ",(-44,-23,99),(-22,3,60.9),70),
                             ("cradleAH",(163,166,90),(85,25,16),59),
                             ("tapAK",(163,6,61),(128.65,-21,53.2),56),
                             ("jointAK",(136,-41,24),(128.65,-21,48.5),66))
# The individual board portraits reuse the installed meshes, with the
# other parts hidden. Keep them last so the robot pose stays intact.
portraits = [("card"+k,(-25,-115,225),(0,0,0),65) for k in installed.samples]
for key,pos,target,lens in [*views,*portraits]:
    if args and key not in args and args!=["draft"]:continue
    for o in scene.objects:o.hide_render=False
    ground.location.z=(base-.02)*S
    hatch_light.hide_render=edge_light.hide_render=key!="hatchY11"
    ground.hide_render=key=="hatchY11"
    socket_light.hide_render=key!="hostBD"
    fill.hide_render=key not in ("tapAK","jointAK")
    if key in ("wiringAF","coaxAQ","socketAQ","servoAZ"):
        for o in board_omit:
            o.hide_render=key in ("wiringAF","servoAZ") or not o.name.startswith(("AQ_","RF","Base/UFL_mast"))
    if key=="pcbAF":
        for o in scene.objects:
            if o.type in ("MESH","FONT","CURVE") and o!=ground:
                o.hide_render=not o.name.startswith("AF01/")
        ground.location.z=41*S
    if key=="hostBD":
        for o in board_omit:o.hide_render=True
    if key=="service":
        for o in scene.objects:
            if o.type not in ("MESH","FONT","CURVE") or o==ground:continue
            o.hide_render=not o.name.startswith(("AF01/","Base/Monitor","Post/","AG_","Base/R2850","AF09","Dock/","Probe/","Thermal/","P2","Q2","P3","Q3","P4","Q4","AU02_","AU03_"))
    if key=="probeBE":
        for o in scene.objects:
            if o.type not in ("MESH","FONT","CURVE") or o==ground:continue
            o.hide_render=not o.name.startswith(("AWR_","Dock/NT0/","Probe/P0","Probe/Q0","Thermal/Q02-1","Thermal/Bead-0","Thermal/Bead-5",
                "Thermal/Bond-0","Thermal/Bond-5","P0A","P0B","Q0A","Q0B","AZ_P0","AZ_Q0","AF01/"))
    if key=="powerBA":
        for o in scene.objects:
            if o.type not in ("MESH","FONT","CURVE") or o==ground:continue
            o.hide_render=not o.name.startswith(("Servo/","Post/AA","AF01/","C4_","C5_","Pin_ENCF","AWL_","AWR_"))
    if key in ("wheelCompact","wheelRoot","wheelDome"):
        for o in scene.objects:
            if o.type not in ("MESH","FONT","CURVE") or o==ground:continue
            o.hide_render=not o.name.startswith("FL/") or o.name.startswith(("FL/TT_","FL/PH","FL/Encoder_"))
    if key=="feedback":
        for o in scene.objects:
            if o.type in ("MESH","FONT","CURVE") and o!=ground:
                o.hide_render=not o.name.startswith(("FL/TT_","FL/PH","FL-M","FL-H","ENCF","Header_ENCF","Plug_ENCF","Axle/F","Decoder/F","Hall/FL","Pickup/FL","FL/Magnet","FL/Drive_","FL/Axle_","AH01-FL"))
    if key=="motorAZ":
        for o in scene.objects:
            if o.type not in ("MESH","FONT","CURVE") or o==ground:continue
            o.hide_render=not o.name.startswith(("FL/TT_","FL/PH","FL-M","FL1","FL2","AZ_FL","AH01-FL","AH02-FL","AH_FL_","Plug_FL","Sleeve_FL","Terminal_FL","Core_FL","Pin_FL"))
        ground.location.z=1.89*S
    if key=="cradleAH":
        for o in scene.objects:
            if o.type not in ("MESH","FONT","CURVE") or o==ground:continue
            o.hide_render=not o.name.startswith(("FL/TT_","FL/PH header","FL/PH blade","FL/Axle_shaft","Hall/FL","Pickup/FL","AH01-FL","AH02-FL","AH_FL_"))
        ground.location.z=1.89*S
    if key=="controllerB10":
        for o in scene.objects:
            if o.type in ("MESH","FONT","CURVE") and o!=ground:
                o.hide_render=not board_piece(o.name)
        ground.location.z=48.66*S
    if key in ("tapAK","jointAK"):
        for o in scene.objects:
            if o.type not in ("MESH","FONT","CURVE") or o==ground:continue
            # Show the entire right servo cable end. Remove the seal only
            # in the inverted inspection to expose the two solder joints.
            o.hide_render=not o.name.startswith(("AK_JAW_R_","Base/MG90D_shell_1","Base/MG90D_pigtail_1","W048","W049","W050"))
            if key=="jointAK" and o.name.endswith("_seal"):o.hide_render=True
        ground.location.z=(45 if key=="tapAK" else 0)*S
    if key.startswith("card"):
        code = key[4:]
        spec = installed.cards["boards"][code]
        for o in scene.objects:
            if o.type in ("MESH","FONT","CURVE") and o!=ground:o.hide_render=True
        a,b,c,d = spec["outline"]
        horizontal = c-a>=d-b
        rotation = Matrix.Rotation(0 if horizontal else -math.pi/2,4,"Z")
        for o,z in installed.samples[code][1]:
            o.hide_render=False
            o.matrix_world = Matrix.Translation((0,0,z*S)) @ rotation
        ground.location.z = (-spec["thickness"]/2-.06)*S
        w,h = sorted((c-a,d-b),reverse=True)
        cam.type = "ORTHO"
        cam.ortho_scale = max(w+.22*h,1.5*(h+.22*w))*S*1.12
    scene.camera.location=mm(pos)
    cam.lens=lens
    point(scene.camera,target)
    scene.render.filepath=str(out/(key+".png"))
    bpy.ops.render.render(write_still=True)
    if not draft:
        # A still is valid only for the exact installed display geometry and harness.
        inventory=FAB/"compact-studio.json"
        catalog=json.loads(inventory.read_bytes()) if inventory.is_file() else {}
        catalog[key]=dict(**revision,pcb=installed.info["pcb"],wheels=installed.info["wheels"],
            geometry=data["sha256"],
            manifest=hashlib.sha256(manifest).hexdigest(),
            harness=hashlib.sha256(harness).hexdigest(),
            image=hashlib.sha256((out/(key+".png")).read_bytes()).hexdigest())
        inventory.write_text(json.dumps(catalog,indent=2,sort_keys=True)+"\n",encoding="utf-8")
