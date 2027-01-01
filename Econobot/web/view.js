import * as T from 'three'
import {OrbitControls} from '/OrbitControls.js'
import {RoomEnvironment} from '/RoomEnvironment.js'
const V=(...a)=>new T.Vector3(...a)
const X=V(1,0,0),Y=V(0,1,0),Z=V(0,0,1)
export async function create(el,d){
 const cfg=d.config,renderer=new T.WebGLRenderer({alpha:true,antialias:true})
 renderer.setPixelRatio(Math.min(devicePixelRatio,1.8))
 renderer.outputColorSpace=T.SRGBColorSpace
 renderer.toneMapping=T.ACESFilmicToneMapping
 renderer.toneMappingExposure=1.06
 renderer.localClippingEnabled=true
 renderer.shadowMap.enabled=true
 renderer.shadowMap.type=T.PCFSoftShadowMap
 const scene=new T.Scene(),camera=new T.PerspectiveCamera(33,1,.3,12000)
 camera.up.set(0,0,1)
 el.append(renderer.domElement)
 const ctl=new OrbitControls(camera,renderer.domElement)
 ctl.maxDistance=3500;ctl.minDistance=3;ctl.zoomToCursor=true
 function size(){
   const w=el.clientWidth,h=el.clientHeight
   if(!w||!h)return
   renderer.setSize(w,h);camera.aspect=w/h;camera.updateProjectionMatrix();dirty=true
 }
 let dirty=true
 new ResizeObserver(size).observe(el);size()
 ctl.addEventListener('change',()=>dirty=true)
 const env=new T.PMREMGenerator(renderer)
 scene.environment=env.fromScene(new RoomEnvironment(),.035).texture
 scene.environmentIntensity=.94;env.dispose()
 const key=new T.DirectionalLight(0xfff3df,2.3)
 key.position.set(180,-240,500);key.castShadow=true
 key.shadow.mapSize.set(2048,2048);key.shadow.normalBias=.16
 Object.assign(key.shadow.camera,{left:-158,right:158,bottom:-158,top:158,near:2,far:1300})
 const fill=new T.DirectionalLight(0xd1e9ff,1.5);fill.position.set(-100,200,75)
 const robot=new T.Group();scene.add(robot,key,key.target,fill)
 const floor=new T.Mesh(new T.PlaneGeometry(4200,4200),new T.ShadowMaterial({opacity:.35}))
 floor.receiveShadow=true;floor.position.z=-.08;scene.add(floor)
 const grid=new T.GridHelper(3000,60,0x78adbb,0x617987);grid.rotation.x=Math.PI/2
 grid.material.opacity=.3;grid.material.transparent=true;scene.add(grid)
 const line=(coords,color)=>{
   const l=new T.Line(new T.BufferGeometry().setFromPoints(coords.map(([x,y])=>V(x*1000,y*1000,.2))),
     new T.LineBasicMaterial({color}))
   scene.add(l);return l
 }
 const course=line(d.route,0x77f7da)
 // Reference markers outside the test track, in millimetres.
 const track=new T.Group();scene.add(track)
 function marker(size,xyz,color){
    const item=new T.Mesh(new T.BoxGeometry(...size),new T.MeshStandardMaterial({color,roughness:.64}))
    item.position.set(...xyz);track.add(item)
 }
 for(const x of [-360,0,360,720,1080])for(const y of [-320,220,760]){
    if(y===220 && x!==-360 && x!==1080)continue
    marker([48,48,15],[x,y,7.5],0x1a2433)
    for(let i=0;i<5;i++)marker([25,25,35],[x,y,32.5+i*35],i%2?0xf8faf0:(x>0?0xf77943:0x1fcbb7))
 }
 const eye=new T.PerspectiveCamera(40,1,.35,5000)
 eye.up.copy(Z)
 function viewpoint(){
    eye.aspect=camera.aspect
    eye.fov=2*Math.atan(Math.tan(Math.PI/6)/Math.sqrt(1+eye.aspect**2))*180/Math.PI
    eye.updateProjectionMatrix()
    eye.position.copy(robot.localToWorld(V(71.4,0,112)))
    eye.lookAt(robot.localToWorld(V(1071.4,0,112)))
 }

 const [buffer,lighting]=await Promise.all(['geometry.bin','normals.bin'].map(k=>fetch('/build/'+k).then(r=>r.arrayBuffer())))
 if(crypto.subtle){
   const hash=Array.from(new Uint8Array(await crypto.subtle.digest('SHA-256',buffer)),b=>b.toString(16).padStart(2,'0')).join('')
   if(hash!==d.geometry)throw Error('Geometry mismatch · restart the local server')
 }
 const meshes={},materials={},batches={},act=[]
 for(const [key,[offset,n]] of Object.entries(d.meshes)){
   const m=new T.BufferGeometry()
   m.setAttribute('position',new T.BufferAttribute(new Float32Array(buffer,offset,n),3))
   m.setAttribute('normal',new T.BufferAttribute(new Int8Array(lighting,offset/4,n),3,true))
   meshes[key]=m
 }
 const plane=new T.Plane(V(0,-1,0),0)
 const centers={}
 for(const [s,a,b] of d.stations)centers[s]=V(a*cfg.axle,b*cfg.track,cfg.radius)
 const wireKeys=new Set(d.leads.map(w=>w.id))
 for(const part of d.parts){
   const {mesh,mat,group,node,station}=part
   const index=[mesh,mat,node,station,part.roller,part.circuit].join('/')
   ;(batches[index]??=[]).push(part)
 }
 for(const parts of Object.values(batches)){
   const {mesh,mat,group,node,station,roller}=parts[0]
   const [color,metalness,roughness]=d.palette[mat]
   const material=materials[mat]??=new T.MeshStandardMaterial({color:'#'+color,metalness,roughness,side:T.DoubleSide})
   const item=new T.InstancedMesh(meshes[mesh],material,parts.length)
   const wheel=/^(wheel|hub|cap)/.test(node)
   const base=wheel?centers[station].clone():V(0,0,0)
   let roll
   parts.forEach((p,i)=>{
     const r=p.rot,pt=V(...p.p).sub(base)
     const m=new T.Matrix4().set(r[0],r[1],r[2],pt.x,r[3],r[4],r[5],pt.y,r[6],r[7],r[8],pt.z,0,0,0,1)
     item.setMatrixAt(i,m)
     if(roller!==undefined)roll=m
   })
   item.position.copy(base)
   item.castShadow=true;item.receiveShadow=true;item.frustumCulled=false
   act.push({item,material,node,group,station,base,wheel,mesh,roll,circuit:parts[0].circuit})
   robot.add(item)
 }
 const ghost=new T.MeshBasicMaterial({color:0xa9c7db,transparent:true,opacity:.06,depthWrite:false})
 const highlight=new T.MeshStandardMaterial({color:0x66ffdc,emissive:0x108974})
 let mode='',preset='Build',following=false,pov=false
 function fit(name){
   preset=name;size()
   const p=centers.FL
   let [aim,delta]=({
      Build:[[0,0,51],[242,-260,176]],Wheel:[p.toArray(),[48,100,42]],Drive:[[270,210,0],[755,-908,943]],
      Electronics:[[0,0,66],[14,-59,120]],Carrier:[[0,0,64],[6,-20,132]],
      Logic:[[-6.85,15.3,77],[3,-16,80]],Pins:[[28.25,-3.25,66],[22,-20,43]],
      Sense:[[54,0,90],[112,-45,44]],Pack:[[0,-42,23],[23,-115,25]],Mount:[[53,-37,31],[30,-36,82]],Fuse:[[-38,-13.78,40],[-48,-12,11]],
      Header:[[0,11,57],[0,-58,-54]],Motor:[[53,24,26],[40,-33,34]],
      Board:[[0,0,66],[24,-78,146]],Loom:[[0,0,39],[-126,-194,57]],
      Battery:[[0,0,15],[130,-140,-246]],Hatch:[[0,-62,26],[139,-173,-131]],Front:[[0,0,35],[328,0,78]],Service:[[0,0,30],[381,-272,232]]
   })[name]
   ctl.target.set(...aim)
   if(following)ctl.target.add(robot.position)
   camera.position.copy(ctl.target).add(V(...delta).multiplyScalar(Math.max(1,1.28/camera.aspect)))
   ctl.update();dirty=true
 }
 function trace(s,skin=true,focus=''){
   floor.visible=mode!=='Service' && !focus
   for(const a of act){
      const lead=wireKeys.has(a.mesh)||a.circuit
      const target=a.mesh===s||a.circuit===s
      const show=focus==='Logic'?a.node==='pico':
         ['Header','Carrier'].includes(focus)?a.node==='card'||a.node==='boardScrew':
         focus==='Sense'?true:
         focus==='Fuse'?a.circuit==='B1'||['B1','B2'].includes(a.mesh)||a.node==='fixed'||a.group==='power':true
      a.item.visible=!!show&&(skin||a.node!=='sleeve')
      a.item.material=s==='all'?a.material:s==='allLeads'?(lead?a.material:ghost):target?highlight:ghost
      a.item.castShadow=a.item.material!==ghost
   }
   dirty=true
 }
 function frameWire(s){
   const a=act.find(a=>a.mesh===s)
   if(!a)return
   const box=new T.Box3().setFromObject(a.item),v=box.getSize(V()).length()
   box.getCenter(ctl.target)
   camera.position.copy(ctl.target).add(V(.45,-1,.68).multiplyScalar(Math.max(56,v*1.62)*Math.max(1,1/camera.aspect)))
   ctl.update();dirty=true
 }
 function motion(v,type='Wheel'){
   const frame=d.motion[Math.round(v*1000)]
   for(const a of act){
      const {item,node,base,station}=a
      item.position.copy(base);item.rotation.set(0,0,0)
      if(type==='Wheel' && a.wheel){
        const side=Math.sign(base.y)
        if(node.startsWith('cap')){
           item.rotation.y=side*frame.turn4*2*Math.PI
           item.position.y+=side*frame.cap
        }
        if(node.startsWith('wheel'))item.position.y+=side*frame.wheel
      }else if(type==='Door'){
        if(node==='door'){
           const a=frame.gate*Math.PI/180
           item.rotation.z=a
           item.position.set(23.15,-49.9,0).sub(V(23.15,-49.9,0).applyAxisAngle(V(0,0,1),a))
        }
        if(node==='tray')item.position.y=-frame.pack
      }
   }
   dirty=true
 }
 function update(s){
   if(mode!=='Drive')return
   const [x,y,yaw]=s.pose
   const prev=robot.position.clone()
   robot.position.set(1000*x,1000*y,0);robot.rotation.z=yaw
   if(following){
      const diff=robot.position.clone().sub(prev)
      ctl.target.add(diff);camera.position.add(diff)
   }
   key.position.set(180+1000*x,-240+1000*y,500);key.target.position.copy(robot.position)
   for(const a of act)if(a.wheel){
      const i=d.stations.findIndex(v=>v[0]===a.station)
      a.item.rotation.y=s.angles[i]
   }
   dirty=true
 }
 function slice(z){renderer.clippingPlanes=z===null?[]:[plane];plane.constant=z||0;dirty=true}
 function enter(m){
   mode=m;following=false;pov=false;ctl.enabled=true;track.visible=m==='Drive'
   robot.position.set(0,0,0);robot.rotation.z=0
   key.position.set(180,-240,500);key.target.position.set(0,0,0)
   floor.visible=!['Battery','Service'].includes(m)
   grid.visible=course.visible=m==='Drive'
   slice(null);trace('all');motion(0,'Door');fit(m)
 }
 function animate(){
    if(dirty && el.offsetWidth && !el.hidden){if(pov)viewpoint();renderer.render(scene,pov?eye:camera);dirty=false}
    requestAnimationFrame(animate)
 }
 enter('Build');animate()
 return {fit,enter,slice,trace,frameWire,motion,update,follow:i=>{following=i===1;pov=i===2;ctl.enabled=!pov;fit(following?'Build':'Drive')},reset:()=>fit(preset)}
}
