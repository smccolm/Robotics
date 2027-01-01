"""Seal and validate the published E1 assets before serving."""
from design import *
import numpy as np
import sys

def normals(scene):
    raw=np.fromfile(OUT/'geometry.bin',dtype='<f4')
    lighting=np.zeros(len(raw),np.int8)
    for offset,n,*_ in scene['meshes'].values():
        start=offset//4
        triangles=raw[start:start+n].reshape(-1,3,3)
        face=np.cross(triangles[:,1]-triangles[:,0],triangles[:,2]-triangles[:,0])
        normalize=lambda q:q/np.maximum(1e-15,np.linalg.norm(q,axis=1,keepdims=True))
        ns=normalize(face).repeat(3,axis=0)
        pts=triangles.reshape(-1,3)
        # Split the smoothing groups at edges above 38 degrees.
        ix=np.unique(np.round(pts,4),axis=0,return_inverse=True)[1].ravel()
        order=np.argsort(ix);sorted_ix=ix[order]
        smooth=ns.copy()
        for k in range(1,50):
            mask=sorted_ix[k:]==sorted_ix[:-k]
            if not mask.any():break
            i=order[k:][mask];j=order[:-k][mask]
            keep=(ns[i]*ns[j]).sum(1)>.788
            smooth[i[keep]]+=ns[j[keep]]
            smooth[j[keep]]+=ns[i[keep]]
        lighting[start:start+n]=np.rint(normalize(smooth).ravel()*127).astype(np.int8)
    lighting.tofile(OUT/'normals.bin')

def seal():
    scene=json.loads((OUT/'scene.json').read_bytes())
    verification=json.loads((OUT/'verification.json').read_bytes())
    for file,h in verification['inputs'].items():
        assert digest(ROOT/file)==h,'Rerun verify.py for '+file
    for k,h in scene['declarations'].items():
        assert digest((CAD if (CAD/k).exists() else ROOT)/k)==h,k
    assert scene['geometry']==digest(OUT/'geometry.bin')
    assert scene['budget']['landed']<1000
    assert not scene['wires']['pairs']
    assert not json.loads((OUT/'clearance.json').read_bytes())['close']
    assert len(json.loads((OUT/'trials.json').read_bytes()))==8
    for name in ('hero','deck','wheel','loom','bay','controller','logic','sense','servo','pack','mount'):
        assert (OUT/(name+'.png')).is_file()
    assert (OUT/'render-source.json').exists()
    assert json.loads((OUT/'render-source.json').read_bytes())==dict(scene=digest(OUT/'scene.json'),renderer=digest(ROOT/'render.py'))
    files={p.relative_to(ROOT).as_posix():digest(p) for folder in [ROOT,OUT,CAD,ROOT/'web',ROOT/'firmware']
           for p in sorted(folder.iterdir()) if p.is_file() and p.name not in ('.gitignore','release.json','README.md') and p.suffix!='.md'}
    revision=hashlib.sha256(json.dumps(files,sort_keys=True).encode()).hexdigest()[:12]
    save(OUT/'release.json',dict(id=revision,files=files))
    print(revision,len(files),'files')
if __name__=='__main__':
    if '--normals' in sys.argv:normals(json.loads((OUT/'scene.json').read_bytes()))
    else:seal()
