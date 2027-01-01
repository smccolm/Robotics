import * as T from 'three';
import {wheelAssets} from '/installed.js';
import {OrbitControls} from '/OrbitControls.js';
import {contact,softboxes} from '/studio_light.js';
import {assemblyPose,chapters,explodedPose,displacement,pitch,engagement,duration as assemblyTime} from '/wheel_sequence.js';
import {postLoads} from '/drop.js';

const $=id=>document.getElementById('wheel'+id);
const tabs=[...document.querySelectorAll('[data-wheel]')];
const locations=[...document.querySelectorAll('[data-station]')];
const positions={FL:'Front left',FR:'Front right',RL:'Rear left',RR:'Rear right'};
const rad=Math.PI/180,vec=(...p)=>new T.Vector3(...p);
const clamp=t=>Math.max(0,Math.min(1,t));
const slow=t=>clamp(t)**2*(3-2*clamp(t));
const formats={
  assembled:[['complete','Mounted'],['rim','Wheel only'],['ear','Roller support'],['dome','Drive side'],['face','Hubcap']],
  cutaway:[['axle','Drive hex'],['bolt','Through screw'],['seat','Cap seat'],['roller','Roller'],['bearing','Bronze sleeve'],['rolling','Sleeve motion'],['keys','Keyways'],['gap','Tread gap'],['blind','Blind seat'],['outer','Pin stop'],['inner','Post root'],['pickup','Pickup']],
  exploded:[['full','All parts'],['wheel','Wheel'],['roller','Roller'],['stack','Carrier']],
  mesh:[['wheel','Wheel'],['rim','Printed rim'],['tread','Silicone'],['core','Resin core'],['pin','Smooth pin'],['face','Hubcap'],['stress','Post stress']],
  drop:[['outer','Outer post'],['inner','Inner post']]
};
let init;
export function startWheels(){return init??=build()}
const rollerPart=k=>['core','silicone','bush','rod'].includes(k);
const carrier=k=>['shaft','nut','magnet','drive'].includes(k);
const across=['axle','bolt','seat','pickup'];

function sectionFrame(option,hand){
  const frame=new T.Matrix4(),back=new T.Plane(vec(0,0,1),0);
  const bounds=[];
  if(across.includes(option))frame.makeRotationY(90*rad);
  else if(option==='keys'){
    frame.makeRotationY(-45*hand*rad).setPosition(0,-24.8,0);
    bounds.push(back);
  }else{
    // The section X axis runs along the smooth pin, outboard to the right.
    frame.makeRotationY((90-45*hand)*rad).setPosition(0,-24.8,0);
    back.constant=6;bounds.push(back);
  }
  return {frame,bounds,back};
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
    const surface=m=>{
      const s=m.clone();s.side=T.FrontSide;s.clippingPlanes=planes;materials.push(s);return s;
    };
    const skin=Array.isArray(finish)?finish.map(surface):surface(finish);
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
      const fill=(face===plane?cut:(skin[0]??skin)).clone();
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
  const {info,load}=await wheelAssets();
  const model=await fetch('/af-model.json').then(r=>r.json());
  if(info.variant!=='P60'||info.model!==model.sha256)throw Error('Wheel and chassis revisions differ.');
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
  function readout(rows){
    $('Readings').replaceChildren(...rows.map(([label,v])=>{
      const row=document.createElement('div'),value=document.createElement('b');
      value.textContent=v;row.append(label,value);return row;
    }));
  }
  function labels(title,text,rows){
    $('Phase').textContent=title;$('Note').textContent=text;readout(rows);
  }

  const live=new T.Group(),driver=new T.Group();
  scene.add(live,driver);
  const sleeve=m('#cfa360',.64,.3),paint=m(info.field,.09,.22);
  const materials={},cross={};
  for(const [kind,color] of Object.entries(info.colors)){
    const surface=m(color,info.metal.includes(kind)?.76:.03,kind==='silicone'?.54:.31);
    materials[kind]=kind==='face'?[surface,paint]:kind==='bush'?sleeve:surface;
    const cut={core:'#83bedb',rim:'#6388b2',drive:'#3aabac',silicone:'#418077',
      face:info.colors.face,bush:'#ebb956',rod:'#c5d4e1',magnet:'#e6936d',nut:'#d49e68'};
    cross[kind]=m(cut[kind]||'#ccd1d7',.08,.55);
  }
  const meshInk=new T.MeshBasicMaterial({color:'#72ebde',wireframe:true,transparent:true,
    opacity:.28,depthWrite:false,polygonOffset:true,polygonOffsetFactor:-1});
  const steel=m('#bccbd6',.85,.26),grip=m('#e18c38',.17,.37);
  function tool(radius,z0,z1,n,material){
    const geo=new T.CylinderGeometry(radius,radius,z1-z0,n);
    geo.rotateX(Math.PI/2);geo.rotateZ(Math.PI/2);
    const obj=new T.Mesh(geo,material);
    obj.position.z=(z1+z0)/2;driver.add(obj);return obj;
  }
  // 1.46 mm across flats in a nominal 1.50 socket.
  tool(1.46/Math.sqrt(3),15.02,20,6,steel);
  tool(1.35,20,36,48,steel);
  tool(3.8,36,55,48,grip);
  const mark=new T.Mesh(new T.BoxGeometry(.9,.45,17),m('#142131'));
  mark.position.set(0,3.73,45.5);driver.add(mark);
  const witness=new T.Mesh(new T.BoxGeometry(.9,3.55,.09),mark.material);
  witness.position.set(0,1.78,55);driver.add(witness);
  driver.visible=false;
  let mode,option,hand=-1,station='FL',items=[],section,amount=0,duration=1,span=85,chapter=-1;
  let active=false,then=0,raf,requested,analysis,analysisRequest;
  const origin=[0,0,0],front=[.42,.23,1],square=[0,0,1],side=[1,.28,.49];
  const slice=$('Slice'),at=$('At');
  function draw(){
    if($('Viewport').closest('section').hidden)return;
    if(live.visible)section?.update(cam,+slice.value);
    renderer.render(scene,cam);
  }
  function fit(){
    if(mode==='drop'||option==='stress')return aim([.4,.46,1],[0,22.3,11],17);
    if(mode==='animation'){
      if(chapter>=7&&chapter<=9){
        const a=(chapter-7)*2*Math.PI/3;
        return aim([.36,.27,1],[-13.55*Math.sin(a),13.55*Math.cos(a),17],29);
      }
      return aim(...(chapter<=1?[[.95,.38,-.74],[0,0,-44],120]:
        chapter===2?[[.3,.45,1],origin,178]:chapter<=4?[front,[0,0,8],chapter===3?185:140]:
        chapter===5?[side,[0,0,4],168]:chapter===6?[side,[0,0,41],188]:[front,origin,91]));
    }
    if(mode==='cutaway'){
      const focus={axle:[[0,0,0],91],bolt:[[2,13.55,0],38],seat:[[14.3,11,0],17],
        roller:[origin,43],keys:[origin,16],bearing:[[11.4,0,0],11],rolling:[[11.4,0,0],11],
        blind:[[-13.7,0,0],12],outer:[[13.9,0,0],13],gap:[[0,-5.8,0],13],
        inner:[[-13,-3,0],18],pickup:[[-13,0,0],19]}[option];
      return aim(square,...focus);
    }
    if(mode==='exploded')return aim(...({roller:[side,[hand*10,24.8,10],91],
      stack:[side,[0,0,-51],108],wheel:[side,[0,0,40],216],full:[side,[0,0,15],252]}[option]));
    const focus={face:[front,[0,0,15],84],dome:[[.35,.22,-1],[0,0,-8],86],
      ear:[[hand*.65,.64,1],[hand*10,24,11],19],tread:[front,[0,24.8,0],39],
      core:[front,[0,24.8,0],37],pin:[front,[0,24.8,0],40],rim:[front,origin,84]};
    aim(...(focus[option]||[front,origin,92]));
  }
  function show(p){
    const {kind:k,index:i}=p;
    if(mode==='mesh'){
      if(option==='wheel')return true;
      return k===({rim:'rim',face:'face',tread:'silicone',core:'core',pin:'rod'}[option])&&!i;
    }
    if(mode==='exploded')return option==='full'||(option==='roller'?rollerPart(k)&&!i:
      option==='stack'?carrier(k):!carrier(k));
    if(mode==='assembled'){
      if(option==='rim')return k!=='shaft';
      if(option==='face')return k==='face';
      if(option==='ear')return k==='rim'||(rollerPart(k)&&!i);
      return true;
    }
    if(mode==='cutaway'){
      if(across.includes(option))return !rollerPart(k);
      if(rollerPart(k))return !i;
      return !['keys','bearing','rolling'].includes(option)&&['rim','face'].includes(k);
    }
    return mode==='animation';
  }
  function populate(){
    section?.dispose();section=null;live.clear();body.clear();items=[];
    const cut=mode==='cutaway',study=mode==='drop'||option==='stress';
    body.visible=!cut&&!study;live.visible=renderer.localClippingEnabled=cut;
    driver.visible=false;
    if(study)return;
    const solids=[],frame=cut?sectionFrame(option,hand).frame:null;
    for(const p of info.parts[info.stations[station]]){
      if(!show(p))continue;
      const geo=load(p.key),finish=materials[p.kind];
      const matrix=new T.Matrix4().set(...p.pose,0,0,0,1);
      if(cut)matrix.premultiply(frame);
      const obj=new T.Mesh(geo,finish);
      obj.name=p.name;obj.castShadow=obj.receiveShadow=mode==='assembled';
      matrix.decompose(obj.position,obj.quaternion,obj.scale);obj.updateMatrix();
      items.push({p,obj,matrix});
      if(cut)solids.push({geo,finish,cut:cross[p.kind],source:obj,trim:!across.includes(option)});
      else{
        body.add(obj);
        if(mode==='mesh')obj.add(new T.Mesh(geo,meshInk));
      }
    }
    if(cut)section=clippedSection(live,solids,option,hand);
    renderer.shadowMap.needsUpdate=true;
  }
  const ranges={axle:18,bolt:2.26,seat:6,roller:5.18,bearing:2,rolling:1.95,
    keys:11.9,blind:3,outer:3,gap:4,inner:4,pickup:2.5};
  function setOffset(){
    const text=(+slice.value).toFixed(2)+' mm';
    $('Offset').textContent=text;slice.setAttribute('aria-valuetext',text);draw();
  }
  slice.oninput=setOffset;
  $('Center').onclick=()=>{slice.value=0;setOffset()};
  function describe(){
    const k=option;
    if(mode==='assembled')labels('P60 · '+positions[station],
      ({ear:'The smooth pin sits in a blind rear seat. The front plate closes the opposite end.',
       dome:'The 18 mm hex transfers torque. A single diametric magnet fits inside the drive, behind the hex face.',
       face:'Nine integral stops on the back capture the pins. The satin black vanes surround a polished black center.'})[k]||
       'Nine keyed silicone rollers run on paired bronze sleeves. Three recessed screws clamp the one-piece rim and black turbine plate to the drive flange.',
       [['Hand',info.stations[station]],['Wheel mass',info.inertia.assembly_g.toFixed(2)+' g'],
        ['Pin','Ø2 × 30 mm'],['Rollers','9 × '+(hand>0?'+':'−')+'45°'],['Hardware','3 × M2 × 25']]);
    if(mode==='cutaway'){
      const spec={
        axle:['Carrier and drive hex','The printed carrier bonds to the motor shaft. Its hex registers in the rim.','Hex across flats','18 / 18.28 mm'],
        bolt:['Clamping screw','The head bears on the front plate. The steel nut seats inside a rear pocket. Threads use major diameter.','Recess','1.00 mm'],
        seat:['Plate register','The shoulder seats on the rim. The three screws remain accessible through the face.','Head pocket','Ø4.54 mm'],
        roller:['Roller section','Blue resin carries the green overmould and bronze sleeves. The steel pin remains fixed.','End float','0.30 mm total'],
        bearing:['Plain bearing','The bronze sleeve projects 0.20 mm beyond the printed shoulder.','ID × OD × length','2 × 4 × 3 mm'],
        rolling:['Sleeve motion','The sleeve, tread and core rotate together around the smooth axle.','Axle','Ø2 mm'],
        keys:['Anti-slip keys','Slide the 2 mm section along the roller to see where the silicone locks into the core.','Rounded grooves','6'],
        outer:['Outer stop','The tooth on the back of the hubcap blocks withdrawal of the smooth pin.','End gap','0.18 mm'],
        blind:['Blind seat','The inner post has a closed socket. The steel pin slides in from the opposite side.','End gap','0.18 mm'],
        inner:['Post root','The post grows directly from the printed rim wall.','Root blend','R0.50 mm'],
        gap:['Tread clearance','The centered tread clears the rotating body. Inspect the full range with the section slider.','Minimum at end float','1.27 mm'],
        pickup:['Hub pickup','The 9042 slides in through the hex. A 2.85 mm resin web separates it from the shaft. The fixed TMAG5273 reads the rotating field.','Magnet','6 × 2.5 mm']
      }[k];
      labels(spec[0],spec[1],[[spec[2],spec[3]],['Section','Millimeters']]);
    }
    if(mode==='mesh'&&k!=='stress')labels('P60 · triangulation','The same indexed STEP surfaces drive this view, the studio renders and both driving modes.',
      [['Pieces shown',items.length],['Triangles',items.reduce((a,e)=>a+e.obj.geometry.index.count/3,0).toLocaleString()]]);
    if(mode==='exploded')labels('P60 · separation',
      k==='roller'?'The pin withdraws on its own axis. The two bronze sleeves leave their seats after the roller clears the posts.':
      'The screws clear the plate before the pins withdraw. The rollers then lift radially. The 9042 slides out through the hex to show its fit before bonding.',
      [['Parts shown',items.length],['Roller core','Overmould stays attached']]);
  }

  function pose(){
    const animated=mode==='animation',study=mode==='drop'||option==='stress';
    if(study){
      analysis.paint(amount);
    }else if(mode==='exploded'||animated){
      const state=animated?assemblyPose(amount):explodedPose(amount);
      // In the isolated roller view the cassette is already clear of the rim.
      if(!animated&&option==='roller'){
        state.rollers=0;
        state.pins.fill(39*slow(amount/.65));state.bushes=8*slow((amount-.65)/.35);
      }
      driver.visible=!!state.driver;
      for(const {obj,matrix,p} of items){
        matrix.decompose(obj.position,obj.quaternion,obj.scale);
        const [x,y,z,angle]=displacement(p,state);
        obj.position.x+=x;obj.position.y+=y;
        if(p.kind==='rod'||p.kind==='bush')obj.translateZ(z);
        else obj.position.z+=z;
        if(p.kind==='screw'){
          obj.rotateZ(angle);
          if(state.driver?.index===p.index){
            driver.quaternion.copy(obj.quaternion);
            driver.position.copy(obj.position);driver.position.z+=state.driver.lift;
          }
        }
      }
      if(animated){
        if(chapter!==state.chapter){
          chapter=state.chapter;
          const [,name,note]=chapters[chapter];
          $('Options').querySelector('select').value=String(chapter);
          labels(name,note,[['Operation',(chapter+1)+' / '+chapters.length]]);
          fit();
        }
        if(state.driver){
          const z=state.screws[state.driver.index];
          readout([['Screw',state.driver.index+1],['Pitch',pitch.toFixed(2)+' mm'],['Turns',((engagement-z)/pitch).toFixed(2)+' / '+(engagement/pitch).toFixed(3)]]);
        }
      }
    }else if(mode==='cutaway'&&option==='rolling'){
      for(const {obj,matrix,p} of items){
        matrix.decompose(obj.position,obj.quaternion,obj.scale);
        if(p.kind!=='rod')obj.rotateZ(amount*2*Math.PI);
        obj.updateMatrix();
      }
    }
    if(!$('Transport').hidden){
      at.value=Math.round(amount*1000);
      $('Time').textContent=animated?amount.toFixed(2)+' / '+duration+' s':mode==='drop'?
        analysis.time(amount):Math.round(amount*100)+'%';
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
    const rate=mode==='animation'?Number($('Speed').value):mode==='drop'?.22:.12;
    if(then)amount=Math.min(duration,amount+Math.min(150,time-then)*rate/1000);
    then=time;pose();
    if(amount>=duration)playback(false);else raf=requestAnimationFrame(loop);
  }
  function reset(){
    playback(false);
    const isDrop=mode==='drop',study=isDrop||option==='stress',cut=mode==='cutaway';
    chapter=-1;
    analysis?.hide();
    if(study)analysis.show(isDrop,option);
    $('Heading').textContent=study?(isDrop?'P60 · 20 cm impact':'P60 · post loads'):positions[station]+' · P60';
    $('Station').hidden=study;
    $('Impact').hidden=$('History').hidden=!isDrop;
    $('Stress').hidden=option!=='stress';
    $('Field').hidden=$('StressCsv').hidden=!study;
    $('Section').hidden=!cut;$('Hint').hidden=cut;
    $('Hint').textContent=study?'Printed resin · Elastic estimate · Averaged surface stresses':'Drag to orbit · Scroll to zoom · Right-drag to pan';
    $('Transport').hidden=!['animation','exploded','drop'].includes(mode)&&option!=='rolling';
    $('Provenance').textContent=study?'First-contact estimate only. Peak stress remains mesh-sensitive. No impact rating.':
      'P60 · Nominal CAD. Check printed fits and runout before driving.';
    const handed=info.stations[station];
    const part=({bolt:'screw',seat:'face-'+handed,outer:'face-'+handed,blind:'rim-'+handed,inner:'rim-'+handed,core:'core',pin:'rod',tread:'silicone',keys:'core',bearing:'bush',rolling:'bush',pickup:'magnet',
      dome:'drive',face:'face-'+handed,rim:'rim-'+handed,ear:'rim-'+handed})[option];
    const step=$('Step');
    step.href='/p60/'+(part?'parts/'+part:'P60-'+handed)+'.step';
    step.textContent=(part?part.split('-')[0]:'Assembly')+' STEP ↓';step.hidden=study;
    const stl=part&&['rim','core','face','drive'].includes(part.split('-')[0]);
    $('Stl').hidden=!stl;
    if(stl)$('Stl').href='/p60/parts/'+part+'.stl';
    $('Photo').hidden=study;
    $('Photo').textContent=option==='dome'?'Drive side still':option==='face'?'Hubcap still':'FL studio still';
    $('GapCsv').hidden=study;
    $('GapCsv').href='/p60/'+handed+'-tread.csv';
    locations.forEach(b=>b.setAttribute('aria-pressed',String(station===b.dataset.station)));
    for(const b of $('Options').querySelectorAll('button'))b.setAttribute('aria-pressed',String(b.value===option));
    if(cut){
      slice.min=-ranges[option];slice.max=ranges[option];slice.value=0;
      if(option==='rolling')amount=0;
    }
    populate();describe();shadow.visible=mode==='assembled'&&!['ear','face'].includes(option);
    if(mode!=='animation')fit();
    if(cut)setOffset();
    pose();$('Poster').hidden=true;
  }
  async function open(key){
    requested=key;playback(false);
    const detail=key.startsWith('mesh-')?['mesh',key.slice(5)]:{gap:['cutaway','gap'],stress:['mesh','stress'],rolling:['cutaway','rolling'],dome:['assembled','dome'],
      pickup:['cutaway','pickup'],bearing:['cutaway','bearing'],keys:['cutaway','keys'],core:['mesh','core'],roller:['cutaway','roller'],
      thread:['cutaway','bolt'],blind:['cutaway','blind'],support:['assembled','ear'],seat:['cutaway','seat'],
      face:['assembled','face'],preload:['animation','screws']}[key];
    if(['stress','drop'].includes(key)&&!analysis){
      analysisRequest??=postLoads(scene,info,$,labels,t=>{amount=t;playback(false);pose()});
      try{analysis=await analysisRequest}
      catch(e){$('Hint').hidden=false;$('Hint').textContent=e.message;analysisRequest=null;return}
      if(requested!==key)return;
    }
    mode=detail?.[0]??(tabs.some(b=>b.dataset.wheel===key)?key:'assembled');
    option=detail?.[1]??formats[mode]?.[0][0];
    duration=mode==='animation'?assemblyTime:1;amount=key==='preload'?41:['exploded','drop'].includes(mode)?1:0;
    at.max=1000*duration;
    tabs.forEach(b=>b.setAttribute('aria-pressed',String(b.dataset.wheel===mode)));
    const host=$('Options');host.replaceChildren();
    if(mode==='animation'){
      const jump=document.createElement('select'),speed=document.createElement('select');
      jump.setAttribute('aria-label','Assembly step');speed.setAttribute('aria-label','Playback speed');speed.id='wheelSpeed';
      chapters.forEach(([start,title],i)=>jump.add(new Option((i+1)+' · '+title,i)));
      for(const v of [.25,.5,1,2,4])speed.add(new Option(v+'×',v));
      speed.value='1';speed.onchange=()=>{then=0};
      jump.onchange=()=>{amount=chapters[+jump.value][0];pose();if(!active)playback(false)};
      host.append(jump,speed);
    }else for(const [v,label] of formats[mode]){
      const b=document.createElement('button');b.textContent=label;b.value=v;
      b.onclick=()=>{if(v==='stress')location.hash='wheel-stress';else if(option==='stress')location.hash='wheel-'+(v==='wheel'?'mesh':'mesh-'+v);else{option=v;reset()}};
      host.append(b);
    }
    reset();
    if(mode==='animation')playback(true);
  }
  locations.forEach(b=>b.onclick=()=>{station=b.dataset.station;hand=['FL','RR'].includes(station)?-1:1;reset()});
  tabs.forEach(b=>b.onclick=()=>{location.hash='wheel-'+b.dataset.wheel});
  $('Fit').onclick=fit;
  $('Photo').onclick=()=>{location.hash=option==='dome'?'dome-still':option==='face'?'root-still':'wheel-still'};
  $('Play').onclick=()=>playback(!active);
  at.oninput=()=>{amount=Number(at.value)/1000;playback(false);pose()};
  orbit.addEventListener('change',draw);
  new ResizeObserver(resize).observe(stage);
  document.addEventListener('visibilitychange',()=>{if(document.hidden)playback(false)});
  return {open,pause:()=>playback(false)};
}
