import {unpack,verifyBinary,wheelAssets} from '/installed.js';
import {pcbView} from '/compact_pcb.js';
import {insulated} from '/lead.js';
import {studio} from '/studio.js';
import {softboxes,contact} from '/studio_light.js';
import {replayView} from '/compact_replay.js';
import * as T from 'three';
import {OrbitControls} from '/OrbitControls.js';
import {driveView} from '/compact_drive.js';
import {panView} from '/pan.js';

const $=id=>document.getElementById(id);
const all=query=>Array.from(document.querySelectorAll(query));
import {installation,studies} from '/service4195.js';
const views={
  controller:['ESP32-S3-DevKitC-1U','B10 · N16R8. Orbit the board to inspect the USB ports, switches, module and 44 header pins. The coax is unplugged. Package heights and solder profiles are estimates.',
    [78,85,139],[4,0,58.4],80,[['Revision','v1.1'],['Flash','16 MB'],['PSRAM','8 MB'],['Antenna','External · 1U']]],
  studio:['Compact V2','',[0,0,100],[0,0,0],140,[]],
  entry:['Servo input','AA2 → J3 · two socket posts carry servo power and return. Unplug all three servos and lift AA01 straight up.',
    [-24,-130,118],[56,5,56],162,[]],
  timing:['Control timing','Signed motor and hub counts over the course, converted to revolutions. Select a sample to compare the two sensors.',
    [0,0,100],[0,0,0],140,[]],
  drivers:['Motor drivers','Both socketed Pololu 2130 carriers share a fault line. Lift each carrier with its four-way probe plug.',
    [104,-48,117],[65,0,53],93,[]],
  imu:['Motion sensors','Pololu MinIMU-9 v6 on the revised AF01 deck. The socket stack sits on a printed spacer. Nearby components are hidden.',
    [-68,60,89],[-35.7,20.6,48],45,[]],
  plugs:['Deck connectors','Five four-way JST ZH plugs serve ten probes. Power, monitoring and sensor data pass through socket rows on the deck.',
    [56,-160,198],[-14,0,54],230,[]],
  sonar:['Front sonar','Simulated front echo during the drive demo. Try fault conditions in Live drive.',
    [0,0,100],[0,0,0],140,[]],
  feed:['Antenna cable','B12 runs from the controller socket to the rear antenna mount. The top plate, aerial and other leads are hidden.',
    [-80,-77,240],[-75,0,55],145,[]],
  camera:['Pan camera','The board slides into two printed guides after the hub screw is seated. Pan the head or move the jaws to check the view through the tilted lens.',
    [252,-84,156],[100,-5,121],119,[]],
  heat:['Regulator heat','Compare both AG01 junction temperatures in the dual bonded sink sweep. Each sample is a separate scenario.',
    [0,0,100],[0,0,0],140,[]],
  scope:['Servo scope','Minimum servo and logic voltages by simulated DC load case. Each point is the worst of four servo splits.',
    [0,0,100],[0,0,0],140,[]],
  tap:['Servo tap','Right jaw · CH2. A leaded capacitor connects across the continuous supply and return at the servo. The signal passes alongside.',
    [151,-38,70],[128.95,-21,50.6],23,[['Capacitor','RCER71E226MWK1H03B'],['Rated','22 µF · 25 V'],['Termination','Sealed inline']]],
  reservoir:['Servo capacitors','C4 and C5 sit on the underside of the deck ahead of the servo cutoff. Silver marks the negative leads. Lower drive parts are hidden.',
    [65,-51,-105],[48.5,0,42],44,[['Part','6SEPC560MW'],['Nominal','2 × 560 µF'],['Rated','6.3 V']]],
  mount:['4195 gearmotor','The printed cradle carries the Hall pickup. Motor tail, connector and double-flat dimensions are estimated. Verify on the purchased lot.',
    [149,151,103],[84,25,22],146,[['Motor','Lee’s 4195'],['Drive','5 V'],['Logic','3.3 V'],['Connection','PH · 6 positions']]],
  feedback:['Dual quadrature','The stud follows the gearbox. The ring follows the hub. The stationary sensor reads movement after the coupling. The other wheel and deck are hidden.',
    [122,108,88],[75,24,24],149,[['Motor','576 counts/rev assumed'],['Hub','64 counts/rev'],['Nominal sensor gap','0.65 mm']]],
  cooler:['Twin bonded sinks','The printed tray surrounds both AG01 heat sinks. Remove the tray before lifting a regulator.',
    [-157,-88,124],[-97,0,59],127,[['Sinks','2 × 10 × 10 × 6.5 mm'],['Film','0.075 mm']]],
  power:['Power converters','Two AG01 boards flank the Pololu 2850 motor regulator. Check voltage and temperature on hardware.',
    [-190,-59,190],[-90,0,54],116,[['Servo target','5.324 V'],['Motor rail','5.00 V'],['Logic target','5.02 V']]],
  demo:['Drive demo','',[70,-1320,850],[-100,0,44],1430,[]],
  drive:['Live drive','Escape stops the drive. After checking the jaws, choose 50 g pickup to watch the loaded fingers. The test ends in link loss.',
    [-410,-610,475],[0,0,53],630,[]],
  built:['Compact chassis','Inspect the mounted circuits, controller pins and wheel hardware. Open PCB to separate the layers of any board.',
    [-248,-480,355],[-10,0,65],391,[['Rear extension','21 mm'],['Rollers','9 per wheel'],['Upper deck','285 × 86 mm'],['Drive','4195 · dual quadrature']]],
  guard:['Rear controls','Four through-bolts clamp the guard to a local stiffener. Toggle the levers to inspect the nominal power path.',
    [-233,-77,188],[-132,0,60],110,[['Guard body','10.5 g estimate'],['Travel','25°'],['Guard width','78 mm']]],
  service:['Harness access','Select a port or trace a circuit across the installed boards. Inspect inner copper in the PCB tab.',
    [-56,-155,515],[-9,0,48],350,[['Connections','175'],['Flexible leads','93'],['Socket posts','82']]],
  under:['Lower connections','Deck viewed from below with the lower chassis removed. The motor pairs, axle data and sonar unplug from this side.',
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
  let pan=null;
  const draw=()=>{if(!$('compact').hidden){pan?.capture();renderer.render(scene,cam)}};
  const pcb=pcbView(scene,cam,orbit,read,()=>resize(true));
  orbit.addEventListener('change',()=>{if(!pcb.framing)draw()});
  let width=405,demoHeight=940,id='built';
  function resize(frameOnly=false){
    const w=view.clientWidth,h=view.clientHeight;
    if(!w||!h)return;
    const scale=id==='built'?.8:.69;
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
  // Keep the light in chassis coordinates for close-up and installation views.
  const sun=scene.children.find(o=>o.isDirectionalLight);
  sun.position.set(-210,-315,630);
  sun.shadow.mapSize.set(2048,2048);
  Object.assign(sun.shadow.camera,{left:-222,right:222,top:222,bottom:-222,near:4,far:1150});
  sun.shadow.camera.updateProjectionMatrix();
  sun.shadow.bias=-.00002;sun.shadow.normalBias=.055;
  renderer.shadowMap.type=T.PCFSoftShadowMap;
  renderer.shadowMap.autoUpdate=false;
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
    if(/^Post\/AA.*\/(socket|shoulder)$/.test(name))item.material=mat(color,false,.36,.04);
    if(name.startsWith('Servo/R99_end'))item.material=mat(color,true);
    if(name.startsWith('AU02'))item.material=new T.MeshStandardMaterial({color:'#bcc2cb',roughness:.48,metalness:.43});
    if(name.includes('/TT_terminal'))item.material=mat('#d09847',true);
    if(name.includes('/TT_housing'))item.material=mat(color);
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
    item.castShadow=item.receiveShadow=true;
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
    const sides=w.start.startsWith('AA01')?48:32;
    const mesh=new T.Mesh(insulated(path,Math.max(24,Math.ceil(w.mm*5)),w.r,sides),mat(w.color));
    mesh.castShadow=mesh.receiveShadow=true;
    mesh.name='Harness/'+w.name;
    chassis.add(mesh);leads.push([mesh,w]);
  }
  const select=$('afNet'), contacts={};
  for(const [k,[net]] of Object.entries(data.pads)){
    if(net)(contacts[net]??=[]).push(k);
  }
  for(const net of [...new Set([...Object.keys(contacts),...wires.map(w=>w.net)])].sort())select.add(new Option(net,net));
  pan=panView(scene,renderer,groups.roof,parts,leads,motion,draw,reverse=>{
    width=reverse?99:119;
    cam.position.set(...(reverse?[-42,-85,146]:views.camera[2]));
    orbit.target.set(...(reverse?[101,-6,122]:views.camera[3]));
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
    if(id==='guard')renderer.shadowMap.needsUpdate=true;
    $('afState').textContent='Switch preview only. '+(main?(drive?'Actuator supply requested. Permissive logic still applies.':'Logic powered. Motor and servo supply open.'):'Main open. Downstream supplies off.');
    draw();
  }
  $('afMain').onclick=()=>{main=!main;switches()};
  $('afCut').onclick=()=>{drive=!drive;switches()};
  const schedule=await read('connections.json');
  const lead=$('qLead'),port=$('qPort');
  const study=await studies(demo,read);
  for(const key of ['normal','missing','short','long','held','late','duplicate','frozen','jitter'])$('arLive').add(new Option(key,key));
  port.add(new Option('All ports',''));
  for(const tag of new Set(schedule.map(r=>r.disconnect)))port.add(new Option(tag,tag));
  function options(){
    lead.replaceChildren(new Option('All contacts',''));
    schedule.forEach(({disconnect,pin,net,source},i)=>{
      if(!port.value||port.value===disconnect)lead.add(new Option(disconnect+' · '+pin+'   '+net+'   '+source,i+1));
    });
  }
  options();
  const isPost=(m,r)=>m.name.startsWith('Post/'+r.disconnect+'/'+r.pin+'/')||
    (r.disconnect==='AA1'&&/^Post\/AA1\/1\/(shoulder|socket)$/.test(m.name));
  function focus(){
    const bounds=new T.Box3();
    for(const [mesh] of leads)if(mesh.visible)bounds.expandByObject(mesh);
    for(const m of parts)if(m.visible&&(m.name.startsWith('Post/')||m.name.startsWith('Dock/')||
        /^(Axle|Decoder|Pickup|Hall)\//.test(m.name)))bounds.expandByObject(m);
    if(bounds.isEmpty())return;
    bounds.getCenter(orbit.target);
    const size=bounds.getSize(new T.Vector3());
    width=Math.max(36,size.length()*1.58);
    const corner=port.value.slice(0,2);
    cam.position.copy(orbit.target).add(new T.Vector3(corner[0]==='R'?-165:165,corner[1]==='L'?86:-86,190));
    cam.zoom=1;orbit.update();resize();
  }
  const filters={
    controller:/^Base\/(B10_|ESP32_S3_1U_|DevKit_)|^AQ_(?!plug|crimp|ferrule)/,
    mount:/^(FL\/(TT_|PH|Axle_(shaft|stud))|AH0[12]-FL|AH_FL_|Pickup\/FL|Hall\/FL|Header_FL|Plug_FL|Pin_FL)/,
    feedback:/^(FL\/(TT_|PH|Axle_|Magnet|Bond)|AH0[12]-FL|AH_FL_|Pickup\/FL|Hall\/FL|Decoder\/F|Axle\/F|.*_ENCF|.*_FL$|.*_FL\.)/,
    tap:/^AK_JAW_R_|^Base\/MG90D_.*_1$|^Base\/MG90D_pigtail_1_/,
    power:/^(AF01|AG_|AU0[23]|Base\/(Monitor|R2850)|Post\/(L|M|S|MON|SENSE)\/|AF08|AF09|Probe\/[PQ][234]|Dock\/NT[234])/,
    cooler:/^(AF01|Probe\/[PQ][234]|Dock\/NT[234]|AG_|AU|Base\/(Blower|R2850|Impeller)|Post\/(L|M|S)\/)/,
    drivers:/^(Probe\/[PQ][01]|Dock\/NT[01]|AW[LR]_|Post\/DRV|Shim\/|Thermal\/(Q02|Bead|Bond)|Permit\/|AF01)/,
    imu:/^(AV_|IMU |Post\/IMU|AF01)/,
    entry:/^(Servo\/|Post\/AA|AF01|C[45]_)/,
    feed:/^(AQ_|Base\/(ESP32|B10_|UFL|RF_|2G4_)|AF01)/,
    plugs:/^(AZ_AA|Servo\/AA01_laminate_|ServoPlug_|Servo\/AA01_(J[456]|contact_J)|AQ_|PackLeads\/|Probe\/|Dock\/|Post\/|AF01|Header_|Plug_|Pin_|Sleeve_|Terminal_|Core_|[FR][LR]\/PH|Axle\/|Decoder\/|Hall\/|Pickup\/)/,
    reservoir:/^(AF01|C4_|C5_|Servo\/AA01_J3)/,
  };
  const visibleLeads={
    mount:['FL','FL-M'],feedback:['FL','FL-M','FL-H','ENCF'],tap:['JAW_R'],entry:[],
    cooler:['BLE','RF','FAN','NT2','NT3','NT4'],drivers:['NT0','NT1'],power:['MON','SENSE','NT2','NT3','NT4'],feed:['RF'],under:['FL','FR','RL','RR','BAT','PING','ENCF','ENCR']
  };
  function trace(){
    const net=select.value,service=id==='service';
    const selected=lead.value?schedule[Number(lead.value)-1]:null;
    const probe=selected&&/^T[0-9]$/.test(selected.net)?selected.net:'';
    const match=(r,i)=>probe?r.net===probe:(!lead.value||+lead.value===i+1)&&(!port.value||r.disconnect===port.value)&&(!net||r.net===net);
    const hits=service?schedule.filter(match):[];
    const picked=service&&(net||lead.value||port.value);
    pcb.traceMounted(id==='deck'?'':probe||net);
    if(id==='deck')pcb.highlight(net);
    for(const [m,w] of leads){
      m.visible=service?match(schedule[w.circuit-1],w.circuit-1):visibleLeads[id]?.includes(w.group)??(!filters[id]&&id!=='deck');
      if(id==='plugs')m.visible=true;
      // Route highlighting leaves the physical curve and its endpoints intact.
      if(!m.userData.jacket)m.userData.jacket=m.material;
      if(picked&&m.visible){
        if(!m.userData.tracer){
          const tracer=m.userData.tracer=m.material.clone();
          tracer.emissive.set('#37f3d5');tracer.emissiveIntensity=.42;
        }
        m.material=m.userData.tracer;
      }else m.material=m.userData.jacket;
    }
    for(const m of parts){
      let name=m.name;
      m.visible=!filters[id]||filters[id].test(name);
      if(id==='tap'&&underside&&name.endsWith('_seal'))m.visible=false;
      if(picked){
        const socket=name.startsWith('Post/');
        const dock=name.startsWith('Dock/');
        m.visible=socket?hits.some(r=>isPost(m,r)):dock?hits.some(r=>name.startsWith('Dock/'+r.disconnect+'/')):
          hits.some(r=>{
            const g=r.disconnect,corner=g.slice(0,2);
            if(name.startsWith('AZ_AA'))return name.startsWith('AZ_'+r.source+'_');
            if(g.endsWith('-M')||g.endsWith('-H')){
              return name==='Axle/'+g[0]||name.startsWith('Decoder/'+g[0]+'/')||
                (g.endsWith('-H')?(name==='Hall/'+corner||name.startsWith('Pickup/'+corner+'/')):name.startsWith(corner+'/PH'));
            }
            if(name.startsWith('Header_'+g)||name.startsWith('Plug_'+g)||name.startsWith('Pin_'+g+'.'))return true;
            if(/^([FR][LR])$/.test(g))return name.startsWith(g+'/PH');
            if(/^ENC[FR]$/.test(g))return name==='Axle/'+g.at(-1)||name.startsWith('Decoder/'+g.at(-1)+'/');
            if(['PAN','JAW_L','JAW_R'].includes(g))return name.startsWith('AK_'+g+'_')||m.userData.card==='AA01';
            if(g==='RF')return name.startsWith('AQ_')||m.userData.card==='B10';
            if(g==='CAM')return name.startsWith('AM_');
            if(r.awg==='post'){
              const board={DRVL:'B09',DRVR:'B09',M:'B56',IMU:'AV02'}[g]||r.destination.split('.')[0];
              return name==='AF01'||m.userData.card===board||(g==='AA4'&&name.startsWith('Servo/R99'));
            }
            if(g.startsWith('NT'))return name==='AF01'||name.startsWith('Probe/'+r.source.split(' ').at(-1)+'/')||m.userData.card==='Q01';
            const ids={PING:'B15',BLE:'B13'};
            return !!m.userData.card&&ids[g]===m.userData.card;
          });
      }
    }
    $('qPath').replaceChildren(...hits.slice(0,10).map(r=>{
      const p=document.createElement('p');
      const segment=wires.find(w=>schedule[w.circuit-1]===r);
      p.textContent=r.source+' → '+r.disconnect+' ['+r.pin+'] → '+r.destination+'  ·  '+
        (r.awg==='post'?'Socket post':r.awg==='coax'?'Coax':r.awg+' AWG')+
        (segment?' · '+segment.mm.toFixed(1)+' mm'+(r.disconnect.startsWith('NT')?' + bead tail':''):'');
      return p;
    }));
    if(hits.length>10)$('qPath').append((hits.length-10)+' more · filter by port or circuit');
    $('afPins').textContent=net?(contacts[net]||[]).join('  ·  '):'';
    draw();
  }
  port.onchange=()=>{select.value='';options();trace()};
  lead.onchange=()=>{select.value='';trace()};
  $('qFocus').onclick=focus;
  $('qAll').onclick=()=>show('service');
  const gallery=studio(key=>{
    if(key==='j1'){
      location.hash='view-built?detail=j1';return;
    }
    if(views[key]){location.hash='view-'+key;return}
    const wire=wires.find(w=>w.name===key||w.name===key+'.feed');
    if(!wire)return;
    history.replaceState(null,'','#compact-wiring');
    show('service');port.value=wire.group;options();lead.value=wire.circuit;trace();focus();
  },boards);
  function frame(center,span,position,zoom=1){
    width=span;
    if(position)cam.position.copy(position);
    else cam.position.sub(orbit.target).normalize().multiplyScalar(510).add(center);
    cam.zoom=zoom;orbit.target.copy(center);orbit.update();resize(true);
  }
  let lift=0;
  const install=await installation(parts,leads,{
    read,scene,chassis,cam,orbit,frame,getWidth:()=>width,
    draw(f=0){
      renderer.shadowMap.needsUpdate=true;
      // Only track the overall stack in the full view. Preserve manual pans,
      // macro camera framing and user zoom while scrubbing an insertion.
      if(id==='built'&&width===views.built[4]+lift&&cam.zoom===1){
        const grow=66*f,dz=(grow-lift)*.69;
        orbit.target.z+=dz;cam.position.z+=dz;lift=grow;
        width=views.built[4]+grow;orbit.update();resize(true);
      }else draw();
    }
  });
  const related={
    power:['AGL','AGS','B56','N01'],cooler:['AGL','AGS'],heat:['AGL','AGS','B56','Q01'],
    controller:['B10','AQ'],feed:['AQ'],drivers:['B09','Z02'],camera:['B14','B14R'],
    sonar:['B15'],imu:['AV02'],tap:['AA01'],entry:['AA01','AGS'],scope:['AA01'],
    reservoir:['AF01','AGS'],under:['AF01','AX','HA'],feedback:['AX','HA'],mount:['HA'],built:['AF01','AX','HA','B56']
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
    install.stop();
    if(id==='drive')run.close();
    if(id==='demo')replay.close();
    id=key;
    $('afInfo').scrollTop=0;
    const live=id==='drive',simulation=live||id==='demo',deck=id==='deck',service=id==='service';
    const chart=study.show(id);
    const [title,desc,position,target,span,metrics]=views[id];
    shadow.visible=id==='built';
    renderer.shadowMap.enabled=sun.castShadow=!simulation&&!deck&&!chart&&!['service','camera','studio'].includes(id);
    renderer.shadowMap.needsUpdate=renderer.shadowMap.enabled;
    $('afTitle').textContent=title;$('afDesc').textContent=desc;
    $('afFacts').replaceChildren(...metrics.map(([k,v])=>{
      const d=document.createElement('div'),b=document.createElement('b');b.textContent=v;d.append(k,b);return d;
    }));
    for(const [panel,visible] of Object.entries({afDrive:live,afSwitch:id==='guard',akPanel:id==='tap',demoPanel:id==='demo',
      builtViews:id==='built',qHarness:service,afLinks:deck,afNetLabel:deck||service,afNet:deck||service}))
      $(panel).hidden=!visible;
    all('[data-af]').forEach(b=>b.setAttribute('aria-pressed',String(b.dataset.af===id)));
    $('akFace').textContent=underside?'See component side':'Inspect underside';
    $('akNote').textContent=underside?'Seal hidden to expose the two solder windows.':'Power and return remain continuous across the tap.';
    select.value=port.value='';options();
    for(const o of select.options)o.hidden=deck&&!!o.value&&!contacts[o.value];
    boardLinks(id);
    view.hidden=chart||id==='studio';
    chassis.visible=!view.hidden&&!deck;
    for(const [k,g] of Object.entries(groups))
      g.visible=id==='under'?['deck','electronics','switch'].includes(k):true;
    renderer.setPixelRatio(Math.min(2.5,Math.max(devicePixelRatio,simulation?1:2)));
    pan.open(id);run.preview(id==='camera');
    orbit.maxZoom=deck?140:100;
    width=span;lift=0;
    cam.zoom=1;cam.position.set(...(id==='tap'&&underside?[144,-40,22]:position));orbit.target.set(...target);
    orbit.update();pcb.show(deck);resize();trace();
    install.open(id);
    gallery(id==='studio');
    $('afHint').hidden=id==='studio'||deck||chart;
    $('afHint').textContent='Drag to orbit · Scroll to zoom · Right-drag to pan';
    if(simulation){
      levers.MAIN.rotation.y=levers.CUT.rotation.y=0;
      if(live)run.open();else replay.open();
    }else switches();
  }
  // Change only the camera. Keep the entire chassis, roof and wiring
  // installed so that these macro views also reveal real obstructions.
  for(const b of all('#builtViews button'))b.onclick=()=>{
    const closeup=b.value==='j1';
    history.replaceState(null,'',closeup?'#view-built?detail=j1':'#view-built');
    if(closeup){
      // Frame both halves at the current insertion depth. Leave orbit and
      // manual zoom undisturbed when scrubbing the remaining stroke.
      const bounds=new T.Box3();
      for(const p of parts)if(p.name.startsWith('Post/AA1/'))bounds.expandByObject(p);
      const center=bounds.getCenter(new T.Vector3());
      frame(center,Math.max(23,bounds.getSize(new T.Vector3()).z*1.45),
        center.clone().add(new T.Vector3(134,-510,147)));
      return;
    }
    const full=b.value==='full',top=b.value==='top';
    const [,,position,target,span]=views.built;
    lift=full?66*install.extent:0;
    width=full?span+lift:top?121:120;
    cam.zoom=1;
    cam.position.set(...(full?position:top?[-32,-190,550]:[-483,-222,-187]));
    orbit.target.set(...(full?target:top?[3,0,51]:[-108,-18,44]));
    if(full){cam.position.z+=lift*.69;orbit.target.z+=lift*.69}
    orbit.update();resize();
  };

  $('akFace').onclick=()=>{underside=!underside;show('tap')};
  all('[data-af]').forEach(b=>b.onclick=()=>{
    const key=b.dataset.af;
    const board=['studio','deck'].includes(key)?new URLSearchParams(location.hash.split('?')[1]).get('board'):null;
    const hash=(key==='studio'?'#compact-studio':'#view-'+key)+(board?'?board='+encodeURIComponent(board):'');
    if(id==='demo'){location.hash=hash;return}
    history.replaceState(null,'',hash);
    show(key);
  });
  window.addEventListener('leave-compact',()=>{
    pcb.pause();install.stop();study.show('');pan.open('');
    if(id==='drive'||id==='demo')show('built')
  });
  select.onchange=()=>{port.value='';options();trace()};
  function byLink(){
    const link=location.hash.slice(1).split('?')[0];
    const alias={'live-drive':'drive','drive-demo':'demo','servo-input':'entry','compact-wiring':'service',
      'motor-fit':'mount','motor-drivers':'drivers','motion-sensors':'imu','connectors':'plugs','antenna':'feed','pan':'camera'};
    const key=alias[link]||link.replace(/^view-/,'');
    show(Object.hasOwn(views,key)?key:'studio');
    if(key==='built'&&new URLSearchParams(location.hash.split('?')[1]).get('detail')==='j1')
      document.querySelector('#builtViews button[value=j1]').click();
  }
  return {byLink};
}
