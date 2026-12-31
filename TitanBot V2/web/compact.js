import {heatView} from '/heat.js';
import {connectorView} from '/xh.js';
import {sonarView} from '/sonar.js';
import {servoScope} from '/aj_scope.js';
import * as T from 'three';
import {OrbitControls} from '/OrbitControls.js';
import {driveView} from '/compact_drive.js';
import {cradleView} from '/cradle.js';
import {timingView} from '/timing.js';
import {driverView} from '/drivers.js';
import {sensorView} from '/imu.js';
import {antennaView} from '/coax.js';
import {panView} from '/pan.js';

const $=id=>document.getElementById(id);
const all=query=>Array.from(document.querySelectorAll(query));
const views={
  timing:['Control timing','Compare the two firmware builds with the same simulated inputs. The amber line marks the deadline. Times are relative to the start of one control scan.',
    [0,0,100],[0,0,0],140,[]],
  drivers:['Motor drivers','Pololu 2130 · Select a pin to follow its connection. Other deck components are hidden. Both drivers share one fault line.',
    [85,-16,101],[65,14,48],38,[]],
  imu:['Motion sensors','Pololu MinIMU-9 v6 on the revised AF01 deck. Select a connection to follow it through the spacer. Nearby components are hidden.',
    [-68,60,89],[-35.7,20.6,48],45,[]],
  plugs:['Deck connectors','Inspect the mating face and pin order. Each header is shown upright on a small board section. The robot uses seven below the deck and three above.',
    [0,-55,31],[0,0,8],37,[]],
  sonar:['Front sonar','Compare two simulated approaches to marker 01. Zero forward reading means the receiver cannot confirm a clear path.',
    [0,0,100],[0,0,0],140,[]],
  feed:['Antenna cable','B12 runs from the controller socket to the rear antenna mount. The top plate, aerial and other leads are hidden.',
    [-80,-77,240],[-75,0,55],145,[]],
  camera:['Pan camera','The board slides into two printed guides after the hub screw is seated. Pan the head or move the jaws to check the view through the tilted lens.',
    [252,-84,156],[100,-5,121],119,[]],
  heat:['Regulator heat','How much heat remains after the actuator rail shuts down? Compare the two AG01 boards on the same deck.',
    [0,0,100],[0,0,0],140,[]],
  scope:['Servo scope','Simulated voltage at the pan servo. The change splits 1.5 A to PAN and 0.75 A to each jaw. Compare the deck capacitors or the extra bypass at each servo.',
    [0,0,100],[0,0,0],140,[]],
  tap:['Servo tap','Right jaw · CH2. A small board bridges the existing red and black wires at the servo. The blue signal wire passes alongside.',
    [151,-38,70],[127.7,-21,48],21,[['Capacitor','T598B226M010ATE070'],['Rated','22 µF · 10 V'],['Board','5.4 × 6.2 × 0.8 mm']]],
  reservoir:['Servo capacitors','C4 and C5 sit on the underside of the deck ahead of the servo cutoff. Silver marks the negative leads. Lower drive parts are hidden.',
    [65,-51,-105],[48.5,0,42],44,[['Part','6SEPC560MW'],['Nominal','2 × 560 µF'],['Rated','6.3 V']]],
  mount:['Motor mount','A printed cradle locates the gearbox by its molded boss. Use both full-width holes. Leave the thin tab beyond the shaft free. Fit the wheel after securing the motor.',
    [-15,193,93],[81,30,19],132,[['Motor','Adafruit 3777'],['Bore spacing','17.6 mm'],['Fasteners','M2.5 × 30 mm']]],
  cooler:['Logic cooler','One gram of aluminum above the 5 V regulator. The four vented walls print with the upper tray. Drag the slider to lift them clear.',
    [-124,-61,83],[-98.8,-22.15,59.5],60,[['Sink','10 × 10 × 6.5 mm'],['Side gap','1.40 mm'],['Overhead gap','3.65 mm']]],
  power:['Power converters','AG01-S and AG01-L share one PCB layout. The center board powers the motors. Voltage and temperature limits still need bench testing.',
    [-190,-59,190],[-98,0,54],106,[['Servo target','5.22 V'],['Motor rail','3.30 V'],['Logic target','5.02 V']]],
  drive:['Drive simulation','Escape stops the drive. After checking the jaws, choose 50 g pickup to watch the loaded fingers. The test ends in link loss.',
    [-410,-610,475],[0,0,53],630,[]],
  built:['Compact chassis','The controller plugs directly into the upper deck. One printed guard protects both switches. All four wheel assemblies retain their AE geometry.',
    [-285,-480,263],[6,0,67],405,[['Rear extension','90 → 21 mm'],['Controller height','−15.6 mm'],['Upper deck','285 × 86 mm'],['Conductor length','14.06 → 3.51 m']]],
  guard:['Rear controls','Four through-bolts clamp the guard to a local stiffener. Toggle the levers to inspect the nominal power path.',
    [-233,-77,188],[-132,0,60],110,[['Guard body','10.5 g estimate'],['Travel','25°'],['Guard width','78 mm']]],
  service:['Harness access','Upper modules and their leads hidden. Trace a net to see the board connections and the associated flying leads. Copper is projected onto the top face.',
    [-56,-155,515],[-9,0,48],350,[['Old routes mapped','144 / 144'],['Mating XH ports','10'],['Local sensor pairs','10']]],
  under:['Lower connections','Deck viewed from below with the lower chassis removed. The motor pairs, encoders and sonar unplug from this side.',
    [-30,-158,-440],[-7,0,44],345,[['Motor ports','4 × 2 pins'],['Encoder ports','2 × 4 pins'],['Sonar','4 pins']]],
  deck:['Control deck','Top tracks are amber, bottom tracks cyan, inner signals violet. Open KiCad to see the filled VS, V5 and ground planes.',
    [-10.5,-.01,500],[-10.5,0,46],324,[['PCB thickness','1.6 mm'],['Copper layers','4'],['Plated contact pads','264']]]
};
let init;
export function start(){return init??=mount()}

async function mount(){
  const view=$('afView'),scene=new T.Scene(),cam=new T.OrthographicCamera(-1,1,1,-1,.1,3000);
  cam.up.set(0,0,1);
  const renderer=new T.WebGLRenderer({antialias:true,alpha:true});
  renderer.setPixelRatio(Math.min(devicePixelRatio,2));
  view.appendChild(renderer.domElement);
  const orbit=new OrbitControls(cam,renderer.domElement);
  orbit.minZoom=.35;
  orbit.maxZoom=18;
  orbit.zoomToCursor=true;
  let pan=null;
  const draw=()=>{if(!$('compact').hidden){pan?.capture();renderer.render(scene,cam)}};
  orbit.addEventListener('change',draw);
  let width=405,id='built';
  function resize(){
    const w=view.clientWidth,h=view.clientHeight;
    if(!w||!h)return;
    const scale=id==='cooler'?.73+.016*( $('auHeight').disabled?0:+$('auHeight').value ):id==='deck'?.43:.6;
    const ratio=w/h,u=Math.max(width,width*ratio*scale)/2;
    Object.assign(cam,{left:-u,right:u,top:u/ratio,bottom:-u/ratio});
    renderer.setSize(w,h);
    cam.updateProjectionMatrix();draw();
  }
  new ResizeObserver(resize).observe(view);
  scene.add(new T.HemisphereLight(0xf5f9ff,0xa4b9ca,1.5));
  for(const [x,y,z,p,c] of [[-2,-3,6,2.15,0xfff3df],[2,3,2,1.65,0xc7dfff],[-1,0,-1,.65,0xd0dbff]]){
    const light=new T.DirectionalLight(c,p);
    light.position.set(x,y,z);
    scene.add(light);
  }
  async function read(path,kind='json'){
    const r=await fetch('/'+path);if(!r.ok)throw Error(path);return r[kind]();
  }
  const [data,buf,wires,routes,world,motion]=await Promise.all([read('af-model.json'),read('compact/compact.bin','arrayBuffer'),read('af-wires.json'),read('af-routes.json'),read('world'),read('am-motion.json')]);
  views.camera[5]=[['Travel','±'+motion.frames.at(-1).deg+'°'],['Pitch',motion.pitch+'° down'],
    ['Minimum bend',motion.metrics.bend_mm.toFixed(2)+' mm'],['Lead separation',motion.metrics.pair_mm.toFixed(2)+' mm']];
  const displayHeat=heatView();
  const displayTiming=timingView(read);
  const displayRange=sonarView(await read('ar-drive.json'),()=>show('drive'));
  const displayScope=servoScope(await read('aj-scope.json'),await read('ak-scope.json'));
  const chassis=new T.Group();
  scene.add(chassis);
  const parts=[];
  let underside=false;
  const groups={},levers={},leads=[],traces=[],mats=new Map();
  function mat(color,metal=false){
    const key=color+metal;
    if(!mats.has(key))mats.set(key,new T.MeshStandardMaterial({color,roughness:metal?.32:.54,metalness:metal?.41:.035,side:T.DoubleSide}));
    return mats.get(key);
  }
  for(const [name,group,color,count,size,lo,step,off,idx] of data.parts){
    const p=new Float32Array(count*3),q=new Uint16Array(buf,off,p.length);
    for(let i=0;i<p.length;i++)p[i]=lo[i%3]+q[i]*step[i%3];
    const geo=new T.BufferGeometry();
    geo.setAttribute('position',new T.BufferAttribute(p,3));
    geo.setIndex(new T.BufferAttribute(new (count<65536?Uint16Array:Uint32Array)(buf,idx,size),1));
    geo.computeVertexNormals();
    const item=new T.Mesh(geo,mat(color,/lever|nut|Pillar|M[1-4]x|bolt|screw|washer|bushing|Axle|Post/.test(name)));
    if(/^AQ_(lands|toes|headers|shield|socket|pin|plug|crimp|ferrule)$/.test(name))item.material=mat(color,true);
    if(/^(Pin_|Terminal_|Core_)/.test(name))item.material=mat(color,true);
    if(name==='AU02')item.material=new T.MeshStandardMaterial({color:'#bcc2cb',roughness:.48,metalness:.43});
    if(name.includes('/TT_housing'))item.material=mat('#efb41f');
    if(name.includes('/TT_motor_can')||name.startsWith('AH_'))item.material=mat('#bfc4ca',true);
    item.name=name;
    parts.push(item);
    if(/^AK_.*_(tab_|joint_|fillet_|barrel|C1_|J1_|positive)/.test(name))item.material=mat(color,true);
    if(!groups[group]){groups[group]=new T.Group();chassis.add(groups[group])}
    if(name.endsWith('_lever')){
      const sw=name.split('_')[0],pivot=new T.Group();
      pivot.position.set(-142.5,sw==='MAIN'?-19:19,65.39);
      item.position.copy(pivot.position).multiplyScalar(-1);
      pivot.add(item);levers[sw]=pivot;
      groups[group].add(pivot);
    }else groups[group].add(item);
  }
  // A rotation-minimising frame on the physical jacket centreline avoids
  // interpolation through nearby components on a tight bend.
  for(const w of wires){
    const pts=(w.jacket||w.outer||w.points).map(p=>new T.Vector3(...p));
    const path=new T.CurvePath();
    pts.slice(1).forEach((p,i)=>path.add(new T.LineCurve3(pts[i],p)));
    const mesh=new T.Mesh(new T.TubeGeometry(path,Math.max(24,Math.ceil(w.mm*3)),w.r,9,false),mat(w.color));
    chassis.add(mesh);leads.push([mesh,w]);
  }
  const select=$('afNet'), contacts={};
  function conductor(net,geom,color,order=1){
    const mesh=new T.Mesh(geom,new T.MeshBasicMaterial({color,depthTest:false,depthWrite:false,transparent:true}));
    mesh.renderOrder=order;
    scene.add(mesh);traces.push([mesh,net]);return mesh;
  }
  for(const [k,[net,x,y,d,h]] of Object.entries(data.pads)){
    if(net)(contacts[net]??=[]).push(k);
    const ring=new T.RingGeometry(h/2,d/2,24);
    const pad=new T.Mesh(ring,mat('#e9b958',true));
    pad.position.set(x,y,46.02);groups.deck.add(pad);
    conductor(net,ring,0xffebbd,3).position.copy(pad.position);
  }
  for(const r of routes){
    for(let i=1;i<r.path.length;i++){
      const [x,y,l]=r.path[i-1],[u,v,m]=r.path[i];
      if(l!==m){
        conductor(r.net,new T.RingGeometry(.25,.51,16),0xfafafa,2).position.set(x,y,46.05);continue;
      }
      const t=conductor(r.net,new T.PlaneGeometry(Math.hypot(x-u,y-v)+r.width*.4,r.width),[0xfab059,0x55cfea,0xc791ff][l]);
      t.position.set((x+u)/2,(y+v)/2,46.04);t.rotation.z=Math.atan2(v-y,u-x);
    }
  }
  for(const net of [...new Set([...Object.keys(contacts),...wires.map(w=>w.net)])].sort())select.add(new Option(net,net));
  const mountView=cradleView(scene,chassis,draw,mat,inboard=>{
    if(inboard==='holes'){
      width=111;cam.position.set(81,240,13);
      orbit.target.set(81,25.5,13);cam.zoom=1;orbit.update();resize();return;
    }
    if(inboard==='fork'){
      const hand=$('ahStation').value.endsWith('L')?1:-1;
      const sx=$('ahStation').value.startsWith('F')?1:-1;
      width=111;cam.position.set(81+sx*hand*86,25.5-hand*174,103);
      orbit.target.set(81+sx*hand*7,25.5,30);cam.zoom=1;orbit.update();resize();return;
    }
    if(inboard==='sort'){
      width=110;cam.position.set(81,86,171);
      orbit.target.set(81,25.5,15);cam.zoom=1;orbit.update();resize();return;
    }
    if(inboard==='bores'){
      width=58;cam.position.set(81,240,17.4);
      orbit.target.set(81,25.5,17.4);cam.zoom=1;orbit.update();resize();return;
    }
    if(inboard==='holder'){
      width=90;cam.position.set(-103,-81,85);
      orbit.target.set(81,2,17.4);cam.zoom=1;orbit.update();resize();return;
    }
    if(inboard==='nuts'){
      width=55;cam.position.set(150,-183,55);
      orbit.target.set(81,11,17.4);cam.zoom=1;orbit.update();resize();return;
    }
    const tool=inboard==='tool';
    width=tool?270:132;
    if(tool)cam.position.set(-215,143,99);
    else cam.position.set(-15,inboard?-160:193,inboard?117:93);
    orbit.target.set(81,tool?86:30,tool?13:inboard?28:19);cam.zoom=1;orbit.update();resize();
  });
  pan=panView(scene,renderer,groups.roof,parts,leads,motion,draw,reverse=>{
    width=reverse?99:119;
    cam.position.set(...(reverse?[-42,-85,146]:views.camera[2]));
    orbit.target.set(...(reverse?[101,-6,122]:views.camera[3]));
    cam.zoom=1;orbit.update();resize();
  });
  const plugs=connectorView(scene,parts,leads,await read('as-fit.json'),draw,(position,target,span)=>{
    width=span;cam.position.set(...position);orbit.target.set(...target);
    cam.zoom=1;orbit.update();resize();
  });
  const drivers=driverView(scene,parts,mat,data.pads,await read('aw-scope.json'),await read('aw-pins.csv','text'),draw,(position,target,span)=>{
    width=span;cam.position.set(...position);orbit.target.set(...target);
    cam.zoom=1;orbit.update();resize();
  });
  const sensors=sensorView(scene,parts,mat,data.pads,await read('av-sensors.json'),draw,(position,target,span)=>{
    width=span;cam.position.set(...position);orbit.target.set(...target);
    cam.zoom=1;orbit.update();resize();
  });
  const feed=antennaView(chassis,leads,groups.roof,await read('aq-feed.json'),draw,(position,target,span)=>{
    width=span;cam.position.set(...position);orbit.target.set(...target);
    cam.zoom=1;orbit.update();resize();
  });
  const run=driveView(scene,chassis,groups.drive,world,draw,pan,(wide)=>{
    width=wide?3160:630;
    cam.zoom=1;cam.position.set(-410,-610,wide?1590:475);
    orbit.target.set(0,0,wide?0:53);
    orbit.update();resize();
  });
  let main=false,drive=false;
  function switches(){
    for(const [button,state,name,l,r] of [['afMain',main,'MAIN','Main on','Main off'],['afCut',drive,'CUT','Drive on','Drive cut']]){
      $(button).setAttribute('aria-pressed',String(state));$(button).textContent=state?l:r;
      levers[name].rotation.y=state?0:-25*Math.PI/180;
    }
    $('afState').textContent='Switch preview only. '+(main?(drive?'Actuator supply requested. Permissive logic still applies.':'Logic powered. Motor and servo supply open.'):'Main open. Downstream supplies off.');
    draw();
  }
  $('afMain').onclick=()=>{main=!main;switches()};
  $('afCut').onclick=()=>{drive=!drive;switches()};
  function trace(){
    const net=select.value;
    for(const [m,n] of traces)m.visible=net?n===net:id==='deck';
    for(const [m,w] of leads)m.visible=id==='tap'?w.group==='JAW_R':net?w.net===net:id!=='deck'&&id!=='cooler'&&id!=='power'&&id!=='reservoir'&&
      (id!=='service'||!['RF','FAN','CAM','PAN','BLE'].includes(w.group))&&
      (id!=='under'||['FL','FR','RL','RR','BAT','PING','ENCF','ENCR'].includes(w.group));
    const paths=wires.filter(w=>w.net===net).map(w=>w.start+' → '+w.end);
    $('afPins').textContent=net?[...(contacts[net]||[]),...paths].join('  ·  '):'';
    $('afPins').hidden=!net;
    if(id!=='mount')$('afHint').textContent=net?net+'  /  '+(contacts[net]?.length||0)+' pads  ·  '+paths.length+' leads':'Drag to orbit   ·   Scroll to zoom   ·   Right-drag to pan';
    draw();
  }
  const cutaway=new T.Group();
  chassis.add(cutaway);cutaway.visible=false;
  const sectionData=await read('au-section.json');
  for(const [name,{v,t}] of Object.entries(sectionData)){
    const geo=new T.BufferGeometry();
    geo.setAttribute('position',new T.Float32BufferAttribute(v,3));
    geo.setIndex(t);geo.computeVertexNormals();
    const m=new T.Mesh(geo,mat({wall:'#df8322',AF07:'#b89f78',AF01:'#164f47'}[name]));
    m.castShadow=m.receiveShadow=true;
    m.name=name;cutaway.add(m);
  }
  const tray=cutaway.getObjectByName('wall');
  const focus=parts.filter(m=>/^(AU0[23]$|AG_L_|Link_L\.|Base\/M1\.6x5_[12]$)/.test(m.name));
  const sun=scene.children.find(o=>o.isDirectionalLight);
  const sunHome=sun.position.clone(),targetHome=sun.target;
  const aim=new T.Object3D();
  aim.position.set(-99,-22,58);scene.add(aim);
  Object.assign(sun.shadow.camera,{left:-22,right:22,top:22,bottom:-22,near:4,far:145});
  sun.shadow.camera.updateProjectionMatrix();
  sun.shadow.mapSize.set(2048,2048);
  sun.shadow.bias=-.00032;
  sun.shadow.normalBias=.055;
  renderer.shadowMap.type=T.PCFSoftShadowMap;
  function isolate(active){
    cutaway.visible=active;
    renderer.toneMapping=active?T.ACESFilmicToneMapping:T.NoToneMapping;
    renderer.toneMappingExposure=active?1.15:1;
    renderer.shadowMap.enabled=active;
    sun.castShadow=active;
    sun.target=active?aim:targetHome;
    sun.position.copy(sunHome);
    if(active)sun.position.multiplyScalar(11).add(aim.position);
    for(const m of focus)m.castShadow=m.receiveShadow=active;
    if(active){
      groups.deck.visible=false;
      for(const m of parts)m.visible=focus.includes(m);
      $('auHeight').value=0;lift();
    }
  }
  function lift(remove=false){
    const z=+$('auHeight').value;
    tray.position.z=z;
    tray.visible=!remove;
    if(id==='cooler'){
      const dz=(remove?57.5:59.5+z*.52)-orbit.target.z;
      cam.position.z+=dz;orbit.target.z+=dz;
    }
    orbit.update();resize();
    $('auHeight').disabled=remove;
    $('auZ').textContent=remove?'Off':z.toFixed(2)+' mm';
    $('auExplain').textContent=remove?'Check the bond and both screw heads before lowering the tray. The antenna crosses the other regulator. Keep it clear.':
      'Tray section · The roof is cut away above the walls. '+(z<7.11?'The sink stays on the regulator. Lift vertically.':'The walls have cleared the pin tips. Support the roof cables before moving sideways.');
    draw();
  }
  $('auHeight').oninput=()=>lift();
  $('auSeat').onclick=()=>{$('auHeight').value=0;lift()};
  $('auRemove').onclick=()=>lift(true);
  $('auCompare').onclick=()=>{$('atDesign').value='fitted';show('heat')};
  function show(key){
    if(id==='drive') run.close();
    if(id==='feed')feed.close();
    if(key==='timing'||key==='drivers'||key==='imu'||key==='feed'||key==='plugs'||key==='cooler')select.value='';
    const cooling=key==='cooler';
    $('auPanel').hidden=!cooling;

    id=key;
    pan.open(id);run.preview(id==='camera');
    const tap=id==='tap';
    $('akPanel').hidden=!tap;
    $('akFace').textContent=underside?'See component side':'Inspect underside';
    $('akNote').textContent=underside?'Seal hidden. Two 2.6 mm insulation windows expose the uncut conductors. Inspect both solder joints before sealing.':'The stripe marks positive. Check polarity before sealing and test strain relief on a spare lead.';
    for(const m of parts)m.visible=!tap||((m.name.startsWith('AK_JAW_R_')||/^Base\/MG90D_.*_1$/.test(m.name))&&!(underside&&m.name.endsWith('_seal')));
    const live=id==='drive';
    const scope=id==='timing'||id==='scope'||id==='sonar'||id==='heat';
    displayHeat(id==='heat');
    chassis.visible=!scope&&id!=='drivers'&&id!=='imu'&&id!=='mount'&&id!=='plugs';
    view.hidden=scope;displayScope(id==='scope');displayRange(id==='sonar');
    mountView(id==='mount');
    const [title,desc,position,target,span,metrics]=views[id];
    $('afDrive').hidden=!live;
    $('afNet').hidden=$('afNetLabel').hidden=tap||cooling||live||scope||id==='drivers'||id==='imu'||id==='plugs'||id==='feed'||id==='mount'||id==='camera'||id==='power'||id==='reservoir';
    $('afLinks').hidden=tap||cooling||live||scope||id==='drivers'||id==='imu'||id==='plugs'||id==='feed'||id==='mount'||id==='camera';
    $('afSwitch').hidden=id!=='guard';
    $('afTitle').textContent=title;$('afDesc').textContent=desc;
    $('afFacts').replaceChildren(...metrics.map(([k,v])=>{
      const d=document.createElement('div'),b=document.createElement('b');b.textContent=v;d.append(k,b);return d;
    }));
    all('[data-af]').forEach(b=>b.setAttribute('aria-pressed',String(b.dataset.af===id)));
    for(const [k,g] of Object.entries(groups)){
      g.visible=id==='deck'?k==='deck':['power','service'].includes(id)?k!=='roof':['under','reservoir'].includes(id)?['deck','electronics','switch'].includes(k):true;
    }
    isolate(cooling);
    width=span;
    cam.zoom=1;cam.position.set(...(tap&&underside?[144,-40,22]:position));orbit.target.set(...target);
    orbit.update();resize();trace();
    plugs(id==='plugs');
    sensors(id==='imu');
    drivers.show(id==='drivers');
    displayTiming(id==='timing');
    if(id==='feed')feed.open();
    if(scope)$('afHint').textContent='Move the cursor to read both traces   ·   Simulation';
    if(id==='timing')$('afHint').textContent='EN high enables motors   ·   OE high inhibits servos   ·   Simulation';
    if(id==='heat')$('afHint').textContent='Drag to read temperatures   ·   Simulation';
    if(id==='sonar')$('afHint').textContent='Drag to read both runs   ·   Simulation';
    if(live){
      levers.MAIN.rotation.y=levers.CUT.rotation.y=0;
      run.open();
    }else switches();
  }
  $('awTiming').onclick=()=>show('timing');
  $('axBack').onclick=()=>show('drivers');
  $('ahDriver').onclick=()=>{
    show('drivers');
    drivers.station($('ahStation').value);
  };
  $('awMotor').onclick=()=>{
    const s=$('ahStation');
    s.value=drivers.motor();s.dispatchEvent(new Event('change'));
    inspectMount();
  };
  $('ahPlug').onclick=()=>{
    $('asPort').value=$('ahStation').value;
    show('plugs');
    $('asPanel').querySelector('[data-as="housing"]').click();
  };
  $('asMount').onclick=()=>{
    const s=$('ahStation'),k=$('asPort').value;
    if(s.value!==k){s.value=k;s.dispatchEvent(new Event('change'))}
    inspectMount();
  };
  $('akFace').onclick=()=>{underside=!underside;show('tap')};
  all('[data-af]').forEach(b=>b.onclick=()=>{select.value='';show(b.dataset.af)});
  window.addEventListener('leave-compact',()=>{if(id==='drive') show('built')});
  select.onchange=()=>{if(leads.some(([,w])=>w.name==='RF'&&w.net===select.value))show('feed');else if(select.value&&['built','guard'].includes(id))show('service');else trace()};
  switches();
  function inspectMount(){
    show('mount');
    $('ahSight').click();
  }
  function byLink(initial=false){
    if($('compact').hidden&&!initial)return;
    if(location.hash==='#motor-fit')inspectMount();
    else if(location.hash==='#control-timing')show('timing');
    else if(location.hash==='#motor-drivers')show('drivers');
    else if(location.hash==='#motion-sensors')show('imu');
    else if(location.hash==='#motor-holes'){
      show('mount');
      $('ahMap').click();
    }
    else if(location.hash==='#motor-center'){
      show('mount');
      $('ahFork').click();
    }else if(location.hash==='#loose-cradle'){
      show('mount');
      $('ahIdentify').open=true;
    }else if(location.hash==='#sonar')show('sonar');
    else if(location.hash==='#cooler')show('cooler');
    else if(location.hash==='#heat')show('heat');
    else if(location.hash==='#connectors')show('plugs');
    else if(location.hash==='#antenna')show('feed');
    else if(location.hash==='#pan')show('camera');
    else if(initial)show('built');
  }
  byLink(true);
  window.addEventListener('hashchange',()=>byLink());
}
