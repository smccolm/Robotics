import * as T from 'three';

// HDR strip lighting. The reflection cards remain outside the visible scene.
export function softboxes(scene){
  const w=256,h=128,data=new Float32Array(w*h*4);
  for(let j=0;j<h;j++)for(let i=0;i<w;i++){
    const u=i/w,v=j/h;
    let glow=.12+.18*v;
    for(const [x,y,dx,dy,power] of [[.18,.68,.035,.19,6],[.56,.7,.17,.042,5],[.84,.49,.025,.23,4],[.43,.28,.095,.017,2.7]]){
      glow+=power*Math.exp(-(((u-x)/dx)**12+((v-y)/dy)**12));
    }
    data.set([glow*.92,glow,glow*1.09,1],4*(j*w+i));
  }
  const env=new T.DataTexture(data,w,h,T.RGBAFormat,T.FloatType);
  env.mapping=T.EquirectangularReflectionMapping;
  env.needsUpdate=true;
  scene.environment=env;
  scene.environmentIntensity=.68;
}

// Soft contact under the rigid body. The coordinates follow the physics pose.
export function contact(radiusX,radiusY,opacity){
  const c=document.createElement('canvas');c.width=c.height=128;
  const ctx=c.getContext('2d'),fade=ctx.createRadialGradient(64,64,1,64,64,64);
  fade.addColorStop(0,'rgba(0,0,0,1)');fade.addColorStop(.6,'rgba(0,0,0,.59)');fade.addColorStop(1,'rgba(0,0,0,0)');
  ctx.fillStyle=fade;ctx.fillRect(0,0,128,128);
  const mat=new T.MeshBasicMaterial({map:new T.CanvasTexture(c),transparent:true,opacity,depthWrite:false});
  return new T.Mesh(new T.PlaneGeometry(2*radiusX,2*radiusY),mat);
}
