import * as T from 'three';
import {postStudy} from '/post_stress.js';
import {openBearing} from '/compact_bearing.js';
import {OrbitControls} from '/OrbitControls.js';
import {contact,softboxes} from '/studio_light.js';
import {assemblyPose,chapters,explodedPose} from '/wheel_sequence.js';

const $=id=>document.getElementById('wheel'+id);
const tabs=[...document.querySelectorAll('[data-wheel]')];
const locations=[...document.querySelectorAll('[data-station]')];
const positions={FL:'Front left',FR:'Front right',RL:'Rear left',RR:'Rear right'};
const rad=Math.PI/180,vec=(...p)=>new T.Vector3(...p);
const clamp=t=>Math.max(0,Math.min(1,t));
const slow=t=>clamp(t)**2*(3-2*clamp(t));
const formats={
  assembled:[['complete','Mounted'],['rim','Wheel only'],['ear','Roller support'],['dome','Blind post']],
  cutaway:[['outer','Outer root'],['inner','Inner root'],['roller','Roller'],['gap','Tread gap'],['keys','Keyways'],['bearing','Bearing'],['rolling','Bearing motion'],['blind','Blind end'],['thread','Threaded end'],['axle','Hub & axle'],['bolt','Rim register'],['seat','Cap seat']],
  exploded:[['full','All parts'],['wheel','Wheel'],['roller','Roller'],['stack','Axle stack']],
  mesh:[['wheel','Wheel'],['tread','Roller'],['core','Resin core'],['pin','Pin thread'],['face','Hubcap'],['stress','Post stress']],
};
let init;
export function startWheels(){return init??=build()}

// Paint the socket in its local coordinates, so reverse scrubbing, pausing
// and orbiting cannot move the witness mark independently of the tool.
function socketFinish(){
  const c=document.createElement('canvas');
  c.width=c.height=1024;
  const g=c.getContext('2d');
  g.scale(c.width,c.height);
  g.fillStyle='#ec8430';g.fillRect(0,0,1,1);
  const dark='#192832',light='#fff8db';
  // One continuous helix remains readable even from the side. The single
  // white index on the end collar distinguishes a full turn from a half.
  for(const [width,color] of [[.165,dark],[.048,light]]){
    g.fillStyle=color;
    for(const x of [-.435,.565,1.565]){
      g.beginPath();g.moveTo(x-width/2,.16);g.lineTo(x+width/2,.16);
      g.lineTo(x+1+width/2,.89);g.lineTo(x+1-width/2,.89);g.fill();
    }
  }
  g.fillStyle=dark;g.fillRect(0,0,1,.13);g.fillRect(0,.92,1,.025);
  g.fillStyle=light;g.fillRect(.522,0,.086,.13);
  const map=new T.CanvasTexture(c);
  map.wrapS=T.RepeatWrapping;map.colorSpace=T.SRGBColorSpace;
  return new T.MeshStandardMaterial({map,metalness:.25,roughness:.35});
}

function socketUV(geometry){
  // Split the UV seam without changing the CAD surface or adding thickness.
  const geo=geometry.toNonIndexed(),p=geo.attributes.position;
  geo.computeBoundingBox();
  const {min,max}=geo.boundingBox;
  const uv=new T.BufferAttribute(new Float32Array(p.count*2),2);
  for(let i=0;i<p.count;i+=3){
    const corners=[i,i+1,i+2];
    const u=corners.map(j=>.5+Math.atan2(p.getY(j),p.getX(j))/(2*Math.PI));
    const seam=Math.max(...u)-Math.min(...u)>.5;
    const bore=corners.every(j=>Math.hypot(p.getX(j),p.getY(j))<max.x-.01);
    corners.forEach((j,k)=>{
      if(bore)uv.setXY(j,.25,.94);
      else uv.setXY(j,u[k]+(seam&&u[k]<.5?1:0),(p.getZ(j)-min.z)/(max.z-min.z));
    });
  }
  geo.setAttribute('uv',uv);
  return geo;
}

// Match compact_wheel.section and compact_root_sections.sample. In these
// local frames +Z points out of the cut, independent of the orbit camera.
function sectionFrame(option,hand){
  const frame=new T.Matrix4(),back=new T.Plane(vec(0,0,1),0);
  const bounds=[];
  const crop=(x0,x1,y0,y1,depth)=>{
    back.constant=depth;
    bounds.push(new T.Plane(vec(1,0,0),-x0),new T.Plane(vec(-1,0,0),x1),
      new T.Plane(vec(0,1,0),-y0),new T.Plane(vec(0,-1,0),y1),back);
  };
  if(option==='outer'||option==='inner'){
    const side=option==='outer'?1:-1;
    frame.makeRotationY(side*90*rad)
      .multiply(new T.Matrix4().makeTranslation(0,-18.70,-side*11.22))
      .multiply(new T.Matrix4().makeRotationZ(hand*side*24.38*rad));
    crop(-7,6,-4,10,6);
  }else if(option==='keys'){
    frame.makeRotationY(-45*hand*rad).setPosition(0,-24.8,0);
    bounds.push(back);
  }else if(['roller','gap','blind','thread','bearing'].includes(option)){
    frame.makeRotationY((hand>0?45:135)*rad).setPosition(0,-24.8,0);
    crop(-19,19,-8.1,6,6);
  }else if(option!=='rolling'){
    frame.makeRotationY(90*rad).setPosition(12,0,0);
  }
  return {frame,bounds,back};
}

// The installed MR52ZZ is a single indexed mesh. Weld coincident face
// boundaries, then use the same solid-volume ranking as compact_wheel.py
// to keep the four section colors even when the slice misses a race.
function bearingSections(geo){
  const p=geo.attributes.position,idx=geo.index.array;
  const parent=new Uint32Array(p.count),vertices=new Map();
  for(let i=0;i<p.count;i++){
    const key=p.getX(i)+','+p.getY(i)+','+p.getZ(i);
    if(!vertices.has(key))vertices.set(key,i);
    parent[i]=vertices.get(key);
  }
  function root(i){
    while(parent[i]!==i){parent[i]=parent[parent[i]];i=parent[i]}
    return i;
  }
  for(let i=0;i<idx.length;i+=3){
    const a=root(idx[i]);
    parent[root(idx[i+1])]=a;
    parent[root(idx[i+2])]=a;
  }
  const components=new Map(),a=vec(),b=vec(),c=vec();
  for(let i=0;i<idx.length;i+=3){
    const id=root(idx[i]);
    if(!components.has(id))components.set(id,{indices:[],volume:0});
    const solid=components.get(id);
    solid.indices.push(idx[i],idx[i+1],idx[i+2]);
    a.fromBufferAttribute(p,idx[i]);b.fromBufferAttribute(p,idx[i+1]);c.fromBufferAttribute(p,idx[i+2]);
    solid.volume+=a.dot(b.cross(c));
  }
  const solids=[...components.values()].sort((a,b)=>Math.abs(a.volume)-Math.abs(b.volume));
  if(solids.length!==11)throw Error('Expected eleven installed MR52ZZ solids.');
  return [['balls',0,6],['shields',6,8],['cage',8,9],['rings',9,11]].map(([name,start,end])=>{
    const g=new T.BufferGeometry();
    g.setAttribute('position',p);g.setAttribute('normal',geo.attributes.normal);
    g.setIndex(solids.slice(start,end).flatMap(s=>s.indices));
    return [name,g];
  });
}

// At grazing angles a pixel center can be outside a subpixel triangle.
// Interpolate the clipping distance at a covered MSAA sample instead.
function clipAtSample(shader){
  for(const stage of ['vertex','fragment']){
    const chunk='clipping_planes_pars_'+stage;
    shader[stage+'Shader']=shader[stage+'Shader'].replace('#include <'+chunk+'>',
      T.ShaderChunk[chunk].replace('varying vec3 vClipPosition','centroid varying vec3 vClipPosition'));
  }
}

// Toggle the stencil at each crossing of one closed solid. This leaves
// holes and clearances open, even through multiple concentric components.
// Each cap is masked by the other crop planes, never by its own plane.
function clippedSection(group,solids,option,hand){
  const {frame,bounds,back}=sectionFrame(option,hand);
  const plane=new T.Plane(vec(0,0,-1),0),sheet=new T.PlaneGeometry(160,160);
  const caps=[],materials=[],sources=[];
  const rolling=option==='rolling';
  const masks=new Map();
  for(const {geo,finish,cut,source,trim} of solids){
    const planes=trim?[plane,...bounds]:[plane];
    const skin=finish.clone();
    skin.side=T.FrontSide;skin.clippingPlanes=planes;
    materials.push(skin);
    const obj=new T.Mesh(geo,skin);
    obj.matrixAutoUpdate=false;
    if(source){
      obj.matrix=source.matrix;
      sources.push(source);
    }else obj.matrix.copy(frame);
    group.add(obj);
    for(const face of planes){
      if(!masks.has(face)){
        const mask=new T.MeshBasicMaterial({
          side:T.DoubleSide,colorWrite:false,depthWrite:false,depthTest:false,
          clippingPlanes:[face],stencilWrite:true,stencilZPass:T.InvertStencilOp
        });
        masks.set(face,mask);materials.push(mask);
      }
      const stencil=new T.Mesh(geo,masks.get(face));
      const fill=(face===plane?cut:finish).clone();
      fill.side=T.FrontSide;fill.clippingPlanes=planes.filter(p=>p!==face);
      fill.stencilWrite=true;fill.stencilFunc=T.NotEqualStencilFunc;
      fill.stencilFail=fill.stencilZFail=fill.stencilZPass=T.ZeroStencilOp;
      materials.push(fill);
      const cap=new T.Mesh(sheet,fill);
      cap.quaternion.setFromUnitVectors(vec(0,0,1),face.normal.clone().negate());
      stencil.renderOrder=caps.length*2+1;cap.renderOrder=stencil.renderOrder+1;
      cap.frustumCulled=false;
      if(planes.length>1)cap.onAfterRender=r=>r.clearStencil();
      obj.add(stencil);group.add(cap);
      caps.push({face,stencil,cap});
    }
  }
  for(const material of materials)material.onBeforeCompile=clipAtSample;
  const direction=vec();
  return {
    update(camera,offset){
      plane.constant=offset;
      // The keyway view is a 2 mm wafer that travels along the roller.
      if(option==='keys')back.constant=2-offset;
      if(rolling)for(const source of sources)source.updateMatrix();
      camera.getWorldDirection(direction);
      for(const {face,cap,stencil} of caps){
        cap.visible=stencil.visible=face.normal.dot(direction)>1e-6;
        face.coplanarPoint(cap.position);
      }
    },
    dispose(){sheet.dispose();for(const material of materials)material.dispose()}
  };
}

async function build(){
  async function read(file,type='json'){
    const r=await fetch(file);
    if(!r.ok)throw Error(file);
    return r[type]();
  }
  const [info,buffer,model,sections,fitReport]=await Promise.all([read('/compact-wheels.json'),read('/compact/wheels.bin','arrayBuffer'),read('/af-model.json'),read('/compact-sections.json'),read('/compact-rim-fit.json')]);
  for(const s of Object.values(sections))if(fitReport.rims[s.file]!==s.sha)throw Error('Regenerate the rim sections.');
  const digest=Array.from(new Uint8Array(await crypto.subtle.digest('SHA-256',buffer)),x=>x.toString(16).padStart(2,'0')).join('');
  if(digest!==info.sha256||model.sha256!==info.model)throw Error('Wheel and assembly files differ. Rebuild compact_wheel.py.');
  const [raceData,gaps,...studies]=await Promise.all(['/compact-bearing.json','/compact-clearance.json',
    '/post-Outer.json','/post-Inner.json'].map(file=>read(file)));
  if(studies.some(s=>s.sha256!==fitReport.rims[s.source])||
     Object.entries(fitReport.rims).some(([file,sha])=>gaps.files[file]!==sha)||
     gaps.files['O05.step']!==fitReport.roller['O05.step'])throw Error('Stale post or clearance study.');
  const stress=postStudy(T,studies);
  if(raceData.source!==fitReport.roller['MR52ZZ.step'])throw Error('Bearing data does not match this wheel.');
  const race=openBearing(T,raceData);
  const scene=new T.Scene(),cam=new T.OrthographicCamera(-1,1,1,-1,.1,1250);
  const stage=$('Viewport'),renderer=new T.WebGLRenderer({antialias:true,alpha:true,stencil:true});
  renderer.toneMapping=T.ACESFilmicToneMapping;
  renderer.toneMappingExposure=1.03;
  renderer.setPixelRatio(Math.min(devicePixelRatio,2));
  stage.append(renderer.domElement);
  const orbit=new OrbitControls(cam,renderer.domElement);
  orbit.minZoom=.25;orbit.maxZoom=70;orbit.zoomToCursor=true;
  softboxes(scene);
  scene.add(new T.HemisphereLight(0xf3f8ff,0x969da9,.82));
  for(const [x,y,z,p,c] of [[4,6,2,2.35,0xfff4e1],[-4,3,-5,3.4,0xcae6ff],[-2,0,3,1.1,0xd4e3ff]]){
    const light=new T.DirectionalLight(c,p);light.position.set(x*25,y*25,z*25);scene.add(light);
    if(x===4){
      light.castShadow=true;
      light.shadow.mapSize.set(2048,2048);
      Object.assign(light.shadow.camera,{left:-72,right:72,top:72,bottom:-72,near:1,far:390});
      light.shadow.camera.updateProjectionMatrix();
      light.shadow.normalBias=.026;light.shadow.bias=-.00007;
    }
  }
  renderer.shadowMap.enabled=true;
  renderer.shadowMap.type=T.PCFSoftShadowMap;
  renderer.shadowMap.autoUpdate=false;
  const shadow=contact(54,23,.74);shadow.rotation.x=-Math.PI/2;shadow.position.y=-30.1;scene.add(shadow);
  const body=new T.Group();scene.add(body);
  const m=(color,metalness=.03,roughness=.39)=>new T.MeshStandardMaterial({color,metalness,roughness,side:T.DoubleSide});
  const rubber=m('#24262b',.015,.6),steel=m('#c0c9d5',.8,.28),rim=m('#373b41',.11,.34);
  const ivory=m('#f2f1e6',.13,.27),resin=m('#60869a',.03,.38),grip=m('#ec8430',.28,.36);
  const socket=socketFinish();
  const section={tire:m('#44464d'),shaft:m('#cbd5e1',.44),hub:m('#328c94'),outer:m('#5276a4'),bearing:m('#e6a74b',.45),core:m('#94c9ed',.44)};
  const internals={rings:m('#a5bbce',.44),balls:m('#f1f5fa',.28),cage:m('#d59842',.35),shields:m('#657f98',.4)};
  const lines=new T.MeshBasicMaterial({color:0x77fce2,wireframe:true,transparent:true,opacity:.32,depthWrite:false});
  const ink=m('#192f42',.22,.52);ink.polygonOffset=true;ink.polygonOffsetFactor=2;ink.polygonOffsetUnits=1;
  // Dimension the actual centre section at the bottom of the tread.
  const gapGauge=new T.Group();
  const dimColor=0x72ffe3;
  for(const sign of [-1,1]){
    const mid=-5.20-gaps.nominal_mm/2;
    gapGauge.add(new T.ArrowHelper(vec(0,sign,0),vec(0,mid,.015),gaps.nominal_mm/2,dimColor,.17,.08));
  }
  const meshes=new Map();
  let parts=[],station='FL',mode,option,hand=-1,amount=0,duration=1,active=false,raf,then,span=86,chapter=-1;
  function load(key){
    if(meshes.has(key))return meshes.get(key);
    const geo=new T.BufferGeometry();
    if(sections[key]){
      const {v,t,face}=sections[key];
      geo.setAttribute('position',new T.Float32BufferAttribute(v,3));geo.setIndex(t);
      geo.addGroup(0,face,0);geo.addGroup(face,t.length-face,1);
    }else if(info.tools[key]){
      const [v,t]=info.tools[key];
      geo.setAttribute('position',new T.Float32BufferAttribute(v.flat(),3));
      geo.setIndex(t.flat());
    }else{
      const [count,size,lo,step,off,idx,face]=info.geometry[key];
      const p=new Float32Array(count*3),q=new Uint16Array(buffer,off,p.length);
      for(let i=0;i<p.length;i++)p[i]=lo[i%3]+step[i%3]*q[i];
      geo.setAttribute('position',new T.BufferAttribute(p,3));
      geo.setIndex(new T.BufferAttribute(new (count<65536?Uint16Array:Uint32Array)(buffer,idx,size),1));
      if(face<size){
        geo.addGroup(0,face,0);
        geo.addGroup(face,size-face,1);
      }
    }
    const offset=info.normals?.[key];
    if(offset!==undefined){
      const normals=new Int16Array(buffer,offset,geo.attributes.position.count*3);
      geo.setAttribute('normal',new T.BufferAttribute(normals,3,true));
    }else geo.computeVertexNormals();
    const surface=key==='socket'?socketUV(geo):geo;
    meshes.set(key,surface);return surface;
  }
  function finishes(id,kind){
    return id==='socket'?[socket,socket]:id==='Roller'?[rubber,section.tire]:id==='Hub'?[rim,section.hub]:id==='Rim'?[rim,section.outer]:
      id==='Spider'?[ivory,ivory]:id.includes('bearing')?[steel,internals[id.split('_').at(-1)]??section.bearing]:id==='Core'?[resin,section.core]:
      /cushion|lock_ring|encoder/.test(id)?[rubber,rubber]:/^(hex|cross)1/.test(id)?[rim,rim]:
      kind==='tool'?[grip,grip]:[steel,section.shaft];
  }
  function add(key,id,idx=0,kind=''){
    const geo=load(key),[finish,cut]=finishes(id,kind);
    const obj=new T.Mesh(geo,geo.groups.length?[finish,cut]:mode==='mesh'?ink:finish);
    if(mode==='mesh')obj.add(new T.Mesh(geo,lines));
    obj.receiveShadow=obj.castShadow=mode!=='mesh'&&mode!=='cutaway';
    obj.name=id+'-'+idx;body.add(obj);
    parts.push({obj,id,idx,kind,key});
  }
  function assemble(){
    body.clear();parts=[];
    if(option==='rolling'){body.add(race.group);return}
    if(option==='stress'){body.add(stress.group);return}
    if(option==='gap')body.add(gapGauge);
    const w=hand===-1?'FL':'FR';
    let prefix=w+'/';
    if(mode==='cutaway'&&sections[w+'/'+option]){
      add(w+'/'+option,option==='outer'?'Rim':'Hub');return;
    }
    if(mode==='cutaway')prefix+=option==='keys'?'keys/':['roller','gap','blind','thread','bearing'].includes(option)?'roller/':'axle/';
    for(const key of Object.keys(info.geometry)){
      if(!key.startsWith(prefix))continue;
      const k=key.slice(prefix.length);
      if(k.includes('/')||(mode==='cutaway'&&option==='bearing'&&!k.startsWith('Outer_bearing_')))continue;
      const id=k.replace(/_1$/,'');
      const kind=id==='Wheel_screw'?'screw':/^(Roller|Core|Blind_bearing|Outer_bearing|Wheel_pin)$/.test(id)?'roller':
        id.startsWith('Axle_')?'axle':'body';
      const count=mode==='cutaway'?1:kind==='roller'?9:kind==='screw'?5:1;
      for(let i=0;i<count;i++)add(key,id,i,kind);
    }
    if(mode==='animation'){
      for(const k of ['cross0','cross1','hex0','hex1','socket','hold','press'])add(k,k,0,'tool');
    }
    if(mode==='animation'||(mode==='assembled'&&option==='complete')||mode==='exploded'){
      for(const k of ['shaft','encoder'])add(station+'/'+k,k,0,'axle');
    }
    if(mode==='mesh'){
      let count=0;
      for(const {obj,id,idx,kind} of parts){
        obj.visible=option==='wheel'||(option==='tread'&&kind==='roller'&&!idx)||(option==='core'&&id==='Core'&&!idx)||
          (option==='pin'&&id==='Wheel_pin'&&!idx)||(option==='face'&&id==='Spider');
        if(obj.visible)count+=obj.geometry.index.count/3;
      }
      readout([['Triangles',count.toLocaleString()],['Edge overlay','Indexed CAD mesh']]);
    }
  }
  // Keep the original, higher-detail CAD section at the reference position.
  // Off-center sections use the same uncut installed meshes as Assembled.
  const live=new T.Group(),bearings=new Map(),slice=$('Slice');
  scene.add(live);
  const limits={outer:5.99,inner:5.99,roller:5.19,gap:3.5,keys:13.79,bearing:2.49,
    rolling:1.25,blind:3,thread:3,axle:18.69,bolt:3,seat:14.79};
  let sectionView,offset=0;
  function makeSection(){
    const solids=[];
    if(option==='rolling'){
      for(const source of race.group.children){
        const role=source.name.split('-')[1];
        const color={cage:'cage',ball:'balls',rear:'shields'}[role]??'rings';
        solids.push({source,geo:source.geometry,finish:source.material,cut:internals[color]});
      }
    }else{
      const w=hand===-1?'FL':'FR';
      const seen=new Set();
      for(const {id,key} of parts){
        const name=sections[key]?id+'_1':key.split('/').at(-1).replace(/_1_(rings|balls|cage|shields)$/,'_1');
        if(seen.has(name))continue;
        seen.add(name);
        const full=w+'/'+name,geo=load(full);
        if(name.includes('bearing')){
          if(!bearings.has(full))bearings.set(full,bearingSections(geo));
          for(const [role,g] of bearings.get(full))solids.push({geo:g,finish:steel,cut:internals[role]});
        }else{
          const [finish,cut]=finishes(id);
          solids.push({geo,finish,cut,trim:id==='Hub'||id==='Rim'||option==='keys'});
        }
      }
    }
    return clippedSection(live,solids,option,hand);
  }
  function moveSlice(){
    offset=Number(slice.value);
    const value=(offset>0?'+':'')+offset.toFixed(2)+' mm';
    $('Offset').textContent=value;slice.setAttribute('aria-valuetext',value);
    live.visible=offset!==(option==='rolling'?limits.rolling:0);
    if(live.visible)sectionView??=makeSection();
    body.visible=!live.visible;
    renderer.localClippingEnabled=live.visible;
  }
  function setupSlice(){
    sectionView?.dispose();sectionView=null;live.clear();
    live.visible=renderer.localClippingEnabled=false;body.visible=true;
    $('Section').hidden=mode!=='cutaway';$('Hint').hidden=mode==='cutaway';
    if(mode!=='cutaway')return;
    const limit=limits[option];
    // Stop just inside the rear face to avoid a zero-thickness bearing.
    slice.min=option==='rolling'?-1.24:-limit;slice.max=limit;slice.value=option==='rolling'?limit:0;
    moveSlice();
  }
  const draw=()=>{
    if($('Viewport').closest('section').hidden)return;
    if(live.visible)sectionView.update(cam,offset);
    renderer.render(scene,cam);
  };
  slice.oninput=()=>{moveSlice();draw()};
  $('Center').onclick=()=>{slice.value=0;moveSlice();draw()};

  function resize(){
    const w=stage.clientWidth,h=stage.clientHeight;if(!w||!h)return;
    const a=w/h,u=span*Math.max(1,a*.74)*.5;
    Object.assign(cam,{left:-u,right:u,top:u/a,bottom:-u/a});
    renderer.setSize(w,h);cam.updateProjectionMatrix();draw();
  }
  function aim(dir,target,size){
    span=size;cam.zoom=1;cam.up.set(0,1,0);
    orbit.target.set(...target);
    cam.position.copy(orbit.target).addScaledVector(vec(...dir).normalize(),350);
    orbit.update();resize();
  }
  function fit(){
    const front=[.64,.29,1],left=[.04,.06,1],center=[0,0,0];
    if(mode==='animation'){chapter=-1;pose();return}
    const camera={
      assembled:{complete:[front,[0,0,-4],98],rim:[front,center,96],ear:[[hand*.32,.9,1],[hand*9,22,10],31],dome:[[-hand*.72,.18,-1],[-hand*10.8,23,-11],19]},
      cutaway:{outer:[[.21,.19,1],[0,2.7,0],23],inner:[[.21,.19,1],[0,2.7,0],23],roller:[left,center,46],gap:[[0,0,1],[0,-5.75,0],10],keys:[[0,0,1],center,17],bearing:[[.35,.23,1],[12.65,0,0],9],rolling:[[.21,.22,1],center,8.4],blind:[[0,0,1],[-14,0,0],13],thread:[[0,0,1],[14,0,0],13],
        axle:[left,[-3,0,0],96],bolt:[[0,0,1],[10,14,0],27],seat:[[0,0,1],[26,0,0],23]},
      exploded:{full:[[hand,.31,.63],[0,0,-45],281],wheel:[[hand,.31,.63],[0,0,14],245],roller:[[.12,.4,1],[19,0,0],103],stack:[[1,.38,.13],[0,0,-52],342]},
      mesh:{stress:[[-.75,.42,1],[0,23.5,11.0],23],wheel:[front,center,96],tread:[[-hand,.5,1],[0,24.8,0],40],core:[[-hand*.22,.5,1],[0,24.8,0],34],
        pin:[[-hand,.6,1],[hand*11,24.8,11],9],face:[front,[0,0,11],47]}
    };
    aim(...camera[mode][option]);
  }
  function readout(rows){
    $('Readings').replaceChildren(...rows.map(([label,v])=>{
      const row=document.createElement('div'),value=document.createElement('b');
      value.textContent=v;row.append(label,value);return row;
    }));
  }
  function labels(title,text,rows){
    $('Phase').textContent=title;$('Note').textContent=text;readout(rows);
  }
  function describe(){
    const check=info.checks[hand===-1?'FL':'FR'];
    if(mode==='assembled'){
      if(option==='ear')labels('Roller support','A continuous spline wraps the post. The rounded lip surrounds the screw head on all sides. The hex socket stays accessible.',[['Head below lip','0.22 mm'],['Radial clearance','0.10 mm'],['Root fillet','R0.60 mm'],['Tread gap, centered',gaps.nominal_mm.toFixed(2)+' mm min'],['With ±0.08 mm play','≥ '+gaps.lower_bound_mm.toFixed(2)+' mm']]);
      else if(option==='dome')labels('Blind post','The crown meets the web tangentially. The web widens below the roller and blends into the rim.',[['Root fillet','R0.60 mm'],['Pin to blind bore',check.end[0].toFixed(3)+' mm']]);
      else labels('Mecanum wheel','The nine rollers run on paired shielded bearings. The ivory insert seats on the outer rim. Drag to inspect the inboard screws.',[['Roller angle',(hand===1?'+':'−')+'45°'],['Rim screws','5 × M2'],['Bearings','18 × MR52ZZ'],['Parts shown',option==='complete'?63:53]]);
    }else if(mode==='cutaway'){
      const root=sections[(hand===-1?'FL':'FR')+'/'+option];
      if(root)labels(option==='outer'?'Outer post root':'Inner post root',
        'At zero the plane crosses the support center. The post and wall are one continuous solid. The flat land separates the foot of the fillet from the rounded lip. Values are nominal.',[
        ['Root fillet','R0.60 mm'],['Minimum land',root.land.toFixed(3)+' mm'],['Root samples',fitReport.witnesses+' / '+fitReport.witnesses]]);
      else if(option==='gap')labels('Tread to rim','At zero the arrows span the centered gap. The lower bound allows for all axial play in either direction. It excludes load deformation and build tolerances.',[
        ['Minimum required','1.00 mm'],['Centered',gaps.nominal_mm.toFixed(2)+' mm'],['Axial play','±0.08 mm'],['Lower bound',gaps.lower_bound_mm.toFixed(2)+' mm']]);
      else if(option==='keys')labels('Silicone keys','The dark silicone fills six slots in the blue printed core. Closed ends resist axial movement. The slot walls resist twist.',[['Slot length','16.00 mm'],['Width × depth','1.50 × 0.75 mm'],['Wall under key','1.15 mm'],['Bore','Ø2.40 mm']]);
      else if(option==='rolling')labels('Outer ring drive','The pin holds the inner ring still. The front shield and half the cage are hidden. Slide fully right to see both rotation marks. The motion assumes ideal rolling on an estimated pitch circle.',[]);
      else if(option==='bearing')labels('EZO MR52ZZ','The section shows two raceways, six balls, a gold-colored cage and two shields. Internal profiles and clearances are estimates. The ball size, count and bearing dimensions follow EZO.',[['Bore × OD','2 × 5 mm'],['Width','2.50 mm'],['Balls','6 × Ø0.80 mm']]);
      else if(option==='thread')labels('Recessed screw','The socket head seats below the rounded lip. The 1.30 mm hex bit can slide in and out along the roller axis.',[['Head below lip','0.22 mm'],['Head Ø','3.06 mm'],['Pocket Ø','3.26 mm'],['M2.5 × 0.45','5 turns']]);
      else if(['roller','blind'].includes(option))labels('Roller section','The blue resin core carries the outer rings. Each inner ring runs on the pin. The 0.20 mm recess clears the bearing face. Internal bearing profiles are estimates.',[
        ['Blind end',check.blind[0].toFixed(3)+' mm'],['Threaded end',check.outer[0].toFixed(3)+' mm'],['Pin to bearing',check.inBore[0].toFixed(3)+' mm'],['Core shoulder',check.shoulderIn[0]+' mm']]);
      else if(option==='seat')labels('Thrust seat','The blue rim extends to the ivory insert. The straight bore clears the thrust cap pilot. The ten pockets have curved walls and a continuous floor.',[['Bore','Ø3.44 mm'],['Pilot','Ø3.02 mm'],['Radial clearance','0.21 mm'],['Insert to rim',check.spider[0]+' mm']]);
      else labels('Axial section','At zero the cut passes through the drawbar and one cross screw. Teal is the inner hub, blue the outer rim. The ivory insert sits against the rim and the thrust cap.',[['Split faces',check.rim[0]+' mm'],['Insert to rim',check.spider[0]+' mm'],['Cap to insert',check.cap[0]+' mm']]);
    }else if(mode==='mesh'){
      if(option==='stress'){
        labels('10 N · von Mises stress','The arrow marks a distributed load on the axle seat. The colors show averaged surface stress. Web values use individual elements. The rim base is fixed.',stress.update());
        return;
      }
      $('Phase').textContent='Surface mesh';
      $('Note').textContent='The fine lines follow the actual tessellation. Zoom into the recesses and helical threads. Clearance values in Cutaways come from the underlying solids.';
    }else if(mode==='exploded'){
      const counts={full:63,wheel:53,roller:5,stack:10};
      const note={full:'The nut releases preload. All nine pins back out along their axes. The rollers lift clear before the rims split.',
        wheel:'The pins unthread before the rollers lift. Bearings leave their seats after the rollers clear both supports.',
        roller:'The pin slides out before the bearings separate. The overmould stays bonded to its core.',
        stack:'The spring and cushion relax as the nut turns. The drawbar clears the shaft and the locking insert stays in the nut.'};
      labels('Exploded assembly',note[option],[['Parts shown',counts[option]],['Slider','← Assemble · Separate →']]);
    }
  }

  function pose(){
    const t=amount,explode=mode==='exploded';
    const cut=mode==='cutaway',single=explode&&option==='roller',stack=explode&&option==='stack';
    const sequence=mode==='animation'?assemblyPose(t,hand):null;
    const angle=hand*45*rad,way=vec(Math.sin(angle),0,Math.cos(angle));
    const motion=explode?explodedPose(t):null;
    body.rotation.set(0,single?(hand===1?45:135)*rad:0,sequence?.index||0);
    body.position.set(0,single?-24.8:0,sequence?.hub||0);
    if(option==='rolling'){
      const angle=t*2*Math.PI,spin=race.pose(angle);
      $('At').value=Math.round(t*1000);$('Time').textContent=(360*t).toFixed(0)+'°';
      readout([['Inner ring','Fixed'],['Outer ring',(360*t).toFixed(1)+'°'],['Cage',(spin.cage/rad).toFixed(1)+'°'],['Ball spin',(spin.spin/rad).toFixed(1)+'°']]);
      draw();return;
    }
    for(const {obj,id,idx,kind} of parts){
      if(mode!=='mesh')obj.visible=true;
      obj.position.set(0,0,0);obj.quaternion.identity();obj.scale.set(1,1,1);
      if(cut)continue;
      if(mode==='assembled'&&option==='rim'&&kind==='axle')obj.visible=false;
      if(explode){
        if(stack)obj.visible=kind==='axle';
        else if(single)obj.visible=kind==='roller'&&!idx;
        else obj.visible=option==='full'||kind!=='axle';
        if(!obj.visible)continue;
      }
      if(kind==='screw'){
        const a=-idx*72*rad;
        const delta=sequence?.screws[idx];
        if(delta)obj.visible=delta.visible;
        const phi=delta?.phi??motion?.boltAngle??0;
        obj.rotation.z=phi;
        obj.position.set(-13.6*Math.sin(a)+13.6*Math.sin(phi),13.6*(Math.cos(a)-Math.cos(phi)),delta?.z??motion?.bolt??0);
      }else if(kind==='roller'){
        const a=-hand*idx*40*rad;
        const state=sequence?.rollers[idx];
        const pin=id==='Wheel_pin';
        if(state)obj.visible=pin?state.pin:state.visible;
        const lift=state?state.r:single?0:motion?.lift??0;
        const offset=state?(pin?state.z:id==='Blind_bearing'?-state.blind:id==='Outer_bearing'?state.outer:0):
          motion?(pin?motion.pin:id==='Blind_bearing'?-motion.bearing:id==='Outer_bearing'?motion.bearing:0):0;
        const axis=way.clone().applyAxisAngle(vec(0,0,1),a);
        obj.rotation.z=a;
        if(pin&&(state||motion))obj.rotateOnWorldAxis(axis,state?.phi??motion.pinAngle);
        obj.position.set(0,24.8+lift,0).applyAxisAngle(vec(0,0,1),a)
          .addScaledVector(axis,offset).sub(vec(0,24.8,0).applyQuaternion(obj.quaternion));
      }else if(kind==='body'){
        if(sequence){
          obj.visible=sequence.body&&(id!=='Spider'||t>=78);
          obj.position.z=id==='Rim'?sequence.rim:id==='Spider'?sequence.face:0;
        }else if(motion)obj.position.z=motion.body[id];
      }else if(kind==='axle'){
        if(sequence||motion){
          const state=(sequence||motion).axle[id];
          obj.visible=!!state;
          if(state){
            obj.position.z=state[0]-(sequence?.hub??0);
            obj.rotation.z=state[1]||0;obj.scale.z=state[2]||1;
          }
        }
      }else if(kind==='tool'){
        const tool=sequence.tools[id.replace(/[01]$/,'')];
        obj.visible=!!tool;
        if(tool){
          obj.position.set(...tool.origin);
          obj.rotation.set(0,tool.tilt,tool.angle,'ZYX');
          obj.rotateZ(tool.phi);obj.translateZ(tool.z);
        }
      }
    }
    renderer.shadowMap.needsUpdate=true;
    if(sequence){
      const n=sequence.chapter;
      if(n!==chapter){
        chapter=n;
        $('Options').querySelector('select').value=String(n);
        aim(...sequence.camera);
      }
      labels(sequence.title,sequence.note,sequence.values);
    }
    if(explode||sequence){
      $('At').value=Math.round(t*1000);
      $('Time').textContent=sequence?t.toFixed(2)+' / '+duration+' s':Math.round(100*t)+'%';
    }
    draw();
  }
  function playback(on){
    cancelAnimationFrame(raf);active=on;then=0;
    if(on){
      if(amount>=duration)amount=0;
      raf=requestAnimationFrame(loop);
    }
    $('Play').textContent=on?'Pause':amount>=duration?'Replay':'Play';
  }
  function loop(time){
    if(!active)return;
    const rate=option==='rolling'?.10:mode==='exploded'?.075:Number($('Speed').value);
    if(then)amount=Math.min(duration,amount+Math.min(100,time-then)*rate/1000);
    then=time;pose();
    if(amount>=duration)playback(false);else raf=requestAnimationFrame(loop);
  }
  function reset(){
    if(mode==='cutaway'){
      playback(false);duration=1;amount=0;
      $('Transport').hidden=option!=='rolling';$('At').max=1000;
    }
    assemble();setupSlice();describe();
    shadow.visible=mode==='assembled'&&!['ear','dome'].includes(option);
    $('Photo').textContent=option==='dome'?'FL blind post still':(option==='ear'||['outer','inner'].includes(option))?'FL root still':'FL studio still';
    const root=sections[(hand===-1?'FL':'FR')+'/'+option];
    const step=$('Step');
    const cap=option==='face'||option==='seat';
    const core=mode==='mesh'&&option==='core'||mode==='cutaway'&&['roller','blind','thread','keys'].includes(option);
    const pinView=(mode==='assembled'&&option==='ear')||(mode==='mesh'&&option==='pin');
    const bearing=mode==='cutaway'&&['rolling','bearing'].includes(option);
    $('Stl').hidden=!(cap||core);
    $('Stl').href=core?'/compact/O04.stl':'/compact/Compact-cap.stl';
    $('Stl').textContent=core?'Core STL ↓':'Cap STL ↓';
    $('Tread').hidden=option!=='keys';
    $('Seats').hidden=!core;
    $('Drawing').hidden=!core;
    const showStress=option==='stress';
    $('Station').hidden=showStress;
    $('Stress').hidden=$('StressCsv').hidden=!showStress;
    $('GapCsv').hidden=!['ear','thread','blind','roller','dome','gap'].includes(option);
    $('Photo').hidden=cap||core||bearing||showStress||option==='gap';
    step.hidden=showStress;
    $('Provenance').textContent=showStress?'Linear elastic estimate · E = 1.6 GPa. No impacts, preload or fatigue.':'Nominal CAD dimensions. Verify bearing fits, preload and free rotation on hardware.';
    step.href='/compact/'+(root?.file||(pinView?'O03.step':bearing?'MR52ZZ.step':core?'O04.step':cap?'Compact-cap.step':'TitanBot-AF.zip'));
    step.textContent=root?(option==='inner'?'Inner':'Outer')+' STEP ↓':pinView?'Axle STEP ↓':bearing?'Bearing STEP ↓':core?'Core STEP ↓':cap?'Cap STEP ↓':'Assembly ↓';
    step.title=root?root.file:pinView?'O03 · recessed screw axle':bearing?'MR52ZZ reconstruction':core?'O04 · one-piece roller core':cap?'Compact V2 turbine insert':'Complete Compact V2 STEP archive';
    $('Heading').textContent=showStress?'FR / RL post':positions[station];
    $('Hint').textContent=showStress?'10 N load · Undeformed FE mesh · Drag to orbit':mode==='exploded'?'Drag to orbit · Scroll to zoom · Scrub in either direction':mode==='mesh'?'Tessellation · Drag to orbit · Scroll to magnify':
      mode==='cutaway'?'Section through installed solids · Dimensions in mm':'Drag to orbit · Scroll to zoom · Right-drag to pan';
    locations.forEach(b=>b.setAttribute('aria-pressed',String(station===b.dataset.station)));
    for(const b of $('Options').querySelectorAll('button'))b.setAttribute('aria-pressed',String(b.value===option));
    fit();pose();
    $('Poster').hidden=true;
  }
  function open(key){
    const detail={gap:['cutaway','gap'],stress:['mesh','stress'],rolling:['cutaway','rolling'],dome:['assembled','dome'],bearing:['cutaway','bearing'],keys:['cutaway','keys'],core:['mesh','core'],roller:['cutaway','roller'],thread:['cutaway','thread'],blind:['cutaway','blind'],support:['assembled','ear'],seat:['cutaway','seat'],face:['mesh','face']}[key];
    const finish=key==='preload';
    mode=finish?'animation':detail?.[0]??(tabs.some(b=>b.dataset.wheel===key)?key:'assembled');
    option=detail?.[1]??formats[mode]?.[0][0];
    duration=mode==='animation'?99:1;amount=finish?chapters.at(-3)[0]:mode==='exploded'?1:0;chapter=-1;
    $('Transport').hidden=!['exploded','animation'].includes(mode);$('At').max=1000*duration;
    playback(false);
    tabs.forEach(b=>b.setAttribute('aria-pressed',String(b.dataset.wheel===mode)));
    const host=$('Options');host.replaceChildren();
    if(mode==='animation'){
      const jump=document.createElement('select'),speed=document.createElement('select');
      jump.setAttribute('aria-label','Assembly step');speed.setAttribute('aria-label','Playback speed');speed.id='wheelSpeed';
      chapters.forEach(([at,title],i)=>jump.add(new Option((i+1)+' · '+title,i)));
      for(const v of [.25,.5,1,2,4])speed.add(new Option(v+'×',v));
      speed.value='1';
      jump.onchange=()=>{amount=chapters[+jump.value][0];pose();if(!active)playback(false)};
      host.append(jump,speed);
    }else for(const [v,label] of formats[mode]){
      const b=document.createElement('button');b.textContent=label;b.value=v;
      b.onclick=()=>{option=v;reset()};host.append(b);
    }
    reset();
    if(mode==='animation')playback(true);
  }
  $('Half').onchange=$('Force').onchange=()=>{describe();draw()};
  locations.forEach(b=>b.onclick=()=>{station=b.dataset.station;hand=['FL','RR'].includes(station)?-1:1;reset()});
  tabs.forEach(b=>b.onclick=()=>{if(mode!==b.dataset.wheel)location.hash='wheel-'+b.dataset.wheel});
  $('Fit').onclick=fit;$('Photo').onclick=()=>{location.hash=option==='dome'?'dome-still':option==='ear'||['outer','inner'].includes(option)?'root-still':'wheel-still'};
  $('Play').onclick=()=>playback(!active);
  $('At').oninput=()=>{amount=Number($('At').value)/1000;playback(false);pose()};
  orbit.addEventListener('change',draw);
  new ResizeObserver(resize).observe(stage);
  document.addEventListener('visibilitychange',()=>{if(document.hidden)playback(false)});
  return {open,pause:()=>playback(false)};
}
