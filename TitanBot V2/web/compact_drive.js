import * as T from 'three';
import {contact} from '/studio_light.js';

const $=id=>document.getElementById(id);
const wheels=['FL','FR','RL','RR'];
const buttons=Array.from(document.querySelectorAll('[data-axis]'));
const labels=['Speed','Monitor','Logic minimum','Servo output','Drive rail','Bus drop','Board','Radio','Battery'];
const vec=(...v)=>new T.Vector3(...v);
const axisY=vec(0,1,0);
const fmt=(v,n=2)=>Number(v).toFixed(n);

// Preserve the STEP coordinates at joint zero. The rotating roller shell and
// core sit on the bearing axis. The screws and bearing supports follow the rim.
function runningGear(group){
  const pivots=wheels.map((w,i)=>{
    const hand=[-1,1,1,-1][i],z=[15.10,15.20,15.20,15.10][i];
    const origin=vec(i<2?60.4:-60.4,i%2?-62:62,z);
    const joint=()=>{
      const g=new T.Group();
      g.position.copy(origin);group.add(g);return g;
    };
    const hub=joint(),shaft=joint();
    const rollers=Array.from({length:9},(_,j)=>{
      const a=2*Math.PI*j/9,g=new T.Group();
      g.position.set(-24.8*Math.sin(a),0,-24.8*Math.cos(a));hub.add(g);
      return {g,axis:vec(1,hand,0).normalize().applyAxisAngle(axisY,a)};
    });
    return {hub,shaft,rollers,origin};
  });
  for(const part of [...group.children]){
    if(!part.isMesh)continue;
    const [w,tag]=part.name.split('/'),i=wheels.indexOf(w);
    if(i<0 || /^AD|^TT_(?!shaft)/.test(tag))continue;
    const {hub,shaft,rollers,origin}=pivots[i];
    part.position.sub(origin);
    if(/^(Roller|Core|Inner_bush|Outer_bush)_/.test(tag)){
      // The right module is rotated 180 degrees about the chassis vertical.
      const j=Number(tag.split('_').at(-1))-1;
      const {g}=rollers[i%2?(9-j)%9:j];
      part.position.sub(g.position);g.add(part);
    }else if(/^(Axle_shaft|Drive|Magnet|Wheel_nut)_/.test(tag))shaft.add(part);
    else hub.add(part);
  }
  return s=>pivots.forEach(({hub,shaft,rollers,origin},i)=>{
    hub.rotation.y=s?.hubs[i]||0;
    // The visible 4195 output, magnet and wheel stay together downstream of gear play.
    shaft.rotation.y=s?.hubs[i]||0;
    hub.position.y=origin.y+(i%2?-1:1)*(s?.axial_mm[i]||0);
    rollers.forEach(({g,axis},j)=>g.quaternion.setFromAxisAngle(axis,s?.rollers[i][j]||0));
  });
}

// Print the same 50 mm reference bars on each obstacle face in the world
// and the lens view. Material only, no change to the collision envelopes.
function target(id,width,height){
  const c=document.createElement('canvas'),g=c.getContext('2d');
  c.width=width*2;c.height=height*2;g.scale(2,2);
  g.fillStyle='#203343';g.fillRect(0,0,width,height);
  g.fillStyle='#304757';g.fillRect(5,5,width-10,height-10);
  const color=['#f1b050','#49dccc','#cf8c76','#6ec0f7'][id%4];
  g.fillStyle=color;
  g.fillRect(0,0,width,6);
  g.fillRect(0,height-6,width,6);
  for(let x=width/2;x<width;x+=50){
    for(const u of [x,width-x])g.fillRect(u-1,height-16,2,10);
  }
  g.translate(width/2,height/2);
  g.strokeStyle='#c4dbe0';g.lineWidth=1.6;
  g.beginPath();g.arc(0,0,Math.min(height*.31,width*.29),0,Math.PI*2);g.stroke();
  g.font='bold 28px monospace';g.textBaseline='middle';g.textAlign='center';
  g.fillText(String(id+1).padStart(2,'0'),0,1);
  const map=new T.CanvasTexture(c);map.colorSpace=T.SRGBColorSpace;
  return new T.MeshStandardMaterial({map,roughness:.86});
}

function room(scene,world){
  const arena=new T.Group();
  arena.visible=false;
  scene.add(arena);
  const mat=new T.MeshStandardMaterial({color:0x354a5b,roughness:.9});
  const floor=new T.Mesh(new T.PlaneGeometry(2600,2100),new T.MeshStandardMaterial({color:0x192734}));
  floor.position.z=-.5;arena.add(floor);
  const grid=new T.GridHelper(2600,52,0x58818f,0x31495a);
  grid.rotation.x=Math.PI/2;arena.add(grid);
  for(const [i,[x,y,w,d,h]] of world.blocks.entries()){
    let material=mat;
    if(i>=4){
      const a=target(i-4,d*1000,h*1000),b=target(i-4,w*1000,h*1000);
      material=[a,a,b,b,mat,mat];
    }
    const geometry=new T.BoxGeometry(w*1000,d*1000,h*1000);
    if(i>=4){
      // BoxGeometry lays out ±X with Z across the face. The room is Z up.
      // Rotate the face UVs so the 50 mm marks run along each bottom edge.
      const uv=geometry.getAttribute('uv');
      for(let k=0;k<12;k++){
        const u=uv.getX(k),v=uv.getY(k);
        if(k<4)uv.setXY(k,v,1-u);
        else if(k<8)uv.setXY(k,1-v,u);
        else uv.setXY(k,1-u,1-v);
      }
    }
    const box=new T.Mesh(geometry,material);
    box.position.set(x*1000,y*1000,h*500);arena.add(box);
    const edge=new T.LineSegments(new T.EdgesGeometry(box.geometry),new T.LineBasicMaterial({color:0x7896a9}));
    box.add(edge);
  }
  return arena;
}

function plot(history){
  const canvas=$('afScope'),ctx=canvas.getContext('2d'),w=canvas.clientWidth,h=canvas.clientHeight;
  if(!w || !h || !history.length)return;
  if(canvas.width!==w*2 || canvas.height!==h*2){canvas.width=w*2;canvas.height=h*2}
  ctx.setTransform(2,0,0,2,0,0);ctx.clearRect(0,0,w,h);
  ctx.strokeStyle='#273744';ctx.lineWidth=1;ctx.beginPath();
  for(let i=1;i<6;i++){ctx.moveTo(w*i/6,0);ctx.lineTo(w*i/6,h)}
  for(let i=1;i<4;i++){ctx.moveTo(0,h*i/4);ctx.lineTo(w,h*i/4)}
  ctx.stroke();
  const end=history.at(-1)[0];
  for(const [index,color,scale] of [[1,'#7aefd0',5],[2,'#ffb65a',1]]){
    ctx.strokeStyle=color;ctx.lineWidth=1.6;ctx.beginPath();
    for(const point of history){
      const x=w*(1-(end-point[0])/6),y=h-4-(h-8)*point[index]/scale;
      ctx.lineTo(x,y);
    }
    ctx.stroke();
  }
}

export function driveView(scene,chassis,parts,world,draw,pan,frame){
  const arena=room(scene,world),spin=runningGear(parts),keys=new Set(),history=[];
  let socket=null,latest=null,wide=false,values=[],pulse=null,raf=null;
  const send=(op,extra={})=>{
    if(socket?.readyState===WebSocket.OPEN)socket.send(JSON.stringify({op,...extra}));
  };
  const manual=()=>latest?.owner && !latest.demo && latest.trip==='armed';
  const pressed=k=>Number(keys.has(k));
  // Match the free body and retractable support in grasp.Fixture. These
  // are arena objects, so neither follows the chassis after a drop.
  const token=new T.Group(),tray=new T.Group();
  function block(parent,x,y,z,color,dz=0){
    const box=new T.Mesh(new T.BoxGeometry(x,y,z),new T.MeshStandardMaterial({color,roughness:.54}));
    box.position.z=dz;parent.add(box);
  }
  block(token,18,1,30,0x2aafa2);
  for(const z of [-10,10])block(token,18.04,1.002,1.15,0xd6f6dd,z);
  block(tray,22,6,2,0x9baeba);
  tray.position.set(166,0,80.95);
  token.visible=tray.visible=false;
  arena.add(token,tray);
  const shade=new T.Group();
  shade.add(contact(192,88,.58));
  for(const x of [-60.4,60.4])for(const y of [-62,62]){
    const patch=contact(38,22,.86);patch.position.set(x,y,.05);shade.add(patch);
  }
  arena.add(shade);
  function place(s,absolute){
    const [x,y,z,qw,qx,qy,qz]=s.pose;
    arena.position.set(absolute?0:-1000*x,absolute?0:-1000*y,0);
    chassis.quaternion.set(qx,qy,qz,qw);
    chassis.position.set(absolute?1000*x:0,absolute?1000*y:0,z*1000).add(vec(0,0,-15.15).applyQuaternion(chassis.quaternion));
    shade.position.set(1000*x,1000*y,.2);
    shade.rotation.z=s.xyh[2];shade.visible=true;
    spin(s);
  }
  const command=$('amCommand'),grip=$('amClose');
  grip.oninput=control;
  $('amRelease').onclick=()=>{grip.value=0;control()};
  $('amToken').onclick=()=>{clear();send('payload')};
  command.oninput=control;
  $('amZero').onclick=()=>{command.value=0;control()};
  function control(){
    if(latest?.owner) send('axes',{axes:[pressed('w')-pressed('s'),pressed('a')-pressed('d'),pressed('q')-pressed('e'),Number(command.value)/36,Number(grip.value)/100]});
  }
  function key(k,down){
    if(down && manual())keys.add(k);else keys.delete(k);
    buttons.find(b=>b.dataset.axis===k)?.classList.toggle('held',keys.has(k));
    control();
  }
  function clear(){
    command.value=grip.value=0;
    keys.clear();buttons.forEach(b=>b.classList.remove('held'));
  }
  function stop(){clear();send('stop')}
  function disable(){
    command.disabled=$('amZero').disabled=grip.disabled=$('amRelease').disabled=$('amToken').disabled=true;
    $('arRun').disabled=true;$('arValue').textContent='';
    $('afQueue').disabled=true;$('afFeedback').textContent='';
    for(const b of [...buttons,$('afArm'),$('afReset'),$('afTest')])b.disabled=true;
  }
  for(const b of buttons){
    b.onpointerdown=e=>{b.setPointerCapture(e.pointerId);key(b.dataset.axis,true)};
    b.onlostpointercapture=b.onpointerup=b.onpointercancel=()=>key(b.dataset.axis,false);
    b.oncontextmenu=e=>e.preventDefault();
  }
  window.addEventListener('keydown',e=>{
    if(!socket||e.altKey||e.ctrlKey||e.metaKey||e.repeat)return;
    if(e.key==='Escape'){stop();return}
    if(/^[qweasd]$/i.test(e.key))key(e.key.toLowerCase(),true);
  });
  window.addEventListener('keyup',e=>{if(socket && /^[qweasd]$/i.test(e.key))key(e.key.toLowerCase(),false)});
  function blur(){if(socket && latest?.owner)stop();clear()}
  window.addEventListener('blur',blur);
  document.addEventListener('visibilitychange',()=>{if(document.hidden)blur()});
  $('afArm').onclick=()=>{
    if(latest?.jaw_phase===1)send('inspect',{session:latest.session});
    else send('arm');
  };
  $('afReset').onclick=()=>{clear();send('reset')};
  $('afStop').onclick=stop;
  $('arRun').onclick=()=>{clear();send('test',{sonar:$('arLive').value})};
  $('afTest').onclick=()=>{clear();send('test')};
  $('afQueue').onclick=()=>{clear();send('test',{queue:true})};
  $('afCamera').onclick=()=>{
    wide=!wide;frame(wide);$('afCamera').textContent=wide?'Follow':'Wide view';
    if(latest)paint();
  };
  function paint(){
    raf=null;
    const s=latest;
    if(!socket||!s)return;
    place(s,wide);
    pan.set(36*(s.pan_position??0));
    pan.actuate(s.jaw_us,s.payload?.joints);
    token.visible=!!s.payload;tray.visible=!!s.payload?.support;
    if(s.payload){
      const {width,position,rotation:[w,x,y,z]}=s.payload;
      token.position.fromArray(position).multiplyScalar(1000);
      token.scale.y=width;
      token.quaternion.set(x,y,z,w);
    }
    command.disabled=$('amZero').disabled=grip.disabled=$('amRelease').disabled=!manual();
    $('dualLive').textContent='Motor  '+s.motor576.join('  ·  ')+'\nHub     '+s.hub64.join('  ·  ');
    const p=s.power;
    $('atLive').hidden=!p.regulators;
    if(p.regulators){
      const [logic,servo]=p.regulators.junction;
      $('atLive').textContent='Junction estimates · logic '+fmt(logic,1)+' °C · servo '+fmt(servo,1)+' °C · sink '+fmt(p.regulators.sink,1)+' °C';
    }
    const sv=s.gate.power?fmt(Math.min(s.gate.voltage,p.servo_V),3)+' V':'Gated off';
    [fmt(s.speed,3)+' m/s',fmt(s.V)+' V · '+fmt(s.A)+' A',fmt(p.logic_V,3)+' V',sv,fmt(s.VM,3)+' V',
     fmt(p.pack_drop_V,3)+' V',fmt(s.degC,1)+' °C',s.signal?fmt(s.rssi,0)+' dBm':'Link lost',fmt(p.terminal_W,2)+' W'].forEach((v,i)=>values[i].textContent=v);
    const other=s.busy&&!s.owner,check=s.jaw_phase===1;
    const ok=s.cooling?.tach_ok && s.cooling?.probe_ok && s.cooling.rise_C<=60 && !s.guard?.cause;
    const ready=!s.range_demo&&!s.payload&&!s.busy&&!s.brake&&s.signal&&s.fault==='clear'&&ok;
    $('afArm').textContent=check?'Jaws checked':'Arm';
    $('afArm').disabled=!ready||(!check&&s.jaw_phase!==2);
    $('arLive').disabled=!!s.range_demo||s.busy;
    if(s.range_demo)$('arLive').value=s.range_demo;
    const echo=s.sonar;
    $('arValue').textContent=echo?'Front · '+(echo.cm?fmt(echo.cm,1)+' cm':'blocked')+' / '+
      (echo.error||(echo.width_us?echo.width_us+' µs':'waiting for echo')):'';
    $('arRun').disabled=$('amToken').disabled=$('afQueue').disabled=$('afTest').disabled=!ready||s.jaw_phase!==2;
    const rf=s.radio;
    $('afFeedback').textContent=rf ? (s.trip==='armed'?'Link age '+rf.age+' ms':s.trip==='timeout'?'Timeout at '+rf.age+' ms':'5 m · External antenna')+'   /   '+rf.late+' stale packets rejected':'';
    $('afReset').disabled=other;
    for(const b of buttons)b.disabled=!manual();
    $('afStatus').textContent=other?'Another viewer has control. Stop remains available.':
      s.payload?'50 g · '+(s.payload.support?'Closing on supported token':s.busy?'Tray withdrawn':!s.signal?'Link lost · Reset to repeat':'Stopped · Reset to repeat')+' · Δz '+fmt(s.payload.z,2)+' mm':
      !s.signal?'Link lost · '+(s.brake?'Braking':s.trip)+' · Reset to reconnect.':
      s.brake?'Braking · waiting for neutral':
      s.range_demo?(s.demo?'Approaching marker 01 · '+(echo.fault_us===null?'Forward':echo.case):
        (s.trip==='range'?'Stopped by sonar':'Stopped · '+s.trip)+' · Reset to repeat.'):
      s.trip==='range'?'Front range stop · Check the path before arming.':
      s.demo&&rf?.queue?(rf.delay?'Last commands held in transit.':'Driving forward. Transmission stops at 1.2 s.'):
      s.demo?'Running the three-second drive and radio test.':
      rf?.queue&&s.trip==='timeout'?'Stopped on stale commands. Reset to repeat.':
      manual()?'Armed · Hold WASD to move, QE to turn.':
      !ok?'Waiting for temperature and blower checks.':
      check?'Confirm the simulated jaws are clear before arming.':'Ready · Arm to drive or start a test.';
    $('afHint').textContent='Simulated   ·   '+fmt(s.t,1)+' s   ·   '+fmt(s.xyh[0])+' m, '+fmt(s.xyh[1])+' m   ·   '+fmt(s.xyh[2]*180/Math.PI,0)+'°   ·   '+(s.collision?'Contact recorded':'50 mm grid');
    plot(history);draw();
  }
  function open(){
    disable();arena.visible=true;wide=false;frame(false);
    $('afCamera').textContent='Wide view';
    $('afStatus').textContent='Connecting to the simulator…';
    values=labels.map(name=>{
      const row=document.createElement('div'),v=document.createElement('b');
      v.textContent='—';row.append(name,v);$('afFacts').append(row);return v;
    });
    const ws=new WebSocket('ws://'+location.host+'/af-sim');socket=ws;
    ws.onmessage=event=>{
      if(ws!==socket)return;
      const s=JSON.parse(event.data);
      if(!s.compact||!s.power)return;
      latest=s;
      if(!manual())clear();
      if(history.length&&s.t<history.at(-1)[0])history.length=0;
      if(!history.length||history.at(-1)[0]!==s.t)history.push([s.t,s.A,s.power.pack_drop_V]);
      while(history.length&&history[0][0]<s.t-6)history.shift();
      if(raf===null)raf=requestAnimationFrame(paint);
    };
    ws.onclose=()=>{
      if(ws!==socket)return;
      clearInterval(pulse);cancelAnimationFrame(raf);raf=null;latest=null;clear();disable();
      $('afStatus').textContent='Disconnected. Reopen Drive to reconnect.';
    };
    pulse=setInterval(control,60);
  }
  function close(){
    blur();socket?.close();socket=null;latest=null;clearInterval(pulse);
    cancelAnimationFrame(raf);raf=null;history.length=0;arena.visible=false;
    token.visible=tray.visible=false;
    arena.position.set(0,0,0);shade.visible=false;
    chassis.position.set(0,0,0);chassis.quaternion.identity();spin(null);
  }
  return {open,close,place,arena,preview:on=>{arena.visible=on;shade.visible=false}};
}
