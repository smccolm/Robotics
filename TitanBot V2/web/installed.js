import * as T from 'three';

export async function verifyBinary(buffer,hash,name){
  const digest=await crypto.subtle.digest('SHA-256',buffer);
  if(Array.from(new Uint8Array(digest),n=>n.toString(16).padStart(2,'0')).join('')!==hash)
    throw Error(name+' geometry does not match its manifest.');
}

export function unpack(buffer,[count,size,lo,step,off,idx,face],normalOffset){
  const geo=new T.BufferGeometry();
  const p=new Float32Array(count*3),q=new Uint16Array(buffer,off,p.length);
  for(let i=0;i<p.length;i++)p[i]=lo[i%3]+step[i%3]*q[i];
  geo.setAttribute('position',new T.BufferAttribute(p,3));
  geo.setIndex(new T.BufferAttribute(new (count<65536?Uint16Array:Uint32Array)(buffer,idx,size),1));
  if(face<size){
    geo.addGroup(0,face,0);
    geo.addGroup(face,size-face,1);
  }
  if(normalOffset!==undefined){
    geo.setAttribute('normal',new T.BufferAttribute(new Int16Array(buffer,normalOffset,count*3),3,true));
  }else geo.computeVertexNormals();
  return geo;
}

// One decode per handed part, shared between the assembly, the moving
// chassis and the independent inspector. Never bake motion into a mesh.
let wheels;
async function loadWheels(){
  const [manifest,mesh]=await Promise.all([fetch('/compact-wheels.json'),fetch('/compact/wheels.bin')]);
  if(!manifest.ok||!mesh.ok)throw Error('Wheel assets are missing.');
  const [info,buffer]=await Promise.all([manifest.json(),mesh.arrayBuffer()]);
  await verifyBinary(buffer,info.sha256,'Wheel');
  const cache=new Map();
  function load(key){
    if(!cache.has(key))cache.set(key,unpack(buffer,info.geometry[key],info.normals?.[key]));
    return cache.get(key);
  }
  return {info,load};
}
export function wheelAssets(){return wheels??=loadWheels()}
