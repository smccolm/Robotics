"""Headless Cycles previews of the actual P60 FL triangles."""
from pathlib import Path
from mathutils import Vector
import bpy
import math
import sys
import numpy as np
sys.path.insert(0, str(Path(__file__).parent))
from cap_datums import FIELD_R, FIELD_Z
P=Path(__file__).parent
out=P/"print-wheel"
cache=P.parent/".cache"/"P60"
bpy.ops.wm.read_factory_settings(use_empty=True)
sc=bpy.context.scene
sc.render.engine="CYCLES"
sc.cycles.samples=22
sc.cycles.use_denoising=True
sc.cycles.max_bounces=5
sc.render.resolution_x=1600
sc.render.resolution_y=1100
sc.render.resolution_percentage=100
sc.render.threads_mode="FIXED"
sc.render.threads=8
world=bpy.data.worlds.new("Atelier")
sc.world=world
world.use_nodes=True
world.node_tree.nodes.get("Background").inputs[0].default_value=(.26,.31,.4,1)

def material(name,c,metal=0.,rough=.38):
    m=bpy.data.materials.new(name)
    m.use_nodes=True
    b=m.node_tree.nodes.get("Principled BSDF")
    b.inputs["Base Color"].default_value=(*c,1)
    b.inputs["Metallic"].default_value=metal
    b.inputs["Roughness"].default_value=rough
    return m
steel=material("Steel",(.35,.38,.42),.85,.29)
ivory=material("Porcelain white",(.81,.84,.83),rough=.275)
enamel=material("Optional deep teal paint",(.003,.057,.055),rough=.23)
def paint_field(mesh):
    # Paint only the flat disc inside the white lip.
    v=np.empty((len(mesh.vertices),3),np.float32)
    mesh.vertices.foreach_get("co",v.ravel())
    f=np.empty((len(mesh.polygons),3),np.int32)
    mesh.polygons.foreach_get("vertices",f.ravel())
    inside=(np.abs(v[:,2]-FIELD_Z)<.0001)&(np.hypot(v[:,0],v[:,1])<=FIELD_R+.0001)
    indices=inside[f].all(axis=1).astype(np.int32)
    assert indices.sum()>10
    mesh.materials.append(enamel)
    mesh.polygons.foreach_set("material_index",indices)
graphite=material("Graphite",(.048,.060,.071))
bronze=material("Bronze",(.55,.30,.10),.74,.32)
tread=material("Cast silicone",(.031,.235,.155),.0,.53)
scene_parts={}
def part(path):
    label=path.stem.split("-")[0]
    bpy.ops.wm.stl_import(filepath=str(path))
    obj=bpy.context.active_object
    m=dict(face=ivory,core=graphite,drive=graphite,target=graphite,inner=bronze,outer=bronze,
           rim=graphite,silicone=tread).get(label,steel)
    obj.data.materials.append(m)
    if label=="face":paint_field(obj.data)
    obj.data.shade_smooth()
    obj.data.set_sharp_from_angle(angle=math.radians(37))
    # Wheel local Y is vertical, Z is the outward axle.
    obj.rotation_euler[0]=math.pi/2
    scene_parts[obj]=label

if "--pair-only" not in sys.argv:
    for path in [out/"parts"/"rim-FL-RR.stl",out/"parts"/"face-FL-RR.stl",*sorted(cache.glob("*.stl"))]:
        part(path)
    assert len(scene_parts)==87,len(scene_parts)
bpy.ops.mesh.primitive_plane_add(size=3000,location=(0,0,-30.0))
bpy.context.object.data.materials.append(material("Backdrop",(.135,.163,.197),rough=.65))
def aim(obj,pos,target=(0,0,0)):
    obj.location=pos
    obj.rotation_euler=(Vector(target)-Vector(pos)).to_track_quat("-Z","Y").to_euler()
for p,w,rgb,size in [((-70,-35,95),175000,(1,.92,.83),79),
                     ((66,-50,40),90000,(.81,.90,1),64),
                     ((26,60,72),235000,(.82,.92,1),50)]:
    bpy.ops.object.light_add(type="AREA")
    obj=bpy.context.object
    aim(obj,p)
    obj.data.energy=w
    obj.data.color=rgb
    obj.data.size=size
bpy.ops.object.camera_add()
cam=bpy.context.object
sc.camera=cam
cam.data.type="ORTHO"
cam.data.clip_end=2000
sc.view_settings.view_transform="AgX"
sc.view_settings.look="AgX - Medium High Contrast"
def shot(name,location,width,centre):
    cam.data.ortho_scale=width
    aim(cam,location,centre)
    sc.render.filepath=str(out/(name+".png"))
    bpy.ops.render.render(write_still=True)
if scene_parts:
    shot("hubcap",(38,-169,25),94,(0,0,0))
    shot("assembled",(89,-139,49),112,(0,0,0))
    for obj,label in scene_parts.items():
        obj.location.y={"face":-27,"screw":-58,"drive":24,"target":24,"pole":24,"nut":24}.get(label,0)
    shot("retention",(184,-90,67),183,(0,-13,0))

# The two finished prints side by side. Place the lowest stop on the bench.
for obj in scene_parts:
    obj.hide_render=True
for hand,x in (("FL-RR",-31),("FR-RL",31)):
    part(out/"parts"/("face-"+hand+".stl"))
    obj=bpy.context.active_object
    obj.rotation_euler[0]=0
    obj.location=(x,0,-30.-min(v[2] for v in obj.bound_box))
    if x>0:obj.data.materials[1]=ivory
sc.render.resolution_x=2000
sc.render.resolution_y=996
shot("pair",(0,-92,153),133,(0,0,-25))
