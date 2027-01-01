"""Create the offline Three.js viewer. Only this directory receives outputs."""
import base64
import gzip
import json
import sys

import numpy as np
from chassis import HERE, AXLE, HALF_TRACK, Z, THICK, TOP, UNDER, FRONT, REAR, WAIST, plate, validate, g, cover


def smooth(tris):
    # Angle-weighted normals so long planar facets don't distort the fillets.
    u = np.roll(tris,-1,axis=1)-tris
    v = np.roll(tris,1,axis=1)-tris
    cross = np.cross(u,v)
    size = np.linalg.norm(cross,axis=2)
    face = cross / np.maximum(size[:,:,None],1e-20)
    weight = np.arctan2(size,(u*v).sum(2))
    groups = np.unique(tris.reshape((-1,3)).round(5),axis=0,return_inverse=True)[1].ravel()
    f = face.reshape((-1,3))
    weighted = f * weight.reshape(-1,1)
    normal = weighted.copy()
    order = np.argsort(groups)
    for i in range(1,128):
        l,r = order[i:], order[:-i]
        same = groups[l]==groups[r]
        if not same.any():
            break
        l,r = l[same],r[same]
        match = (f[l]*f[r]).sum(1)>.80
        normal[l[match]] += weighted[r[match]]
        normal[r[match]] += weighted[l[match]]
    return np.rint(127*normal/np.maximum(np.linalg.norm(normal,axis=1,keepdims=True),1e-12)).astype('i1')


def serialize(data, verts, normals):
    # Keep vertices with different face normals distinct, even at the same location.
    buf = bytearray()
    data['buffers'] = {}
    for name, v in verts.items():
        n = normals[name] if name in normals else smooth(v.reshape(-1,3,3).astype(float))
        if name == 'plate':
            # Keep the large planar faces exact up to the tangent of the edge round.
            n[v[:,2]==v[:,2].max()] = (0,0,127)
            n[v[:,2]==v[:,2].min()] = (0,0,-127)
        rows = np.column_stack((v, n)).astype('<f4')
        unique, index = np.unique(rows,axis=0,return_inverse=True)
        data['buffers'][name] = [len(buf),len(unique),index.size]
        buf.extend(unique[:,:3].tobytes())
        buf.extend(index.astype('<u4').tobytes())
        buf.extend(unique[:,3:].astype('i1').tobytes())
        buf.extend(bytes((-len(buf))%4))
    return bytes(buf)


def measure(parts, vertices, stock, case):
    """Bound each rotating part by a full cylinder. Independent of wheel phase."""
    by_station = {}
    for station,a,b in g.STATIONS:
        meshes = {}
        for p in parts:
            if p.get('station') != station:
                continue
            v = vertices[p['mesh']] @ np.array(p['rot']).reshape(3,3).T + p['p']
            v -= [a*AXLE,0,Z]
            v[:,1] *= b
            meshes[p['mesh']] = v
        wheel = np.vstack([v for k,v in meshes.items() if k.startswith('14209')])
        assert len([k for k in meshes if k.startswith('14209')])==36
        rollers = [p for p in parts if p.get('station')==station and 'roller' in p]
        assert sorted(p['roller'] for p in rollers)==list(range(8))
        for p in rollers:
            axis = np.reshape(p['rot'],(3,3))[:,2]
            x,_,z = np.array(p['p'])-[a*AXLE,b*HALF_TRACK,Z]
            angle = np.arctan2(x,-z)
            ratio = axis[1]/(axis[0]*np.cos(angle)+axis[2]*np.sin(angle))
            assert abs(ratio+a*b)<1e-4, 'incorrect wheel hand'
        radius = np.linalg.norm(wheel[:,[0,2]],axis=1).max()
        inside = wheel[:,1].min()
        def sweep(y0,y1,r):
            return g.cq.Solid.makeCylinder(float(r),float(y1-y0),(a*AXLE,b*y0,Z),(0,b,0))
        wheel_sweep = sweep(inside,wheel[:,1].max(),radius)
        outside = max(v[:,1].max() for v in meshes.values())
        assert outside < WAIST
        hub = meshes['18076']
        start = hub[:,1].min()
        hub_sweep = sweep(start,hub[:,1].max(),np.linalg.norm(hub[:,[0,2]],axis=1).max())
        shaft = meshes['5138steel']
        flat = shaft[shaft[:,1]>start]
        grub = meshes['grub']
        assert abs(flat[:,2].max()-grub[:,2].min()) < 1e-5
        assert grub[:,1].min()>start and grub[:,1].max()<flat[:,1].max()
        assert abs(flat[:,1].max()-start-7)<1e-4
        metal = np.vstack([meshes['5138'+k] for k in ('brass','zinc')])
        shell = case.rotate((0,0,0),(0,0,1),180 if b<0 else 0).translate((a*AXLE,0,TOP))
        checks = dict(shaftDepth=flat[:,1].max()-start, wheelPlate=stock.distance(wheel_sweep),
                      motorPlate=metal[:,2].min()+Z-TOP,
                      wheelHousing=shell.distance(wheel_sweep),hubHousing=shell.distance(hub_sweep),
                      edgeInset=WAIST-outside,
                      hubPlate=stock.distance(hub_sweep),radius=radius)
        assert abs(checks['motorPlate'])<1e-5, (station,checks)
        assert min(v for k,v in checks.items() if k!='motorPlate')>.95, (station,checks)
        by_station[station] = {k:round(float(v),4) for k,v in checks.items()}
    return by_station


def mounts(parts,vertices,case):
    # One print and one hardware set shared by the four complete installations.
    for name,solid in [('housing',case),('bolt',cover.bolt()),('nut',cover.nut())]:
        tol,angle = {'housing':(.008,.11),'nut':(.002,.09),'bolt':(.004,.17)}[name]
        vertices[name] = g.tri(solid,tol,angle).reshape(-1,3).astype('<f4')
    for station,a,b in g.STATIONS:
        def add(key,tag,mat,p,rot=g.I):
            parts.append(dict(name=station+' '+key,mesh=key,mat=mat,p=p,
                              rot=rot.flatten().tolist(),node=tag+station,station=station))
        add('housing','mount','resin',[a*AXLE,0,TOP],g.rot('z',180 if b<0 else 0))
        for x,y in cover.BOLTS:
            xy=[a*AXLE+b*x,b*y]
            add('bolt','bolt','steel',xy+[UNDER])
            add('nut','nut','zinc',xy+[TOP+cover.NUT_Z])


def verify_print(path,case):
    # Check the actual STL, including edge direction after welding coordinates.
    faces = np.frombuffer(path.read_bytes(),dtype=[('normal','3f4'),('v','(3,3)f4'),('attr','u2')],offset=84)
    v,index = np.unique(faces['v'].reshape(-1,3),axis=0,return_inverse=True)
    t = index.reshape(-1,3)
    edges = np.vstack((t[:,[0,1]],t[:,[1,2]],t[:,[2,0]]))
    assert not (edges[:,0]==edges[:,1]).any()
    _,counts = np.unique(np.sort(edges,axis=1),axis=0,return_counts=True)
    assert (counts==2).all() and len(np.unique(edges,axis=0))==len(edges)
    volume = np.einsum('ij,ij->i',v[t[:,0]],np.cross(v[t[:,1]],v[t[:,2]])).sum()/6
    assert abs(volume/case.Volume()-1)<.001
    return dict(triangles=len(t),closed=True,volumeMM3=round(float(volume),2))


def model():
    root = g.OUT
    release = json.loads((root/'release.json').read_bytes())
    for f in ('scene.json','geometry.bin','normals.bin'):
        assert g.digest(root/f) == release['files']['build/'+f], f
    source = json.loads((root/'scene.json').read_bytes())
    assert source['config'] == g.CONFIG and source['stations']==list(map(list,g.STATIONS))
    mesh_data = np.memmap(root/'geometry.bin',dtype='<f4',mode='r')
    lighting = np.memmap(root/'normals.bin',dtype='i1',mode='r')
    vertices, normals, parts = {}, {}, []
    stock,case = plate(),cover.housing()
    hardware = validate(stock,case)
    print(hardware,flush=True)
    # Scope the import to the purchased drivetrains and their thrust rings.
    for name,a,b in g.STATIONS:
        for p in source['parts']:
            if p['node'] not in ('motor'+name,'wheel'+name,'hub'+name,'cap'+name):
                continue
            key = p['mesh']
            offset,n,*_ = source['meshes'][key]
            ix = slice(offset//4,offset//4+n)
            vertices[key] = mesh_data[ix].reshape(-1,3)
            normals[key] = lighting[ix].reshape(-1,3)
            p['p'][0] += a*(AXLE-source['config']['axle'])
            if key == 'grub':
                p['p'][2] -= .01  # bring the tip to the D-flat
            parts.append(p)
    checks = measure(parts,vertices,stock,case)
    print(checks,flush=True)
    vertices['plate'] = g.tri(stock,.012,.095).reshape(-1,3).astype('<f4')
    parts.append(dict(name='6061-T6 aluminum',mesh='plate',mat='anodized',
                      p=[0,0,0],rot=g.I.flatten().tolist(),node='plate',station=None))
    for station,a,b in g.STATIONS:
        assert [sum(p['node']==kind+station for p in parts)
                for kind in ('wheel','cap','hub','motor')]==[36,4,2,6]
    mounts(parts,vertices,case)
    assert len(parts)==4*(48+1+2*4)+1
    palette = {**source['palette'],'anodized':['202832',.78,.47],
               'resin':['34424c',.07,.35],
               'rubber':['222329',.01,.63],'steel':['969fa9',.87,.29],'brass':['cc8c3e',.8,.26]}
    data = dict(parts=parts,palette=palette,source=release['id'],stations=g.STATIONS,
                axle=AXLE,track=HALF_TRACK,z=Z,length=2*AXLE+FRONT+REAR,width=2*WAIST,
                front=FRONT,rear=REAR,thickness=THICK,
                underside=UNDER,mass=round(stock.Volume()*.00273,1),checks=checks,hardware=hardware)
    g.cq.exporters.export(case,str(HERE/'housing.step'))
    g.cq.exporters.export(case,str(HERE/'housing.stl'),tolerance=.008,angularTolerance=.11)
    g.cq.exporters.export(stock,str(HERE/'baseplate.step'))
    g.cq.exporters.export(cover.nut(),str(HERE/'M3-nut.step'))
    g.cq.exporters.export(cover.bolt(),str(HERE/'M3x10-bolt.step'))
    data['print']=verify_print(HERE/'housing.stl',case)
    raw = serialize(data,vertices,normals)
    g.save(HERE/'checks.json',{k:v for k,v in data.items() if k not in ['parts','palette','buffers']})
    return gzip.compress(json.dumps(data,separators=(',',':')).encode()+b'\n'+raw,6,mtime=0)


def bundle(model_bytes):
    three = g.ROOT.parent/'Simulation/node_modules/three'
    scripts = {'three':'build/three.module.min.js','three-core':'build/three.core.min.js',
               'controls':'examples/jsm/controls/OrbitControls.js','room':'examples/jsm/environments/RoomEnvironment.js'}
    b64 = lambda v: base64.b64encode(v).decode()
    imports = {k:'data:text/javascript;base64,'+b64((three/v).read_bytes().replace(
        b'./three.core.min.js', b'three-core')) for k,v in scripts.items()}
    html = (HERE/'page.html').read_text(encoding='utf8')
    html = (html.replace('/* THREE_LICENSE */',(three/'LICENSE').read_text(encoding='utf8'))
            .replace('IMPORT_MAP',json.dumps(dict(imports=imports)))
            .replace('/* VIEWER */',(HERE/'viewer.js').read_text(encoding='utf8'))
            .replace('MODEL_BYTES',b64(model_bytes)))
    dest = HERE/'dist'
    dest.mkdir(exist_ok=True)
    (dest/'index.html').write_text(html,encoding='utf8',newline='\n')
    print('Viewer',dest/'index.html',flush=True)


if __name__ == '__main__':
    cache = g.CACHE/'preview.gz'
    if '--web-only' not in sys.argv:
        cache.write_bytes(model())
    bundle(cache.read_bytes())
