import * as T from 'three';

// A tube alone is open at both ends. Reuse its two rim positions, but
// duplicate the normals so each insulation cut has a sharp flat face.
export function insulated(path,segments,radius,sides=16){
  const tube=new T.TubeGeometry(path,segments,radius,sides,false);
  const index=Array.from(tube.index.array);
  const {position,normal,uv}=tube.attributes;
  const xyz=Array.from(position.array),normals=Array.from(normal.array),tex=Array.from(uv.array);
  for(const tip of [0,1]){
    const start=xyz.length/3;
    const axis=tube.tangents[segments*tip].clone().multiplyScalar(tip?1:-1);
    for(let j=0;j<sides;j++){
      const p=segments*tip*(sides+1)+j;
      xyz.push(position.getX(p),position.getY(p),position.getZ(p));
      normals.push(axis.x,axis.y,axis.z);
      tex.push(tip,j/sides);
      if(j>1)index.push(start,start+j-1+tip,start+j-tip);
    }
  }
  tube.setAttribute('position',new T.Float32BufferAttribute(xyz,3));
  tube.setAttribute('normal',new T.Float32BufferAttribute(normals,3));
  tube.setAttribute('uv',new T.Float32BufferAttribute(tex,2));
  tube.setIndex(index);
  return tube;
}
