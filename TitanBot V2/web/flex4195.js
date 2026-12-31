import * as T from 'three';

// One ring per tested centreline sample, including short exit segments.
// Parallel transport keeps the jacket round through a change of curvature.
export function flexible(w){
  const pts=w.insulation||w.jacket||w.outer||w.points;
  const n=pts.length,sides=32,geo=new T.BufferGeometry(),faces=[];
  const points=pts.map(p=>new T.Vector3(...p));
  const xyz=new T.BufferAttribute(new Float32Array((n+2)*sides*3),3).setUsage(T.DynamicDrawUsage);
  const normals=new T.BufferAttribute(new Float32Array(xyz.array.length),3).setUsage(T.DynamicDrawUsage);
  const circle=Array.from({length:sides},(_,i)=>{
    const theta=i*2*Math.PI/sides;
    return [Math.cos(theta),Math.sin(theta)];
  });
  for(let i=0;i<n-1;i++)for(let j=0;j<sides;j++){
    const a=i*sides+j,b=i*sides+(j+1)%sides;
    faces.push(a,b,a+sides,b,b+sides,a+sides);
  }
  for(let j=1;j<sides-1;j++){
    const a=n*sides,b=a+sides;
    faces.push(a,a+j+1,a+j,b,b+j,b+j+1);
  }
  geo.setIndex(faces);geo.setAttribute('position',xyz);geo.setAttribute('normal',normals);
  const axis=new T.Vector3(),u=new T.Vector3(),v=new T.Vector3(),vec=new T.Vector3();
  let last;
  function update(data,a,b,t){
    const key=a+'-'+b+'-'+t;
    if(key===last)return geo;
    last=key;
    for(let i=0;i<n;i++)points[i].fromArray(data,a+i*3).lerp(vec.fromArray(data,b+i*3),t);
    for(let i=0;i<n;i++){
      axis.subVectors(points[Math.min(n-1,i+1)],points[Math.max(0,i-1)]).normalize();
      if(!i||Math.abs(u.dot(axis))>.9999)
        u.set(Math.abs(axis.z)>.9?1:0,0,Math.abs(axis.z)>.9?0:1);
      v.crossVectors(axis,u).normalize();u.crossVectors(v,axis).normalize();
      for(let j=0;j<sides;j++){
        const k=i*sides+j,[c,s]=circle[j];
        vec.copy(u).multiplyScalar(c).addScaledVector(v,s);
        normals.setXYZ(k,vec.x,vec.y,vec.z);
        vec.multiplyScalar(w.r).add(points[i]);
        xyz.setXYZ(k,vec.x,vec.y,vec.z);
        if(i===0||i===n-1){
          const end=(n+(i?1:0))*sides+j,sign=i?1:-1;
          xyz.copyAt(end,xyz,k);
          normals.setXYZ(end,sign*axis.x,sign*axis.y,sign*axis.z);
        }
      }
    }
    xyz.needsUpdate=normals.needsUpdate=true;
    geo.boundingBox=null;geo.computeBoundingSphere();
    return geo;
  }
  return {update};
}
