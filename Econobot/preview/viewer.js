import * as T from 'three'
import {OrbitControls} from 'controls'
import {RoomEnvironment} from 'room'

const $ = id => document.getElementById(id)
const V = (...v) => new T.Vector3(...v)
const sideNames = {FL:'Front left',FR:'Front right',RL:'Rear left',RR:'Rear right'}
const ease = (t,a,b) => T.MathUtils.smootherstep(t,a,b)

async function unpack(){
  const compressed = Uint8Array.from(atob($('model').textContent),x=>x.charCodeAt(0))
  const stream = new Blob([compressed]).stream().pipeThrough(new DecompressionStream('gzip'))
  const bytes = new Uint8Array(await new Response(stream).arrayBuffer())
  const i = bytes.indexOf(10)
  const data = JSON.parse(new TextDecoder().decode(bytes.subarray(0,i)))
  return [data, bytes.buffer.slice(i+1)]
}

function makeScene(d,bin){
  const stage = $('view')
  const renderer = new T.WebGLRenderer({antialias:true,alpha:true})
  renderer.setPixelRatio(Math.min(2,Math.max(1.35,window.devicePixelRatio)))
  renderer.toneMapping = T.ACESFilmicToneMapping
  renderer.toneMappingExposure = 1.05
  renderer.shadowMap.enabled = true
  renderer.shadowMap.type = T.PCFSoftShadowMap
  stage.appendChild(renderer.domElement)
  const scene = new T.Scene()
  const pmrem = new T.PMREMGenerator(renderer)
  const room = new RoomEnvironment()
  scene.environment = pmrem.fromScene(room,.035).texture
  scene.environmentIntensity = .67
  room.dispose()
  pmrem.dispose()
  const key = new T.DirectionalLight(0xfff5e8,2.1)
  key.castShadow = true
  key.shadow.mapSize.set(2048,2048)
  key.shadow.normalBias = .085
  key.shadow.bias = -.000045
  const fill = new T.DirectionalLight(0xd4edff,1.36)
  fill.position.set(180,180,180)
  const bounce = new T.DirectionalLight(0xdfedff,.95)
  bounce.position.set(0,-10,-140)
  scene.add(key,key.target,fill,bounce)
  const materials = {}
  const meshes = {}
  for(const [id,[offset,n,count]] of Object.entries(d.buffers)){
    const geo = new T.BufferGeometry()
    geo.setAttribute('position',new T.BufferAttribute(new Float32Array(bin,offset,n*3),3))
    geo.setIndex(new T.BufferAttribute(new Uint32Array(bin,offset+n*12,count),1))
    geo.setAttribute('normal',new T.BufferAttribute(new Int8Array(bin,offset+n*12+count*4,n*3),3,true))
    geo.computeBoundingBox()
    meshes[id] = geo
  }
  const parts = d.parts.map(p=>{
    const [hex,metalness,roughness] = d.palette[p.mat]
    const mat = materials[p.mat] ??= new T.MeshStandardMaterial({
      color:'#'+hex,metalness,roughness,side:T.DoubleSide
    })
    const obj = new T.Mesh(meshes[p.mesh],mat)
    const r = p.rot
    obj.setRotationFromMatrix(new T.Matrix4().set(r[0],r[1],r[2],0,r[3],r[4],r[5],0,r[6],r[7],r[8],0,0,0,0,1))
    obj.position.set(...p.p)
    obj.castShadow = obj.receiveShadow = true
    obj.name = p.name
    scene.add(obj)
    return {p,obj,q:obj.quaternion.clone()}
  })
  const stations = Object.fromEntries(d.stations.map(([name,a,b])=>[name,V(a*d.axle,b*d.track,d.z)]))
  // Project the actual underside onto the ground. Diffuse the shadow of the
  // elevated plate more than the contact patches of the rollers.
  function contactShadow(){
    const size=d.length+108, res=1024
    const eye=new T.OrthographicCamera(-size/2,size/2,size/2,-size/2,1,61)
    eye.position.z=-1
    eye.up.set(0,-1,0)
    eye.lookAt(0,0,0)
    const rt=new T.WebGLRenderTarget(res,res)
    const depth=new T.ShaderMaterial({
      vertexShader:`varying float z;
        void main(){vec4 p=modelMatrix*vec4(position,1.);z=p.z;
        gl_Position=projectionMatrix*viewMatrix*p;}`,
      fragmentShader:`varying float z;
        void main(){gl_FragColor=vec4(0.,0.,0.,exp(-max(z,0.)/19.));}`
    })
    const pixels=new Uint8Array(res*res*4)
    scene.overrideMaterial=depth
    renderer.shadowMap.enabled=false
    renderer.setRenderTarget(rt)
    renderer.render(scene,eye)
    renderer.readRenderTargetPixels(rt,0,0,res,res,pixels)
    renderer.setRenderTarget(null)
    renderer.shadowMap.enabled=true
    scene.overrideMaterial=null
    depth.dispose()
    rt.dispose()
    const mask=document.createElement('canvas'),blur=document.createElement('canvas')
    for(const c of [mask,blur])c.width=c.height=res
    const ctx=mask.getContext('2d'),output=blur.getContext('2d')
    const alpha=new Uint8ClampedArray(pixels.buffer)
    ctx.putImageData(new ImageData(alpha,res,res),0,0)
    output.filter='blur(22px)'
    output.globalAlpha=.62
    output.drawImage(mask,0,0)
    for(let i=3;i<alpha.length;i+=4)alpha[i]=Math.max(0,alpha[i]-178)*3
    ctx.putImageData(new ImageData(alpha,res,res),0,0)
    output.filter='blur(4px)'
    output.globalAlpha=.6
    output.drawImage(mask,0,0)
    const material=new T.MeshBasicMaterial({map:new T.CanvasTexture(blur),transparent:true,depthWrite:false})
    const shadow=new T.Mesh(new T.PlaneGeometry(size,size),material)
    shadow.position.z=-.04
    scene.add(shadow)
    return shadow
  }
  const floor=contactShadow()
  let view='assembly', station='FR', angle='installed', camera, controls, dirty=true
  let width=0,height=0,t=0,drag=null
  const spreads={unit:0,mount:0,threads:100}
  const thread=d.hardware.thread
  const mountPart=p=>/^(mount|nut|bolt)/.test(p.node)
  const minimum = name => Math.min(...Object.values(d.checks).map(c=>c[name]))
  const inUnit = () => view==='unit'
  const inMount = () => view==='mount'
  const inThreads = () => inMount() && angle==='threads'
  const currentView = () => inThreads()?'threads':view
  const focusNut = () => parts.find(({p})=>p.mesh==='nut' && p.station===station)
  const selected = () => stations[station]
  const out = () => Math.sign(selected().y)
  const inPlan = () => view==='plan'
  const inProfiles = () => view==='profiles'

  function description(){
    const checks=d.checks[station]
    let title='Drivetrain layout'
    let detail='Each Pololu 5138 sits directly on the plate. Four M3 bolts secure each printed housing from below.'
    let hint='Select a housing or a wheel to inspect it'
    let metrics=[['Wheelbase',2*d.axle],['Track',2*d.track],['Plate',d.thickness],['Wheel gap',minimum('wheelPlate')]]
    if(inPlan()){
      title='Wheel placement'
      detail='The axles follow the Accord SE proportions. The plate extends '+d.front+' mm forward of the front axle and '+d.rear+' mm behind the rear axle.'
      metrics=[['Length',d.length],['Max width',d.width],['Thickness',d.thickness],['Plate mass',d.mass,'g']]
      hint='Front →'
    }else if(inProfiles()){
      title='Vehicle proportions'
      detail='Overhangs follow the side drawing. The '+d.width+' mm wide drilled plate weighs about '+Math.round(d.mass)+' g.'
      metrics=[['Front overhang',d.front],['Rear overhang',d.rear],['Wheelbase',2*d.axle],['Track',2*d.track]]
    }else if(view==='under'){
      title='Plate underside'
      detail='Sixteen M3 × 10 mm button heads seat against the flat underside. The hex nuts are captured in the flanges above.'
      metrics=[['Bolts',d.hardware.boltCount,''],['Thickness',d.thickness],['Plate height',d.underside],['Head clearance',d.hardware.underHead]]
      hint='Select a bolt to inspect the mount'
    }else if(inMount()){
      title=sideNames[station]+' motor mount'
      const h=d.hardware
      detail=angle==='print'?'One open-bottom resin print. Rotate to inspect the motor contact surface, encoder pocket and four nut seats.':
             angle==='nose'?'Wheel and coupling removed for inspection. The U-slot passes over the shaft and its stationary boss.':
             angle==='bottom'?'Four M3 × 10 mm socket buttons enter from below. The screw heads sit directly against the plate.':
             t===0?'The motor rests on the plate. The housing covers the gears and leaves the white encoder socket accessible.':
             t<.48?'Withdraw the four screws from below. The nuts stay in their hexagonal pockets.':
             'Lift the open-bottom shell straight up. The motor, shaft and wheel stay in place.'
      metrics=angle==='bottom'?[['Thread','M3',''],['Hex key',2],['Length',h.boltLength],['Ground gap',h.underHead]]:
             [['Bolts',4,'× M3'],['Slot',h.shaftSlot],['Opening',h.window],['Resin',h.housingMass,'g']]
      if(inThreads()){
        title=sideNames[station]+' · M3 nut'
        detail='Drag left to tighten the screw from below. The hex pocket holds the nut while the screw turns.'
        metrics=[['Pitch',thread.pitch],['Nut height',h.nutHeight],['Backed out',+(thread.travel*t).toFixed(2)],['Turns',+(thread.turns*t).toFixed(2),'']]
      }
    }else if(inUnit()){
      title=sideNames[station]+' drive'
      detail='Pololu 5138  ·  3 mm D-shaft  ·  Nexus 18076 coupling  ·  '+(station==='FL'||station==='RR'?'14209 L':'14209 R')+' wheel'
      metrics=[['Rollers',8,''],['Diameter',48],['Shaft insertion',Math.max(0,checks.shaftDepth-16*ease(t,.8,1))],['Shaft Ø',3]]
      hint=t===0?'Move the slider to reveal the shaft':t<.24?'Unscrew the M4 retainer':t<.39?'Withdraw the thrust ring':
           t<.68?'Slide the wheel off the hex':t<.8?'Back the set screw off the flat':'Withdraw the brass coupling'
    }
    $('title').textContent=title
    $('detail').textContent=detail
    $('hint').textContent=hint
    $('gestures').textContent=(inPlan()?'':'Drag to orbit   ·   ')+'Scroll to zoom   ·   Right-drag to pan'
    $('metrics').innerHTML=metrics.map(([label,value,unit='mm'])=>
      '<div><dt>'+label+'</dt><dd>'+(typeof value==='number'?parseFloat(value.toFixed(2)):value)+' <small>'+unit+'</small></dd></div>').join('')
  }

  // The retaining screw clears the ring before the ring and wheel move. The
  // D-shaft stays with the gearmotor throughout. Only inspection separates parts.
  function pose(){
    const wheel=51*ease(t,.39,.68)
    const ring=wheel+10*ease(t,.24,.39)
    const screw=ring+17*ease(t,0,.24)
    const grub=5*ease(t,.68,.8)
    const hub=16*ease(t,.8,1)
    const threadedTravel=thread.travel*(inThreads()?t:ease(t,0,.28))
    const withdraw=threadedTravel+(inThreads()?0:(d.hardware.boltLength+4-thread.travel)*ease(t,.28,.48))
    const lift=inThreads()?0:23*ease(t,.48,1)
    for(const {obj,p,q} of parts){
      obj.visible=!inUnit() || (p.station===station && !mountPart(p))
      obj.position.set(...p.p)
      obj.quaternion.copy(q)
      if(inMount()){
        if(angle==='print'){
          obj.visible=p.station===station && p.mesh==='housing'
          continue
        }
        if(p.station!==station)continue
        if(angle==='nose' && /^(wheel|cap|hub)/.test(p.node))obj.visible=false
        if(p.node==='bolt'+station){
          obj.position.z-=withdraw
          obj.rotateOnWorldAxis(V(0,0,1),-2*Math.PI*threadedTravel/thread.pitch)
        }else if(mountPart(p)) obj.position.z+=lift
        continue
      }
      if(!obj.visible || !inUnit())continue
      if(p.node==='wheel'+station)obj.position.y+=out()*wheel
      if(p.node==='cap'+station){
        obj.position.y+=out()*(p.mesh==='E04'?ring:screw)
        if(p.mesh!=='E04')obj.rotateOnWorldAxis(V(0,1,0),out()*Math.min(6.6,screw-ring)*2*Math.PI/.7)
      }
      if(p.node==='hub'+station){
        obj.position.y+=out()*hub
        if(p.mesh==='grub'){
          obj.position.z+=grub
          obj.rotateZ(2*Math.PI*Math.min(3.5,grub)/.45)
        }
      }
    }
    $('amount').value=Math.round(t*100)+'%'
    description()
    dirty=true
  }

  function framing(){
    const margin=inPlan()?1.29:inUnit()?1.22:inMount()?1.32:1.11
    const points=[]
    const focus=inThreads()?focusNut().obj:null
    for(const {obj,p} of parts){
      if(!obj.visible)continue
      if(focus && obj!==focus)continue
      if(inMount() && (p.station!==station || !(mountPart(p) || p.node==='motor'+station)))continue
      const {min,max}=obj.geometry.boundingBox
      obj.updateMatrixWorld()
      for(const x of [min.x,max.x]) for(const y of [min.y,max.y]) for(const z of [min.z,max.z]){
        points.push(V(x,y,z).applyMatrix4(obj.matrixWorld))
      }
    }
    const aim=new T.Box3().setFromPoints(points).getCenter(V())
    const mountDir={installed:V(-.76*out(),-.98*out(),1.18),nose:V(-.5*out(),out(),.46),
                    threads:V(-.6*out(),-.48*out(),1),
                    bottom:V(-.2*out(),.12*out(),-1),print:V(-.7*out(),out(),-1.1)}
    const dir=(inMount()?mountDir[angle]:inPlan()?V(0,0,1):view==='under'?V(.09,-.24,-1):
       inUnit()?V(-out(),out()*.32,.49):V(.65,-1.85,1.38)).normalize()
    const up=inPlan()?V(0,1,0):V(0,0,1)
    const right=up.clone().cross(dir).normalize()
    const vertical=dir.clone().cross(right).normalize()
    const aspect=width/height
    const yMargin=inMount()?Math.max(margin,height/Math.max(100,height-164)):margin
    const tan=Math.tan(T.MathUtils.degToRad(12))
    let span=0,distance=0
    for(const pt of points){
      const v=pt.sub(aim)
      const h=Math.max(margin*Math.abs(v.dot(right))/aspect,yMargin*Math.abs(v.dot(vertical)))
      span=Math.max(span,h)
      distance=Math.max(distance,h/tan+v.dot(dir))
    }
    return {aim,dir,up,span,aspect,distance}
  }
  function frustum({span,aspect}){
    if(camera.isOrthographicCamera){
      camera.top=span
      camera.bottom=-span
      camera.left=-span*aspect
      camera.right=span*aspect
    }else camera.aspect=aspect
    camera.updateProjectionMatrix()
  }
  function fit(){
    const frame=framing()
    const {aim,up,dir,distance}=frame
    camera.up.copy(up)
    camera.zoom=1
    camera.position.copy(aim).addScaledVector(dir,camera.isOrthographicCamera?600:distance)
    frustum(frame)
    controls.target.copy(aim)
    controls.update()
    dirty=true
  }
  function select(mode){
    view=mode
    if(location.hash!=='#'+currentView())history.replaceState(null,'','#'+currentView())
    $('unit').hidden=!inUnit()&&!inMount()
    $('angles').hidden=!inMount()
    stage.parentNode.classList.toggle('mount',inMount())
    $('unit').querySelector('.row').hidden=inMount() && angle==='print'
    $('spread').value=spreads[currentView()]??0
    document.querySelector('label[for=spread]').textContent=inThreads()?'Loosen':'Separate'
    for(const b of $('angles').children)b.setAttribute('aria-pressed',b.dataset.angle===angle)
    $('profiles').hidden=!inProfiles()
    $('hints').hidden=inProfiles()
    $('fit').disabled=inProfiles()
    stage.classList.toggle('fixed',inProfiles())
    $('dimensions').style.display=inPlan()?'block':'none'
    for(const b of document.querySelectorAll('nav button'))b.setAttribute('aria-pressed',b.dataset.view===mode)
    for(const b of $('stations').children)b.setAttribute('aria-pressed',b.dataset.station===station)
    controls?.dispose()
    camera=inPlan()||inUnit()||inMount()?new T.OrthographicCamera(-1,1,1,-1,.01,3000):new T.PerspectiveCamera(24,1,.2,4000)
    camera.up.copy(inPlan()?V(0,1,0):V(0,0,1))
    controls=new OrbitControls(camera,renderer.domElement)
    controls.enabled=!inProfiles()
    controls.enableRotate=!inPlan()
    controls.maxZoom=14
    controls.minZoom=.4
    controls.minDistance=12
    controls.maxDistance=3300
    controls.zoomToCursor=true
    controls.addEventListener('change',()=>dirty=true)
    const size=inThreads()?9:inMount()?70:inUnit()?96:Math.hypot(d.length,d.width)/2+8
    Object.assign(key.shadow.camera,{left:-size,right:size,top:size,bottom:-size,near:1,far:1100})
    key.shadow.camera.updateProjectionMatrix()
    key.target.position.copy(inThreads()?V(...focusNut().p.p):inMount()?V(selected().x,36*out(),d.z):inUnit()?selected():V())
    const macro=inThreads()
    key.position.copy(key.target.position).add(macro?V(300*out(),-260*out(),290):
        inMount()?V(235*out(),48*out(),410):V(-140,-190,410))
    key.shadow.normalBias=macro ? .006 : (inUnit()||inMount()) ? .022 : .085
    key.shadow.bias=macro ? -.000003 : -.000045
    scene.environmentIntensity=macro ? .44 : .67
    fill.intensity=macro ? .55 : 1.36
    bounce.intensity=macro ? .18 : .95
    floor.visible=mode==='assembly'
    t=Number($('spread').value)/100
    pose()
    fit()
  }

  function dimensions(){
    const project=(x,y)=>{
      const p=V(x,y,d.z).project(camera)
      return [(p.x+1)*width/2,(1-p.y)*height/2]
    }
    const [x0,y0]=project(-d.axle,d.track)
    const [x1,y1]=project(d.axle,-d.track)
    const [r,top]=project(d.axle+d.front+22,d.width/2+14)
    const line=(a,b,c,e,extra='')=>'<path d="M'+a+' '+b+' L'+c+' '+e+'" '+extra+'/>'
    const label=(x,y,s,rot)=>'<g transform="translate('+x+' '+y+') rotate('+rot+')">'+
      '<rect x="-42" y="-11" width="84" height="22" rx="5" fill="#e6f1ef" stroke="none"/>'+
      '<text fill="#005e53" stroke="none" y="4" text-anchor="middle" font-family="Segoe UI, sans-serif" font-size="12" font-weight="600">'+s+' mm</text></g>'
    let svg='<g stroke="#006d61" stroke-width="1" fill="none">'
    for(const x of [x0,x1])for(const y of [y0,y1]){
      svg+='<circle cx="'+x+'" cy="'+y+'" r="4" fill="#fff" stroke-width="2"/>'
      if(y===y0)svg+=line(x,y-5,x,top-5,'stroke-dasharray="4 3"')
      if(x===x1)svg+=line(x+5,y,r+5,y,'stroke-dasharray="4 3"')
    }
    svg+=line(x0,top,x1,top)+line(r,y0,r,y1)
    for(const x of [x0,x1])svg+=line(x-4,top+4,x+4,top-4)
    for(const y of [y0,y1])svg+=line(r-4,y+4,r+4,y-4)
    svg+=label((x0+x1)/2,top,(2*d.axle).toFixed(1),0)+label(r,(y0+y1)/2,(2*d.track).toFixed(1),-90)
    $('dimensions').innerHTML=svg+'</g>'
  }

  for(const b of document.querySelectorAll('nav button'))b.onclick=()=>select(b.dataset.view)
  for(const b of $('angles').children)b.onclick=()=>{angle=b.dataset.angle;select('mount')}
  for(const [id,title] of Object.entries(sideNames)){
    const b=document.createElement('button')
    b.textContent=id
    b.title=title
    b.dataset.station=id
    b.onclick=()=>{station=id;select(view)}
    $('stations').append(b)
  }
  $('spread').oninput=()=>{
    // Preserve the user's orbit, pan and magnification during disassembly.
    const before=framing().aim
    spreads[currentView()]=Number($('spread').value)
    t=spreads[currentView()]/100
    pose()
    const frame=framing()
    const shift=frame.aim.sub(before)
    controls.target.add(shift)
    camera.position.add(shift)
    frustum(frame)
  }
  $('fit').onclick=fit
  stage.addEventListener('pointerdown',e=>drag=[e.clientX,e.clientY])
  stage.addEventListener('pointerup',e=>{
    if(!drag || inUnit() || inMount() || inPlan() || inProfiles() || e.button!==0 || Math.hypot(e.clientX-drag[0],e.clientY-drag[1])>4)return
    draw()
    const rect=stage.getBoundingClientRect()
    const ray=new T.Raycaster()
    ray.setFromCamera(new T.Vector2(2*(e.clientX-rect.left)/width-1,1-2*(e.clientY-rect.top)/height),camera)
    const hit=ray.intersectObjects(parts.map(p=>p.obj),false)[0]
    const part=parts.find(p=>p.obj===hit?.object)?.p
    if(part?.station){
      station=part.station
      angle=view==='under'?'bottom':'installed'
      select(mountPart(part)?'mount':'unit')
    }
  })
  function resize(){
    width=stage.clientWidth
    height=stage.clientHeight
    renderer.setSize(width,height,false)
    if(camera)fit()
  }
  // Each elevation looks at the same assembly in the same world coordinates.
  function profiles(){
    const w=width/2, h=height/2
    const aim=V((d.front-d.rear)/2,0,d.z)
    const views=[
      [V(1,0,0),V(0,0,1),d.width,2*d.z],
      [V(-.8,1.1,.83).normalize(),V(0,0,1),d.length+25,d.length*.58],
      [V(0,1,0),V(0,0,1),d.length,2*d.z],
      [V(0,0,1),V(0,-1,0),d.length,d.width],
    ]
    renderer.setScissorTest(true)
    views.forEach(([axis,up,x,y],i)=>{
      const k=Math.min(.9*w/x,.74*h/y)
      const cam=new T.OrthographicCamera(-w/(2*k),w/(2*k),h*.54/k,-h*.46/k,1,1800)
      cam.up.copy(up)
      cam.position.copy(aim).addScaledVector(axis,750)
      cam.lookAt(aim)
      const u=i%2*w,v=i<2?h:0
      renderer.setViewport(u,v,w,h)
      renderer.setScissor(u,v,w,h)
      renderer.render(scene,cam)
    })
    renderer.setScissorTest(false)
    renderer.setViewport(0,0,width,height)
  }
  function draw(){
    if(!dirty)return
    if(inProfiles())profiles()
    else renderer.render(scene,camera)
    if(inPlan())dimensions()
    dirty=false
  }
  resize()
  function fromHash(){
    const name=location.hash.slice(1)
    if(name==='threads'){
      angle='threads'
      select('mount')
      return
    }
    if(name==='mount' && angle==='threads')angle='installed'
    select([...document.querySelectorAll('nav button')].some(b=>b.dataset.view===name)?name:'assembly')
  }
  fromHash()
  window.addEventListener('hashchange',fromHash)
  new ResizeObserver(resize).observe(stage)
  draw()
  renderer.setAnimationLoop(draw)
  $('loading').hidden=true
}

try{
  makeScene(...await unpack())
}catch(e){
  $('loading').textContent='Unable to display the 3D model. '+e.message
  throw e
}
