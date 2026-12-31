import {unpack,verifyBinary,wheelAssets} from '/installed.js';
import {pcbView} from '/compact_pcb.js';
import {insulated} from '/lead.js';
import {entryView} from '/power_entry.js';
import {continuity} from '/continuity.js';
import {hostView} from '/host.js';
import {studio} from '/studio.js';
import {softboxes,contact} from '/studio_light.js';
import {replayView} from '/compact_replay.js';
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
  controller:['ESP32-S3-DevKitC-1U','B10 · N16R8. Orbit the board to inspect the USB ports, switches, module and 44 header pins. The coax is unplugged. Package heights and solder profiles are estimates.',
    [78,85,139],[4,0,58.4],80,[['Revision','v1.1'],['Flash','16 MB'],['PSRAM','8 MB'],['Antenna','External · 1U']]],
  studio:['Compact V2','',[0,0,100],[0,0,0],140,[]],
  entry:['Servo input','AA2 → J3   /   20 AWG. Support the loose board while tightening. The clamp internals and screw travel are estimates.',
    [-24,-130,92],[48,0,56],49,[]],
  timing:['Control timing','Inject a fault and check the voltages at both motor drivers and the servo board. All traces are simulated.',
    [0,0,100],[0,0,0],140,[]],
  drivers:['Motor drivers','Pololu 2130 · Select a pin to follow its connection. Other deck components are hidden. Both drivers share one fault line.',
    [85,-16,101],[65,14,48],38,[]],
  imu:['Motion sensors','Pololu MinIMU-9 v6 on the revised AF01 deck. Select a connection to follow it through the spacer. Nearby components are hidden.',
    [-68,60,89],[-35.7,20.6,48],45,[]],
  plugs:['Deck connectors','Inspect the mating face and pin order. Each header is shown upright on a small board section. The robot uses seven below the deck and three above.',
    [0,-55,31],[0,0,8],37,[]],
  sonar:['Front sonar','Simulate an approach to marker 01. Zero forward reading means the receiver cannot confirm a clear path.',
    [0,0,100],[0,0,0],140,[]],
  feed:['Antenna cable','B12 runs from the controller socket to the rear antenna mount. The top plate, aerial and other leads are hidden.',
    [-80,-77,240],[-75,0,55],145,[]],
  camera:['Pan camera','The board slides into two printed guides after the hub screw is seated. Pan the head or move the jaws to check the view through the tilted lens.',
    [252,-84,156],[100,-5,121],119,[]],
  heat:['Regulator heat','How much heat remains after the actuator rail shuts down? Compare the two AG01 boards on the same deck.',
    [0,0,100],[0,0,0],140,[]],
  scope:['Servo scope','Simulated voltage at the pan servo. The change splits 1.5 A to PAN and 0.75 A to each jaw. The deck capacitors and all three local taps are fitted.',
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
  demo:['Drive demo','',[70,-1320,850],[-100,0,44],1430,[]],
  drive:['Live drive','Escape stops the drive. After checking the jaws, choose 50 g pickup to watch the loaded fingers. The test ends in link loss.',
    [-410,-610,475],[0,0,53],630,[]],
  built:['Compact chassis','Inspect the mounted circuits, controller pins and wheel hardware. Open PCB to separate the layers of any board.',
    [-248,-480,355],[-10,0,65],391,[['Rear extension','21 mm'],['Rollers','9 per wheel'],['Upper deck','285 × 86 mm'],['Conductor length','3.508 m']]],
  guard:['Rear controls','Four through-bolts clamp the guard to a local stiffener. Toggle the levers to inspect the nominal power path.',
    [-233,-77,188],[-132,0,60],110,[['Guard body','10.5 g estimate'],['Travel','25°'],['Guard width','78 mm']]],
  service:['Harness access','Upper modules and their leads hidden. Trace a net to see the board connections and the associated flying leads. Inspect inner copper in the PCB tab.',
    [-56,-155,515],[-9,0,48],350,[['Terminations','144'],['Mating XH ports','10'],['Local sensor pairs','10']]],
  under:['Lower connections','Deck viewed from below with the lower chassis removed. The motor pairs, encoders and sonar unplug from this side.',
    [-30,-158,-440],[-7,0,44],345,[['Motor ports','4 × 2 pins'],['Encoder ports','2 × 4 pins'],['Sonar','4 pins']]],
  deck:['AF01 control deck','Four copper layers · 1.60 mm stack. Select a layer to inspect it on its own.',
    [-10.5,-.01,500],[-10.5,0,45.2],324,[]]
};
let init;
export function start(){return init??=mount()}

async function mount(){
  const view=$('afView'),scene=new T.Scene(),cam=new T.OrthographicCamera(-1,1,1,-1,.1,3000);
  cam.up.set(0,0,1);
  const renderer=new T.WebGLRenderer({antialias:true,alpha:true});
  renderer.setPixelRatio(Math.min(devicePixelRatio,2));
  view.appendChild(renderer.domElement);
  softboxes(scene);
  scene.environmentIntensity=.43;
  const shadow=contact(211,113,.51);
  shadow.position.z=-15.1;scene.add(shadow);
  const orbit=new OrbitControls(cam,renderer.domElement);
  orbit.minZoom=.35;
  orbit.maxZoom=18;
  orbit.zoomToCursor=true;
  let pan=null,placeMeasure;
  const draw=()=>{if(!$('compact').hidden){pan?.capture();renderer.render(scene,cam);placeMeasure?.()}};
  const pcb=pcbView(scene,cam,orbit,read,()=>resize(true));
  orbit.addEventListener('change',()=>{if(!pcb.framing)draw()});
  let width=405,demoHeight=940,id='built';
  function resize(frameOnly=false){
    const w=view.clientWidth,h=view.clientHeight;
    if(!w||!h)return;
    const scale=id==='cooler'?.73+.016*( $('auHeight').disabled?0:+$('auHeight').value ):.6;
    const ratio=w/h,u=(id==='deck'?pcb.frame(ratio):Math.max(width,ratio*(id==='demo'?demoHeight:width*scale)))/2;
    Object.assign(cam,{left:-u,right:u,top:u/ratio,bottom:-u/ratio});
    if(frameOnly!==true)renderer.setSize(w,h);
    cam.updateProjectionMatrix();draw();
    if(id==='deck')pcb.annotate();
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
  const [data,buf,wires,world,motion,display,wheels]=await Promise.all([
    read('af-model.json'),read('compact/compact.bin','arrayBuffer'),read('af-wires.json'),
    read('world'),read('am-motion.json'),read('compact-display.json'),wheelAssets()
  ]);
  if(display.model!==data.sha256||display.wheels!==wheels.info.sha256)
    throw Error('Installed components and chassis revisions differ.');
  await verifyBinary(buf,data.sha256,'Chassis');
  const {assemblies,replaced,boards}=await pcb.mount(display);
  views.camera[5]=[['Travel','±'+motion.frames.at(-1).deg+'°'],['Pitch',motion.pitch+'° down'],
    ['Minimum bend',motion.metrics.bend_mm.toFixed(2)+' mm'],['Lead separation',motion.metrics.pair_mm.toFixed(2)+' mm']];
  const displayHeat=heatView();
  const displayTiming=timingView(read);
  const displayRange=sonarView(await read('ar-drive.json'),()=>show('drive'));
  const displayScope=servoScope(await read('ak-scope.json'));
  const chassis=new T.Group();
  scene.add(chassis);
  const parts=[];
  let underside=false;
  const groups={},levers={},leads=[],mats=new Map();
  function mat(color,metal=false,roughness=metal?.32:.49,metalness=metal?.55:.035){
    const key=[color,roughness,metalness].join('/');
    if(!mats.has(key))mats.set(key,new T.MeshStandardMaterial({color,roughness,metalness,side:T.DoubleSide}));
    return mats.get(key);
  }
  for(const [name,group,color,count,size,lo,step,off,idx] of data.parts){
    if(!groups[group]){groups[group]=new T.Group();chassis.add(groups[group])}
    if(replaced[name])continue;
    if(assemblies.has(name)){
      const mounted=assemblies.get(name);
      groups[group].add(mounted);
      parts.push(mounted);
      continue;
    }
    const placement=display.instances[name];
    const geo=placement?wheels.load(placement[0]):unpack(buf,[count,size,lo,step,off,idx]);
    const item=new T.Mesh(geo,mat(color,/lever|nut|Pillar|M[1-4](\.6)?x|bolt|screw|washer|bushing|Axle|Post|bearing|Link_|AF0[34]|Servo\/(BA_|AA01_J3_(?!1$))|AM_(microSD|shield|reg_pin|solder|reset)/.test(name)));
    if(/^AQ_(lands|toes|headers|shield|socket|pin|plug|crimp|ferrule)$/.test(name))item.material=mat(color,true);
    if(/^(Pin_|Terminal_|Core_)/.test(name)||(name.startsWith('AZ_')&&color!=='#30383e'&&!/^AZ_W04[258]_B$/.test(name)))item.material=mat(color,true);
    if(name.startsWith('Base/DevKit_pins_'))item.material=mat('#c8bda6',true);
    if(name.startsWith('Base/B10_')&&/_(pad|lead|tail|tab|shell|rivet|bezel|contact|die)$/.test(name))item.material=mat(color,true);
    if(/^Base\/B10_J[24]_shell$/.test(name)){
      // Reduce indirect light inside the stamped sleeve. The open mouth
      // admits more light than the back wall behind the insulating tongue.
      const pos=geo.getAttribute('position'),normal=geo.getAttribute('normal');
      const mid=name.includes('_J2_')?-6.7:6.7,colors=new Float32Array(3*count);
      for(let i=0;i<count;i++){
        const radial=(pos.getY(i)-mid)*normal.getY(i)+(pos.getZ(i)-60.14)*normal.getZ(i);
        const occlusion=radial<-.4?T.MathUtils.clamp(1-(35.50-pos.getX(i))*.35,.06,.82):1;
        colors.fill(occlusion,i*3,i*3+3);
      }
      geo.setAttribute('color',new T.BufferAttribute(colors,3));
      item.material=mat(color,true).clone();
      item.material.vertexColors=true;
    }
    if(name==='AU02')item.material=new T.MeshStandardMaterial({color:'#bcc2cb',roughness:.48,metalness:.43});
    if(name.includes('/TT_terminal'))item.material=mat('#d09847',true);
    if(name.includes('/TT_housing'))item.material=mat('#efb41f');
    if(name.includes('/TT_motor_can')||name.startsWith('AH_'))item.material=mat('#bfc4ca',true);
    if(name.includes('/Spider_'))item.material=mat('#fbfbf4',false,.23,.12);
    if(name==='AF02')item.material=mat('#2e404c',false,.32,.06);
    if(name.startsWith('AH01'))item.material=mat('#343d46',false,.43);
    if(name.includes('PCB'))item.material=mat(color,false,.33,.12);
    if(/^(AM_(pad_|FPC_contact|antenna)|AQ_(pin|socket|lands|plug)|Servo\/BA_bar_)/.test(name))item.material=mat('#d5a44f',true);
    if(name.startsWith('AG_')&&name.endsWith('Lands'))item.material=mat('#d5a44f',true);
    if(name.startsWith('AG_')&&name.endsWith('Metallization'))item.material=mat('#b5bfc9',true);
    if(name==='AQ_shield')item.material=mat('#b9b4ab',true,.44,.76);
    if(name==='AM_optics')item.material=mat('#0f2037',true,.08);
    if(name.includes('/Axle_lock_ring_'))item.material=mat('#171c24',false,.43);
    if(/\/(Wheel_(pin|screw)|Axle_(?!cushion|lock_ring)|Blind_bearing|Outer_bearing)/.test(name))item.material=mat('#b5bfc9',true);
    if(/\/(Hub|Rim)_/.test(name))item.material=mat('#34373c',false,.31,.08);
    if(/\/(Roller|Axle_cushion)_/.test(name))item.material=mat('#202228',false,.61);
    if(name.includes('/Core_'))item.material=mat('#60869a');
    if(placement){
      item.applyMatrix4(new T.Matrix4().set(...placement[1],0,0,0,1));
      item.userData.wheel=placement[0];
    }
    item.name=name;
    parts.push(item);
    if(/^AK_.*_(tab_|joint_|fillet_|barrel|C1_|J1_|positive)/.test(name))item.material=mat(color,true);
    if(name.endsWith('_lever')){
      const sw=name.split('_')[0],pivot=new T.Group();
      pivot.position.set(-142.5,sw==='MAIN'?-19:19,65.39);
      item.position.copy(pivot.position).multiplyScalar(-1);
      pivot.add(item);levers[sw]=pivot;
      groups[group].add(pivot);
    }else groups[group].add(item);
  }
  // Board markings share the same drawing coordinates with the studio camera.
  const board=parts.find(m=>m.name==='Base/ESP32_S3_1U_1');
  function marking(label,h,finish='ink'){
    const canvas=document.createElement('canvas'),ctx=canvas.getContext('2d');
    const font='600 72px Arial, sans-serif';
    ctx.font=font;
    canvas.width=Math.ceil(ctx.measureText(label).width)+8;
    canvas.height=90;
    ctx.font=font;ctx.textAlign='center';ctx.textBaseline='middle';
    ctx.fillStyle={ink:'#eeeae3',etch:'#655f55',laser:'#aaa69e'}[finish];
    ctx.fillText(label,canvas.width/2,canvas.height/2);
    const map=new T.CanvasTexture(canvas);
    map.colorSpace=T.SRGBColorSpace;
    map.anisotropy=Math.min(8,renderer.capabilities.getMaxAnisotropy());
    const print=new T.Mesh(new T.PlaneGeometry(canvas.width*h/72,canvas.height*h/72),
      new T.MeshBasicMaterial({map,transparent:true,depthWrite:false}));
    return print;
  }
  for(const [label,x,y,z,h,finish] of data.legends){
    if(finish==='ink'&&z<58.7)continue; // part of B10's shared legend
    const print=marking(label,h,finish);
    print.position.set(34.63-y,x-12.7,z);
    print.rotation.z=Math.PI/2;
    board.add(print);
  }
  const guard=parts.find(m=>m.name==='AF02');
  for(const [label,y,z] of [['CUT',7,59.11],['MAIN',-7,59.15]]){
    const print=marking(label,3.45);
    print.position.set(-142,y,z);
    guard.add(print);
  }
  // A rotation-minimising frame on the physical jacket centreline avoids
  // interpolation through nearby components on a tight bend.
  for(const w of wires){
    const pts=(w.insulation||w.jacket||w.outer||w.points).map(p=>new T.Vector3(...p));
    const path=new T.CurvePath();
    pts.slice(1).forEach((p,i)=>path.add(new T.LineCurve3(pts[i],p)));
    const sides=w.start.startsWith('CH')?48:32;
    const mesh=new T.Mesh(insulated(path,Math.max(24,Math.ceil(w.mm*5)),w.r,sides),mat(w.color));
    mesh.name='Harness/'+w.name;
    chassis.add(mesh);leads.push([mesh,w]);
  }
  const select=$('afNet'), contacts={};
  for(const [k,[net]] of Object.entries(data.pads)){
    if(net)(contacts[net]??=[]).push(k);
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
  const entry=entryView(scene,parts,leads,mat,await read('ba-entry.json'),await read('ba-tools.json'),draw,(position,target,span)=>{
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
  const demo=await read('compact-demo.json');
  if(demo.model!==data.sha256)throw Error('Regenerate compact_demo.py for this assembly.');
  views.demo[1]=`${demo.metres.toFixed(2)} m loop · Gyro and compass readings guide steering. The bright trail shows the simulated path.`;
  const replay=replayView(run,demo,draw,(pos,target,span,height)=>{
    demoHeight=height;width=span;cam.position.set(...pos);orbit.target.set(...target);cam.zoom=1;orbit.update();resize();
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
  const [review,clearance,spacing]=await Promise.all([read('az-check.json'),read('ba-solids.json'),read('ba-spacing.json')]);
  const current=[clearance,spacing].every(r=>review.step===r.step&&review.source===r.source);
  $('baLedger').textContent=current?'Full wire checks · '+clearance.measured.toLocaleString()+' pairs ↓':'Clearance data out of date';
  $('baLedger').hidden=!current;
  const catalog=[...wires,review.wires.W001,review.wires.W002];
  views.service[5]=[['Leads',String(catalog.length)],['Ends checked in STEP',String(review.endpoints)],['Mating XH ports','10']];
  function terminalLabel(w,side){
    if(side==='A'){
      if(w.group==='NTC')return 'Probe bead';
      if(w.group==='RF')return 'Controller socket';
      if(w.group==='BAT'||w.group==='Edge')return 'Deck solder joint';
      if(w.group==='pack')return 'Factory pack exit';
      if(w.start.startsWith('CH'))return 'Servo plug J'+(4+Number(w.start[2]))+'.'+(1+Number(w.start[4]));
      return 'XH crimp and header';
    }
    if(w.window_mm)return 'Servo bypass and pigtail';
    if(w.start.startsWith('CH'))return 'Signal pigtail';
    if(w.group==='Edge'){
      if(w.start.startsWith('AA2'))return 'Servo input J3.'+w.start.at(-1);
      if(w.start==='AA4.1')return 'Bias resistor';
      return 'AA01 solder joint '+(w.start==='AA3.1'?'J7.1':'J1.'+w.start.at(-1));
    }
    if(w.group.startsWith('ENC'))return 'Encoder pad J1.'+w.name.at(-1);
    return ({NTC:'Deck solder joint',RF:'Antenna ferrule',BAT:'XT30 plug',pack:'XT30 mating pair',
      FAN:'Blower lead exit',CAM:'Camera solder joint',PING:'Sonar board',BLE:'Radio edge pad'})[w.group]||'Motor solder tab';
  }
  const lead=$('azLead');
  const ends=all('[data-end]');
  const byName=new Map(parts.map(m=>[m.name,m]));
  for(const w of catalog)lead.add(new Option(w.name+'   ·   '+w.net+'   ·   '+w.end,w.name));
  const pickLead=name=>{lead.value=name;inspect('route')};
  const checkPins=continuity(await read('bc-paths.json'),review,pickLead);
  const host=hostView(await read('bd-access.json'),await read('bd-heat.csv','text'),review,scene,
    (name,all)=>{lead.value=name;inspect(all?'host':'route')});
  function showHost(){
    show('service');
    $('bdPhase').value='before plugs';
    $('bdDiameter').value='2';
    lead.value='AA1.1';inspect('host');
  }
  const gallery=studio(name=>{
    if(name==='controller'){location.hash='view-controller';return}
    if(name==='AA1.1')return showHost();
    show('service');pickLead(name);
  },boards);
  $('bcJump').onclick=()=>{
    pickLead('AA2.2');
    $('afInfo').scrollTop=0;
    $('bcCase').focus({preventScroll:true});
  };
  const gaugeLine=new T.Line(new T.BufferGeometry(),new T.LineBasicMaterial({color:0x82ffdd,depthTest:false}));
  gaugeLine.renderOrder=10;gaugeLine.visible=false;scene.add(gaugeLine);
  const measure=document.createElement('div');
  measure.id='baMeasure';measure.hidden=true;
  const marks=['start','end','dimension'].map(name=>{
    const tag=document.createElement('span');tag.className=name;measure.append(tag);return tag;
  });
  view.append(measure);
  const projected=[new T.Vector3(),new T.Vector3()];
  placeMeasure=()=>{
    measure.hidden=!gaugeLine.visible;
    if(measure.hidden)return;
    const xy=projected.map((point,i)=>{
      point.fromBufferAttribute(gaugeLine.geometry.attributes.position,i).project(cam);
      return [(1+point.x)*view.clientWidth/2,(1-point.y)*view.clientHeight/2];
    });
    const [[x,y],[u,v]]=xy;
    const side=Math.abs(v-y)>Math.abs(u-x);
    xy.push([(x+u)/2+(side?60:0),(y+v)/2+(side?0:27)]);
    xy.forEach(([left,top],i)=>{
      marks[i].style.left=left+'px';marks[i].style.top=top+'px';
    });
  };
  function compareJackets(w,gap){
    const pair=[w.name,gap.other];
    for(const [m,v] of leads)m.visible=pair.includes(v.name);
    for(const m of parts)m.visible=pair.some(n=>m.name==='PackLeads/'+n);
    const a=new T.Vector3(...gap.a),b=new T.Vector3(...gap.b);
    const mid=new T.Vector3().lerpVectors(a,b,.5),axis=b.clone().sub(a).normalize();
    // Look across the gap, perpendicular to the wire at the closest point.
    const path=(w.insulation||w.jacket||w.points).map(p=>new T.Vector3(...p));
    let closest=Infinity,dir;
    for(let i=1;i<path.length;i++){
      const d=new T.Line3(path[i-1],path[i]).closestPointToPoint(a,true,new T.Vector3()).distanceToSquared(a);
      if(d<closest){
        closest=d;dir=path[i].clone().sub(path[i-1]).cross(axis);
      }
    }
    if(dir.lengthSq()<1e-8)dir=new T.Vector3(0,0,1).cross(axis);
    if(dir.lengthSq()<1e-8)dir=new T.Vector3(1,0,0);
    dir.normalize();
    if(dir.z<0)dir.negate();
    gaugeLine.geometry.setFromPoints([a,b]);gaugeLine.geometry.computeBoundingSphere();
    marks[2].textContent=gap.gap_mm.toFixed(4)+' mm';
    gaugeLine.visible=true;
    const other=review.wires[gap.other];
    $('afTitle').textContent=w.name+'  /  '+gap.other;
    $('afDesc').textContent='Nearest jacket to '+w.name+'. The green line joins the closest points on the two installed surfaces.';
    $('azJoint').textContent=gap.gap_mm.toFixed(4)+' mm   ·   '+w.net+' to '+other.net;
    $('baLeadCheck').textContent='Nominal insulation gap only. Check for movement, chafing and variation in the finished wire diameter.';
    $('afHint').textContent='Jacket spacing   /   '+gap.gap_mm.toFixed(4)+' mm';
    width=Math.max(1.1,9*w.r||10,4.5*gap.gap_mm);
    cam.zoom=1;cam.position.copy(mid).addScaledVector(dir,125);
    orbit.target.copy(mid);orbit.update();resize();draw();
  }
  $('baNear').onclick=()=>inspect(gaugeLine.visible?'route':'near');
  function inspect(which){
    gaugeLine.visible=false;
    const w=catalog.find(w=>w.name===lead.value);
    if(!w){show('service');return}
    const spec=review.wires[w.name];
    checkPins(w.name);
    const access=host.select(w.name,which==='host');
    const near=which==='near',route=which==='route'||near||which==='host',a=which==='A';
    $('baNear').hidden=!current;
    $('baNear').setAttribute('aria-pressed',String(near));
    $('baNear').textContent=near?'Back to lead':'Closest jacket · '+spacing.nearest[w.name].other;
    select.value='';
    $('azDetails').hidden=false;
    $('azEntry').hidden=!w.start.startsWith('AA2.');
    $('afNetLabel').hidden=select.hidden=$('afPins').hidden=$('afLinks').hidden=true;
    $('afTitle').textContent=w.name+'  /  '+w.net;
    $('afDesc').textContent=w.net==='VOUT'?'Switched servo power. VS on the servo is the local pin name. The upstream supply enters J3.':
        'One installed lead. Pick either terminal to see its mating parts. Drag the model to change the angle.';
    $('afFacts').replaceChildren();
    for(const b of ends){
      b.setAttribute('aria-pressed',String(b.dataset.end===which));
      const s=b.querySelector('span');
      if(s)s.textContent=b.dataset.end==='A'?w.start:w.end;
    }
    if(spec.exit_error_mm<.001)$('afDesc').textContent+=' Servo exit aligned within 0.001 mm in CAD.';
    $('azMeasure').textContent=(w.awg==='coax'?'RF coax':w.awg+' AWG')+'   ·   '+w.mm.toFixed(2)+' mm route   ·   '+(w.group==='pack'?'factory pigtail':w.bend.toFixed(2)+' mm minimum bend radius');
    const chain=a?spec.from_parts:spec.to_parts;
    $('baLeadCheck').hidden=!route;
    $('baLeadCheck').textContent=current?'Checked the entire jacket against '+clearance.counts[w.name]+' nearby parts. Static model, nominal dimensions.':'Clearance data out of date.';
    $('azContact').hidden=route;
    $('azContact').textContent=route?'':terminalLabel(w,which);
    $('azJoint').textContent=route?'Both ends meet in the nominal STEP model. Physical continuity still needs testing.':chain.join(' → ');
    $('afHint').textContent=w.start+'   →   '+w.end;
    for(const g of Object.values(groups))g.visible=true;
    pcb.traceMounted('');
    const mate=w.group==='pack'?'BAT'+w.name.at(-1):'';
    for(const [m,v] of leads)m.visible=v===w||v.name===mate;
    if(near)return compareJackets(w,spacing.nearest[w.name]);
    if(access){
      const {phase,sign,blocks}=access;
      const plugs=phase==='after plugs',under=sign<0;
      $('afTitle').textContent=(under?w.name:'J1.'+w.name.at(-1))+'  /  '+w.net;
      $('afDesc').textContent='Five formed leads between AF01 and the servo board. Pick a pin to move the tool.';
      $('afHint').textContent='Tool access · '+phase+' · other components hidden';
      for(const [m,v] of leads)m.visible=v.name.startsWith('AA1.')||(plugs&&v.group==='PAN');
      for(const m of parts)m.visible=m.name==='AF01'||m.name.startsWith('Servo/AA01_')||
          m.name.startsWith('AZ_AA1.')||blocks.includes(m.name)||
          (plugs&&(m.name==='ServoPlug_0'||/^AZ_W04[234]_/.test(m.name)));
      width=under?54:48;
      cam.zoom=1;cam.position.set(31,-119,under?5:109);
      orbit.target.set(59.6,under?-36:-33,under?32:57);orbit.update();resize();draw();
      return;
    }
    const names=new Set([...spec.from_parts,...spec.to_parts,'AZ_'+w.name+'_sleeve']);
    if(w.window_mm){
      const base='AK_'+w.group+'_',rail=w.end.split('.')[1];
      names.add(base+'fillet_'+rail);
      names.add(base+'J1_'+rail);
    }
    if(w.group==='RF')for(const s of ['AQ_crimp','AQ_pin','AQ_insulator'])names.add(s);
    if(mate){
      names.add('PackLeads/'+w.name);
      names.add('AZ_'+mate+'_A');
    }
    // Old STEP land names in terminal schedules now resolve to a layer
    // of the installed board. Preserve the original terminal documentation.
    for(const name of [...names])if(replaced[name])names.add(replaced[name]);
    for(const m of parts)m.visible=names.has(m.name)&&m.name!=='AF01'&&(m.name!=='Bay/Y22_Factory_pack_1'||!route);
    // A small piece of context can be shown without hiding an underside lead.
    if(!route){
      if(a&&byName.has('Plug_'+w.group))byName.get('Plug_'+w.group).visible=true;
      if(a&&w.start.startsWith('CH'))byName.get('ServoPlug_'+w.start[2]).visible=true;
      if(!a&&w.window_mm)byName.get('AK_'+w.group+'_PCB').visible=true;
      if(!a&&w.group==='CAM')byName.get('AM_PCB').visible=true;
      if(chain.includes('AF01'))byName.get('AF01').visible=true;
    }
    const box=new T.Box3();
    for(const p of w.points)box.expandByPoint(new T.Vector3(...p));
    const at=route?box.getCenter(new T.Vector3()):new T.Vector3(...w.points.at(a?0:-1));
    const r=box.getSize(new T.Vector3()).length();
    width=route?Math.max(21,r*1.55):w.awg===38?5.5:w.awg==='coax'?23:16;
    const d=a&&w.points[0][2]<45?-1:1;
    let dir=route?[.32,-1,1.35]:[.45,-1,.79*d];
    if(!a&&/^(FL|FR|RL|RR)$/.test(w.group))dir=[-Math.sign(at.x)*.7,1,.24];
    if(!a&&w.group.startsWith('ENC'))dir=[-Math.sign(at.x),.5,.72];
    if(!a&&w.group==='PING')dir=[-1,.5,.65];
    if(!a&&w.group==='FAN')dir=[1,-1,.7];
    if(!a&&w.group==='BAT')dir=[.72,1,.8];
    if(chain.includes('AF01')&&!route)dir=[-.25,-.7,d*1.4];
    cam.zoom=1;cam.position.copy(at).addScaledVector(new T.Vector3(...dir),100);
    orbit.target.copy(at);orbit.update();resize();draw();
  }
  $('azEntry').onclick=()=>show('entry');
  $('baTrace').onclick=()=>{show('service');lead.value='AA2.1';inspect('route')};
  lead.onchange=()=>inspect('route');
  $('azReturn').onclick=()=>show('service');
  for(const b of ends)b.onclick=()=>inspect(b.dataset.end);
  function trace(){
    const net=select.value;
    if(id==='service'){
      groups.roof.visible=!!net;
      for(const m of parts)if(m.parent===groups.roof||m.parent?.parent===groups.roof){
        m.visible=!net||/^(AM_|AQ_|AK_|Base\/(BLE_module|MG90D_pigtail|Blower5015)|ServoPlug_|(Sleeve|Core|Terminal|Pin)_)/.test(m.name);
      }
    }
    pcb.traceMounted(id==='deck'?'':net);
    if(id==='deck')pcb.highlight(net);
    for(const [m,w] of leads)m.visible=id==='controller'?false:id==='tap'?w.group==='JAW_R':net?w.net===net:id!=='deck'&&id!=='cooler'&&id!=='power'&&id!=='reservoir'&&
      (id!=='service'||!['RF','FAN','CAM','PAN','BLE'].includes(w.group))&&
      (id!=='under'||['FL','FR','RL','RR','BAT','PING','ENCF','ENCR'].includes(w.group));
    for(const [m,w] of leads){
      for(const s of ['A','B','sleeve']){
        const k=byName.get('AZ_'+w.name+'_'+s);
        if(k)k.visible=m.visible&&id!=='feed'&&(id!=='tap'||s==='B');
      }
    }
    for(const m of parts){
      if(m.name.startsWith('PackLeads/W00'))m.visible=!['controller','tap','power','reservoir','feed'].includes(id)&&
        (!net||m.name.startsWith(net==='PACK'?'PackLeads/W001':net==='GND'?'PackLeads/W002':'-'));
    }
    const paths=catalog.filter(w=>w.net===net).map(w=>w.start+' → '+w.end);
    $('afPins').textContent=net?[...(contacts[net]||[]),...paths].join('  ·  '):'';
    $('afPins').hidden=!net;
    if(id!=='mount')$('afHint').textContent=net?net+'  /  '+(contacts[net]?.length||0)+' pads  ·  '+paths.length+' leads':'Drag to orbit   ·   Scroll to zoom   ·   Right-drag to pan';
    draw();
  }
  const cutaway=new T.Group();
  chassis.add(cutaway);cutaway.visible=false;
  const sectionData=await read('au-section.json');
  for(const [name,{v,t}] of Object.entries(sectionData)){
    if(name==='AF01')continue; // The real stack remains under the cooler.
    const geo=new T.BufferGeometry();
    geo.setAttribute('position',new T.Float32BufferAttribute(v,3));
    geo.setIndex(t);geo.computeVertexNormals();
    const m=new T.Mesh(geo,mat({wall:'#df8322',AF07:'#b89f78'}[name]));
    m.castShadow=m.receiveShadow=true;
    m.name=name;cutaway.add(m);
  }
  const tray=cutaway.getObjectByName('wall');
  const focus=parts.filter(m=>/^(AF01$|AU0[23]$|AG_L_|Link_L\.|Base\/M1\.6x5_[12]$)/.test(m.name));
  const sun=scene.children.find(o=>o.isDirectionalLight);
  const fill=scene.children.filter(o=>o.isDirectionalLight)[1];
  const fillHome=fill.position.clone();
  const sunHome=sun.position.clone(),targetHome=sun.target;
  const aim=new T.Object3D();
  scene.add(aim);
  const hemi=scene.children.find(o=>o.isHemisphereLight);
  const details=parts.filter(m=>/^(Base\/(B10_|ESP32_S3_1U_|DevKit_|MG90D_)|AQ_|AK_JAW_R_|AZ_W048_B)/.test(m.name));
  for(const [m,w] of leads)if(w.group==='JAW_R')details.push(m);
  sun.shadow.mapSize.set(2048,2048);
  sun.shadow.bias=-.00032;
  sun.shadow.normalBias=.055;
  renderer.shadowMap.type=T.PCFSoftShadowMap;
  function isolate(active){
    cutaway.visible=active;
    // Keep the grazing reflection off the copper and module shield.
    if(['built','drive','demo','service','under'].includes(id))fill.position.set(5,2,1);
    else fill.position.copy(fillHome);
    renderer.toneMapping=T.ACESFilmicToneMapping;
    renderer.toneMappingExposure=active?1.15:1.08;
    const close=id==='controller'||id==='tap',assembled=id==='built',lit=active||close||assembled;
    for(const m of parts)if(m.isMesh)m.castShadow=m.receiveShadow=assembled;
    for(const [m] of leads)m.castShadow=m.receiveShadow=assembled;
    for(const m of details)m.castShadow=m.receiveShadow=assembled||close;
    const half=assembled?196:id==='controller'?36:id==='tap'?12:22;
    aim.position.set(...(close||assembled?views[id][3]:[-99,-22,58]));
    Object.assign(sun.shadow.camera,{left:-half,right:half,top:half,bottom:-half,near:4,far:assembled?950:145});
    sun.shadow.camera.updateProjectionMatrix();
    sun.shadow.normalBias=close?.013:.055;
    sun.shadow.bias=assembled?-.00002:close?-.000065:-.00032;
    // Assembly is static during orbit. Rebuild the depth map on entry
    // and reuse it while zooming into the drilled deck and wheel hardware.
    renderer.shadowMap.autoUpdate=!assembled;
    renderer.shadowMap.needsUpdate=lit;
    renderer.shadowMap.enabled=sun.castShadow=lit;
    sun.target=lit?aim:targetHome;
    sun.position.copy(sunHome);
    if(lit)sun.position.multiplyScalar(assembled?75:11).add(aim.position);
    if(id==='controller')sun.position.set(-43,21,125);
    if(id==='tap'&&underside)sun.position.set(163,-52,-19);
    hemi.intensity=assembled?.68:close?.78:id==='demo'||id==='drive'?.93:1.5;
    scene.environmentIntensity=assembled?.38:close?.27:.43;
    for(const m of focus)m.castShadow=m.receiveShadow=active||assembled;
    if(active){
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
  const related={
    power:['AGL','AGS','B56','N01'],cooler:['AGL'],heat:['AGL','AGS','B56','Q01'],
    controller:['B10','AQ'],feed:['AQ'],drivers:['B09','Z02'],camera:['B14','B14R'],
    sonar:['B15'],imu:['AV02'],tap:['AK01'],entry:['AA01','AGS'],scope:['AA01','AK01'],
    reservoir:['AF01','AGS'],under:['AF01','ENC']
  };
  function boardLinks(key){
    const bar=$('pcbShortcuts'),ids=related[key]||[];
    bar.hidden=!ids.length;
    bar.replaceChildren('PCB layers');
    for(const id of ids){
      const a=document.createElement('a');
      a.href='#view-deck?board='+id;
      a.textContent=id;
      a.title=id==='AF01'?'Control deck':boards[id].label;
      a.setAttribute('aria-label',id+' · '+a.title+' layers');
      bar.append(a);
    }
  }
  function show(key){
    host.hide();
    gaugeLine.visible=false;
    if(id==='drive')run.close();
    if(id==='demo')replay.close();
    $('demoPanel').hidden=key!=='demo';
    shadow.visible=key==='built';
    lead.value='';
    $('azDetails').hidden=true;
    $('azWirePanel').hidden=key!=='service';
    $('afInfo').scrollTop=0;
    // Only a request from the harness selector carries a net across tabs.
    // A hash change straight from the PCB inspector must restore every lead.
    if(key!=='service'||!['built','guard'].includes(id))select.value='';
    if(id==='feed')feed.close();
    const cooling=key==='cooler';
    $('auPanel').hidden=!cooling;

    id=key;
    boardLinks(id);
    const density=['built','service','under','deck','power','controller','tap','drivers','imu','entry','cooler'].includes(id)?2:1;
    renderer.setPixelRatio(Math.min(2.5,Math.max(devicePixelRatio,density)));
    pan.open(id);run.preview(id==='camera');
    const tap=id==='tap',controller=id==='controller';
    $('akPanel').hidden=!tap;
    $('akFace').textContent=underside?'See component side':'Inspect underside';
    $('akNote').textContent=underside?'Seal hidden. Two 2.6 mm insulation windows expose the uncut conductors. Inspect both solder joints before sealing.':'The stripe marks positive. Check polarity before sealing and test strain relief on a spare lead.';
    for(const m of parts){
      const n=m.name;
      if(controller)m.visible=/^Base\/(B10_|ESP32_S3_1U_|DevKit_)/.test(n)||(n.startsWith('AQ_')&&!['AQ_plug','AQ_crimp','AQ_ferrule'].includes(n));
      else m.visible=!tap||((n.startsWith('AK_JAW_R_')||/^Base\/MG90D_.*_1$/.test(n)||n.startsWith('Base/MG90D_pigtail_1_'))&&!(underside&&n.endsWith('_seal')));
    }
    const live=id==='drive',simulation=live||id==='demo';
    const scope=id==='studio'||id==='timing'||id==='scope'||id==='sonar'||id==='heat';
    displayHeat(id==='heat');
    chassis.visible=!scope&&id!=='deck'&&id!=='entry'&&id!=='drivers'&&id!=='imu'&&id!=='mount'&&id!=='plugs';
    view.hidden=scope;displayScope(id==='scope');displayRange(id==='sonar');
    mountView(id==='mount');
    const [title,desc,position,target,span,metrics]=views[id];
    $('afDrive').hidden=!live;
    $('afNet').hidden=$('afNetLabel').hidden=controller||tap||cooling||simulation||scope||id==='entry'||id==='drivers'||id==='imu'||id==='plugs'||id==='feed'||id==='mount'||id==='camera'||id==='power'||id==='reservoir';
    $('afLinks').hidden=controller||tap||cooling||simulation||scope||id==='entry'||id==='drivers'||id==='imu'||id==='plugs'||id==='feed'||id==='mount'||id==='camera';
    $('afSwitch').hidden=id!=='guard';
    $('builtViews').hidden=id!=='built';
    $('afTitle').textContent=title;$('afDesc').textContent=desc;
    $('afFacts').replaceChildren(...metrics.map(([k,v])=>{
      const d=document.createElement('div'),b=document.createElement('b');b.textContent=v;d.append(k,b);return d;
    }));
    all('[data-af]').forEach(b=>b.setAttribute('aria-pressed',String(b.dataset.af===id)));
    for(const [k,g] of Object.entries(groups)){
      g.visible=id==='deck'?k==='deck':['power','service'].includes(id)?k!=='roof':['under','reservoir'].includes(id)?['deck','electronics','switch'].includes(k):true;
    }
    isolate(cooling);
    const deck=id==='deck';
    orbit.maxZoom=deck?140:['built','service','under','demo','drive'].includes(key)?100:18;
    select.options[0].textContent=deck?'All board nets':'All wiring';
    for(const o of select.options)o.hidden=deck&&!!o.value&&!contacts[o.value];
    width=span;
    cam.zoom=1;cam.position.set(...(tap&&underside?[144,-40,22]:position));orbit.target.set(...target);
    orbit.update();pcb.show(deck);resize();trace();
    plugs(id==='plugs');
    sensors(id==='imu');
    drivers.show(id==='drivers');
    displayTiming(id==='timing',location.hash==='#clock-loss');
    if(id==='feed')feed.open();
    if(scope && id!=='timing')$('afHint').textContent='Move the cursor to read both traces   ·   Simulation';
    if(id==='heat')$('afHint').textContent='Drag to read temperatures   ·   Simulation';
    if(id==='sonar')$('afHint').textContent='Drag to read both runs   ·   Simulation';
    gallery(id==='studio');
    entry(id==='entry');
    $('afHint').hidden=id==='studio'||deck;
    if(live){
      levers.MAIN.rotation.y=levers.CUT.rotation.y=0;
      run.open();
    }else if(id==='demo'){
      levers.MAIN.rotation.y=levers.CUT.rotation.y=0;
      replay.open();
    }else {
      if(id==='built')renderer.shadowMap.needsUpdate=true;
      switches();
    }
  }
  // Change only the camera. Keep the entire chassis, roof and wiring
  // installed so that these macro views also reveal real obstructions.
  for(const b of all('#builtViews button'))b.onclick=()=>{
    const full=b.value==='full',top=b.value==='top';
    const [,,position,target,span]=views.built;
    width=full?span:top?121:120;
    cam.zoom=1;
    cam.position.set(...(full?position:top?[-32,-190,550]:[-483,-222,-187]));
    orbit.target.set(...(full?target:top?[3,0,51]:[-108,-18,44]));
    orbit.update();resize();
  };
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
  all('[data-af]').forEach(b=>b.onclick=()=>{
    if(id==='demo'){location.hash='view-'+b.dataset.af;return}
    const board=['studio','deck'].includes(b.dataset.af)?new URLSearchParams(location.hash.split('?')[1]).get('board'):null;
    const hash=b.dataset.af==='studio'?'#compact-studio':'#view-'+b.dataset.af;
    history.replaceState(null,'',hash+(board?'?board='+encodeURIComponent(board):''));
    select.value='';show(b.dataset.af);
  });
  window.addEventListener('leave-compact',()=>{pcb.pause();if(id==='drive'||id==='demo')show('built')});
  select.onchange=()=>{if(id==='deck')trace();else if(leads.some(([,w])=>w.name==='RF'&&w.net===select.value))show('feed');else if(select.value&&['built','guard'].includes(id))show('service');else trace()};
  switches();
  function inspectMount(){
    show('mount');
    $('ahSight').click();
  }
  function byLink(initial=false){
    if($('compact').hidden&&!initial)return;
    const requested=location.hash.slice(6).split('?')[0];
    if(location.hash==='#drive-demo')show('demo');
    else if(location.hash==='#live-drive')show('drive');
    else if(location.hash.startsWith('#view-')&&Object.hasOwn(views,requested)&&requested!=='demo')show(requested);
    else if(location.hash.split('?')[0]==='#compact-studio')show('studio');
    else if(location.hash==='#servo-input')show('entry');
    else if(location.hash==='#compact-wiring')show('service');
    else if(location.hash==='#host-leads')showHost();
    else if(location.hash==='#servo-returns'){show('service');pickLead('AA2.2')}
    else if(location.hash==='#motor-fit')inspectMount();
    else if(['#control-timing','#clock-loss'].includes(location.hash))show('timing');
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
    else if(initial)show('studio');
  }
  return {byLink};
}
