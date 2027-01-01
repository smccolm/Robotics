"""Blender -b -t 10 --python render.py -- [preview|final]. One installed scene for every lens."""
from pathlib import Path
import bpy,bmesh,json,sys,math
import numpy as np
from mathutils import Vector, Matrix
root=Path(__file__).resolve().parent
out=root/'build'
scene=json.loads((out/'scene.json').read_bytes())
raw=np.fromfile(out/'geometry.bin',dtype='<f4')
draft='final' not in sys.argv
bpy.ops.wm.read_factory_settings(use_empty=True)
s=bpy.context.scene
s.render.engine='CYCLES'
prefs=bpy.context.preferences.addons['cycles'].preferences
for backend in ('OPTIX','CUDA','METAL','HIP'):
    try:
        prefs.compute_device_type=backend
        prefs.refresh_devices()
        if any(d.type==backend for d in prefs.devices):
            for d in prefs.devices:d.use=d.type==backend
            s.cycles.device='GPU'
            break
    except Exception:pass
s.render.resolution_x,s.render.resolution_y=(1080,720) if draft else (2400,1600)
s.render.resolution_percentage=100
s.cycles.samples=10 if draft else 48
s.cycles.adaptive_threshold=.04 if draft else .014
s.cycles.max_bounces=7
s.cycles.use_denoising=True
s.cycles.sample_clamp_indirect=3
s.view_settings.view_transform='AgX'
s.view_settings.look='AgX - Medium High Contrast'
s.render.image_settings.file_format='PNG'
s.world=bpy.data.worlds.new('Northlight')
s.world.color=(.42,.49,.59)
def mat(k,c,m,r):
    a=bpy.data.materials.new(k);a.use_nodes=True
    nodes=a.node_tree.nodes;link=a.node_tree.links.new
    p=nodes.get('Principled BSDF')
    p.inputs['Base Color'].default_value=[(v/255.)**2.2 for v in bytes.fromhex(c)]+[1]
    p.inputs['Metallic'].default_value=m
    p.inputs['Roughness'].default_value=r
    if k in ('rubber','case','onyx','steel','mask','brass','zinc'):
        noise=nodes.new('ShaderNodeTexNoise')
        noise.inputs['Scale'].default_value=14 if k=='rubber' else 25
        tex=nodes.new('ShaderNodeTexCoord')
        link(tex.outputs['Object'],noise.inputs['Vector'])
        bump=nodes.new('ShaderNodeBump')
        bump.inputs['Strength'].default_value=.22 if k in ('rubber','onyx') else .095
        bump.inputs['Distance'].default_value=.024
        link(noise.outputs['Fac'],bump.inputs['Height'])
        link(bump.outputs[0],p.inputs['Normal'])
    return a
mats={k:mat(k,*v) for k,v in scene['palette'].items()}
cache={};objects=[]
for part in scene['parts']:
    key=part['mesh'];k=part['mat']
    if (key,k) not in cache:
        offset,size=scene['meshes'][key][:2]
        v=raw[offset//4:offset//4+size].reshape((-1,3))
        verts,ix=np.unique(np.round(v,5),axis=0,return_inverse=True)
        data=bpy.data.meshes.new(key)
        data.from_pydata(verts.tolist(),[],ix.reshape((-1,3)).tolist())
        data.validate()
        bm=bmesh.new();bm.from_mesh(data)
        for e in bm.edges:e.smooth=e.is_manifold and e.calc_face_angle(1.1)<.67
        for f in bm.faces:f.smooth=True
        bm.to_mesh(data);bm.free()
        data.materials.append(mats[k]);data.update()
        cache[key,k]=data
    obj=bpy.data.objects.new(part['name'],cache[key,k])
    s.collection.objects.link(obj)
    obj.matrix_world=Matrix(np.array(part['rot']).reshape(3,3)).to_4x4()
    obj.location=part['p']
    objects.append((part,obj))
bpy.ops.mesh.primitive_plane_add(size=10000,location=(0,0,-.028))
floor=bpy.context.object
floor.data.materials.append(mat('paper','485361',0,.64))
def aim(obj,pos,target):
    obj.location=pos
    obj.rotation_euler=(Vector(target)-Vector(pos)).to_track_quat('-Z','Y').to_euler()
def light(name,power,pos,u,v,tint):
    l=bpy.data.lights.new(name,'AREA');l.energy=power;l.shape='RECTANGLE';l.size=u;l.size_y=v;l.color=tint
    o=bpy.data.objects.new(name,l);s.collection.objects.link(o);aim(o,pos,(0,0,27))
light('Key',1230000,(-120,-155,295),310,180,(1,.95,.90))
light('Edge',1170000,(85,141,193),250,52,(.81,.91,1))
light('Strip',580000,(218,-136,64),112,180,(.88,.92,1))
light('Left',360000,(-198,8,99),45,180,(1,.91,.75))
bpy.ops.object.camera_add()
camera=s.camera=bpy.context.object
camera.data.type='PERSP';camera.data.lens=60;camera.data.clip_end=5000
views={'hero':((310,-310,262),(0,0,48)),'wheel':((148,-204,83),(51,-74,24)),
       'deck':((-33,-69,244),(0,0,65)),'bay':((-177,-111,-351),(0,0,20)),
       'loom':((-145,-205,98),(0,0,43)),
       'controller':((6,-36,245),(0,0,67)),
       'logic':((-6,33,183),(-6,15,77)),
       'sense':((241,-66,148),(58,0,96)),
       'pack':((48,-212,53),(0,-42,24)),
       'mount':((111,-75,107),(53,-34,30)),
       'servo':((50,-29,109),(27,-3.25,68))}
for key,(eye,target) in views.items():
    if draft and key not in ('controller','logic','sense','servo','loom','hero','pack','mount','bay'):continue
    aim(camera,eye,target)
    floor.hide_render=key=='bay'
    if key=='bay':light('Below',1750000,(-195,-150,-295),280,210,(1,.96,.88))
    if 'Below' in bpy.data.objects:bpy.data.objects['Below'].hide_render=key!='bay'
    for p,obj in objects:
        obj.hide_render=(key=='controller' and p['node'] not in ('card','boardScrew')
            or key=='logic' and p['node']!='pico'
            )
    s.render.filepath=str((root/'.cache' if draft else out)/(key+'.png'))
    bpy.ops.render.render(write_still=True)

if not draft:
    import hashlib
    sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
    (out/'render-source.json').write_text(json.dumps(dict(scene=sha(out/'scene.json'),renderer=sha(Path(__file__))))+'\n',newline='\n')
