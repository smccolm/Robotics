// Y22 inspection layer in the installed chassis coordinate system (millimetres).
import * as T from 'three';
import {flexible} from '/flex4195.js';
import {verifyBinary} from '/installed.js';

const $=id=>document.getElementById('bat'+id);
const material=(color,metalness=.04,roughness=.34)=>new T.MeshStandardMaterial({color,metalness,roughness});
function label(width,height,paint){
  const canvas=document.createElement('canvas');
  canvas.width=1200;canvas.height=Math.round(1200*height/width);
  const ctx=canvas.getContext('2d');
  ctx.scale(1200/width,1200/width);
  ctx.textBaseline='middle';
  paint(ctx);
  const map=new T.CanvasTexture(canvas);
  map.colorSpace=T.SRGBColorSpace;map.anisotropy=8;
  const mesh=new T.Mesh(new T.PlaneGeometry(width,height),
    new T.MeshStandardMaterial({map,transparent:true,roughness:.47,depthWrite:false}));
  mesh.renderOrder=2;
  return mesh;
}
function ink(c,x,y,h,s,color='#eef3f5'){
  c.fillStyle=color;c.font='bold '+h+'px Arial';c.fillText(s,x,y);
}
function mesh(parent,geometry,finish,x,y,z){
  const object=new T.Mesh(geometry,finish);
  object.position.set(x,y,z);
  object.castShadow=object.receiveShadow=true;
  parent.add(object);return object;
}
function details(){
  const group=new T.Group(),boot=material('#222930',.05,.48),collar=material('#323e46',.2,.38);
  const amber=material('#f5a21c',.04,.31),gold=material('#dda148',.79,.31);
  function barrel(x,y,z,r1,r2,length,m,alongY=false){
    const obj=mesh(group,new T.CylinderGeometry(r1,r2,length,64),m,x,y,z);
    if(!alongY)obj.rotation.x=Math.PI/2;
    return obj;
  }
  for(const x of [6,11]){
    barrel(x,-20.94,36,1.43,1.18,2.16,boot,true);
    barrel(x,-20.15,36,1.58,1.58,.53,collar,true);
    barrel(x,-21.44,36,1.27,1.27,.19,collar,true);
  }
  // Recess the sockets into the pilot in the unconnected inspection view.
  const pilot=new T.Shape();
  const sides=[[-4.3,-1.75],[4.3,-1.75],[4.3,1.03],[3.58,1.75],[-3.58,1.75],[-4.3,1.03]];
  for(const [i,p] of sides.entries())i?pilot.lineTo(...p):pilot.moveTo(...p);
  pilot.closePath();
  for(const x of [-2.5,2.5]){
    const hole=new T.Path();hole.absarc(x,0,1.29,0,2*Math.PI,true);pilot.holes.push(hole);
    const socket=mesh(group,new T.LatheGeometry([[1.14,0],[1.24,0],[1.24,5.12],[1.16,5.24],
      [1.05,5.24],[.97,5.12],[.97,.12],[0,.12]].map(p=>new T.Vector2(...p)),72),
      gold,8.5+x,-13.5,36);
    socket.material.side=T.DoubleSide;
  }
  const nose=mesh(group,new T.ExtrudeGeometry(pilot,{depth:5.91,bevelThickness:.045,bevelSize:.045,
    curveSegments:48,bevelSegments:4}),amber,8.5,-7.545,36);
  nose.rotation.x=Math.PI/2;
  const stamp=label(9.5,5,c=>{
    ink(c,.25,1.1,1.65,'XT30','#734305');ink(c,.22,3.65,1.65,'+','#734305');ink(c,7.65,3.65,1.65,'−','#734305');
  });
  stamp.position.set(8.5,-16.65,38.612);group.add(stamp);
  return group;
}

function graph(canvas,profile,at){
  const g=canvas.getContext('2d'),w=canvas.clientWidth,h=canvas.clientHeight;
  if(!w||!h)return;
  const factor=Math.min(devicePixelRatio*1.5,3);
  if(canvas.width!==Math.round(w*factor)||canvas.height!==Math.round(h*factor)){
    canvas.width=Math.round(w*factor);canvas.height=Math.round(h*factor);
  }
  g.setTransform(factor,0,0,factor,0,0);g.clearRect(0,0,w,h);
  const rows=profile.values,last=rows.length-1,max=Math.ceil(profile.stats.peak_W/5)*5;
  const x=i=>38+i/last*(w-47),y=p=>h-8-(h-17)*p/max;
  g.font='11px Consolas,monospace';g.fillStyle='#a9becb';
  g.textBaseline='middle';
  for(const level of [0,.5,1]){
    g.fillText((max*level)+' W',0,y(max*level));
    g.strokeStyle='#334550';g.beginPath();g.moveTo(38,y(max*level));g.lineTo(w-9,y(max*level));g.stroke();
  }
  g.beginPath();
  for(let i=0;i<=last;i++)g.lineTo(x(i),y(rows[i][1]));
  g.strokeStyle='#72e3cc';g.lineWidth=1.6;g.stroke();
  g.lineTo(x(last),y(0));g.lineTo(x(0),y(0));g.closePath();
  const grad=g.createLinearGradient(0,0,0,h);
  grad.addColorStop(0,'#3dc5aa66');grad.addColorStop(1,'#3dc5aa04');g.fillStyle=grad;g.fill();
  const peak=profile.stats.peak_tick;
  g.fillStyle='#f1b16a';g.beginPath();g.arc(x(peak),y(rows[peak][1]),3.6,0,Math.PI*2);g.fill();
  g.fillStyle='#f6fafa';g.fillRect(x(at)-.6,2,1.2,h-5);
  g.beginPath();g.arc(x(at),y(rows[at][1]),4.2,0,Math.PI*2);g.fill();g.lineWidth=1;
}

// Cameras are local to the chassis. The same timeline drives the MP4 and scrubber.
export const shots={
  load:[[0,-110,26],165,[85,-182,128]],
  slide:[[0,-54,18],243,[169,-191,171]],
  keeper:[[0,-49,4],143,[126,-225,95]],
  pins:[[0,-40,-1],121,[72,-230,-109]],
  clips:[[0,-49,22],95,[22,-115,188]],
  plug:[[5,-13,34],66,[58,-165,172]],
  bay:[[0,-9,13],171,[100,-242,182]],
  pack:[[0,0,17],144,[87,-170,156]]
};
export function batteryMotion(parts,pair,job,table){
  const moving=new Map(),clips=[],lookup=new Map(parts.map(m=>[m.name,m]));
  for(const [g,names] of Object.entries(job.groups))for(const name of names){
    const m=lookup.get(name);
    if(!m)throw Error('Missing bay part '+name);
    moving.set(m,[g,m.position.clone()]);
    if(g.startsWith('clip')){
      const p=m.geometry.attributes.position;
      clips.push([m,p,p.array.slice(),g==='clip1'?-19:19]);
    }
  }
  const curves=pair.map(([mesh,w])=>[mesh,mesh.geometry,flexible(w),job.steps[0].curves[w.name]]);
  const total=job.steps.reduce((s,x)=>s+x.seconds,0);
  const steps=job.steps.slice().reverse();
  const snap=job.report.snap;
  function pose(time,back=false){
    let dt=0,active;
    const shift={};
    for(const s of steps){
      const t=T.MathUtils.smoothstep(time,dt,dt+s.seconds);
      if(!active&&time<dt+s.seconds)active=s;
      for(const [key,v] of Object.entries(s.move)){
        const d=shift[key]??=new T.Vector3();
        d.addScaledVector(new T.Vector3(...v),1-t);
      }
      dt+=s.seconds;
    }
    for(const [m,[g,home]] of moving)m.position.copy(home).add(shift[g]);
    for(const [m,p,base,x] of clips){
      const d=-m.position.y;
      let a=0;
      for(let i=1;i<snap.travel.length;i++)if(d>=snap.travel[i-1]&&d<snap.travel[i])
        a=T.MathUtils.mapLinear(d,snap.travel[i-1],snap.travel[i],snap.spread[i-1],snap.spread[i]);
      for(let i=0;i<p.count;i++){
        const arm=T.MathUtils.clamp((base[3*i]-x)/.85,-1,1)*T.MathUtils.clamp((base[3*i+1]+41.75)/1.7,0,1);
        p.setX(i,base[3*i]+arm*a);
      }
      p.needsUpdate=true;
    }
    const pull=shift.BAT.y/10;
    for(const [m,home,flex,track] of curves){
      let j=1;
      while(j<track.length-1&&track[j][0]<pull)j++;
      const [x,start]=track[j-1],[y,end]=track[j];
      m.geometry=pull?flex.update(table,start,end,(pull-x)/(y-x)):home;
    }
    const s=active||steps.at(-1);
    return {stage:steps.indexOf(s),shot:s.camera,title:back?s.label:s.fit};
  }
  return {total,steps,pose};
}

export function batteryView({parts,leads,renderer,frame,orbit,draw,read}){
  const pack=parts.find(m=>m.name==='Bay/Y22_Factory_pack_1');
  const viewItems=parts.filter(m=>/^(Bay\/|PackLeads\/|Base\/(Quick_keeper_|Detent_pin_|Retaining_clip_|End_stop_)|AZ_BAT)/.test(m.name));
  const sticker=label(40,19,c=>{
    c.fillStyle='#142a41';c.fillRect(0,0,40,19);
    ink(c,2,4,3.2,'Y22    /    MJ1','#88f6d3');
    ink(c,2,9,2.35,'3S1P    10.8 V    3.5 Ah');
    ink(c,2,13,1.85,'10 A CONT.     12.6 V MAX');
    ink(c,2,16.3,1.55,'REMOVE TO CHARGE','#a0c3e0');
  });
  sticker.position.set(0,13,25.22);pack.add(sticker);
  // The original pilot is a solid clearance gauge. Show recessed sockets on the same datum.
  const nose=parts.find(m=>m.name==='PackLeads/XF_pilot_1');
  nose.material=nose.material.clone();nose.material.visible=false;
  parts.find(m=>m.name==='PackLeads/XF_collar_1').add(details());
  const pair=leads.filter(([,w])=>w.group==='BAT');
  let data,open=false,profile,index=0,animation,playing,start,motion,at=0,direction=0,prev,shot,loading;
  const readouts={};
  function camera(key){
    const [target,width,eye]=shots[key];
    shot=key;
    frame(new T.Vector3(...target),width,new T.Vector3(...eye));
    for(const b of $('Tools').querySelectorAll('button'))b.setAttribute('aria-pressed',String(b.value===key));
  }
  function isolate(only){
    for(const m of viewItems)m.visible=(m.name!=='PackLeads/XF_pilot_1')&&
      (!only||/^(Bay\/Y22_|PackLeads\/(XF_|W00[12]))/.test(m.name));
    for(const [m] of pair)m.visible=!only;
  }
  function render(t,follow=false){
    at=T.MathUtils.clamp(t,0,motion.total);
    const {stage,title,shot:next}=motion.pose(at,direction<0);
    $('Slide').value=1000*at/motion.total;
    $('Step').value=stage;
    $('Stamp').textContent=at.toFixed(1)+' / '+motion.total.toFixed(1)+' s';
    $('Task').textContent=(at===motion.total?'Secured · XT30 connected. ':at===0?'Pack clear · XT30 isolated. ':title+'. ')+
      'Support the raised chassis and loose parts. Keep MAIN off.';
    $('Slide').setAttribute('aria-valuetext',title);
    if(follow&&next!==shot)camera(next);
    renderer.shadowMap.needsUpdate=true;draw();
  }
  function stop(){
    direction=0;
    for(const [i,s] of motion.steps.entries())$('Step').options[i].text=(i+1)+' · '+s.fit;
    $('Install').textContent='Install';$('Remove').textContent='Remove';
  }
  function run(dir){
    if(dir===direction){stop();return}
    stop();isolate(false);
    if(dir>0&&at>=motion.total)at=0;
    if(dir<0&&at<=0)at=motion.total;
    prev=performance.now();direction=dir;
    for(const [i,s] of motion.steps.entries())
      $('Step').options[i].text=(dir>0?i+1:motion.steps.length-i)+' · '+(dir>0?s.fit:s.label);
    $(dir>0?'Install':'Remove').textContent='Pause';
    render(at,$('Follow').checked);schedule();
  }
  async function setup([json,job,buf]){
    await verifyBinary(buf,job.digest,'Battery motion');
    data=json;
    motion=batteryMotion(parts,pair,job,new Float32Array(buf));
    let passed=0;
    for(const [i,s] of motion.steps.entries()){
      const o=new Option((i+1)+' · '+s.fit,i);
      o.dataset.time=passed+s.seconds*.5;
      $('Step').add(o);passed+=s.seconds;
    }
    $('Step').onchange=()=>{stop();isolate(false);render(+$('Step').selectedOptions[0].dataset.time,true)};
    $('Slide').oninput=()=>{stop();isolate(false);render(+$('Slide').value*motion.total/1000)};
    $('Install').onclick=()=>run(1);$('Remove').onclick=()=>run(-1);
    $('Home').onclick=()=>{stop();isolate(false);camera('bay');render(motion.total)};
    orbit.addEventListener('start',()=>{if(open&&direction)$('Follow').checked=false});
    for(const b of $('Tools').querySelectorAll('button'))b.onclick=()=>{
      stop();isolate(b.value==='pack');camera(b.value);
      if(b.value==='pack'||b.value==='bay')render(motion.total);
      else render(at);
    };
    for(const [key,p] of Object.entries(data.scenarios))$('Mode').add(new Option(p.name,key));
    for(const k of ['Terminal','Monitor bus','Average','Peak','Energy','Run estimate']){
      const row=document.createElement('div'),val=document.createElement('b');
      readouts[k]=val;row.append(k,val);$('Readings').append(row);
    }
    $('Fit').textContent=data.packaging.extent.join(' × ')+' mm max. Sealed assembly. Confirm corner lead exit, body size and padding on receipt.';
    $('Margin').textContent='Peak design case · '+data.screen.design_max_A.toFixed(2)+' A of 10 A. Controller trip at 4.5 A.';
    $('Mode').onchange=()=>select($('Mode').value);
    $('Sweep').oninput=sag;sag();
    $('Play').onclick=()=>play(!playing);
    $('Seek').oninput=()=>seek(+$('Seek').value);
    $('Peak').onclick=()=>seek(profile.stats.peak_tick);
    $('Trace').onclick=e=>seek(Math.round(T.MathUtils.clamp((e.offsetX-38)/($('Trace').clientWidth-47),0,1)*(profile.values.length-1)));
    new ResizeObserver(()=>{if(open&&profile)graph($('Trace'),profile,index)}).observe($('Trace'));
  }
  function sag(){
    const mv=+$('Sweep').value;
    $('Ocv').textContent=(mv/1000).toFixed(3)+' V';
    $('Cases').replaceChildren(...data.sag.filter(r=>Math.round(r.ocv_V*1000)===mv).map(r=>{
      const row=document.createElement('div'),b=document.createElement('b');
      b.className=r.trip==='armed'?'ok':'stop';
      b.textContent=({armed:'Pass',supply:'Low V',overcurrent:'High A'})[r.trip];
      row.append(r.pack_mOhm+' mΩ   '+r.bus_V.toFixed(2)+' V   '+r.pack_A.toFixed(3)+' A',b);return row;
    }));
  }
  function sample(at){
    index=at;
    const [phase,W,I,V,bus]=profile.values[index];
    const fmt=v=>v.toFixed(2);
    $('Watts').textContent=fmt(W)+' W';
    $('Phase').textContent=profile.phases[phase];
    $('Time').textContent=fmt((at+1)*data.dt)+' / '+fmt(profile.stats.seconds)+' s';
    $('Seek').value=at;
    readouts.Terminal.textContent=fmt(V)+' V  ·  '+I.toFixed(3)+' A';
    readouts['Monitor bus'].textContent=fmt(bus)+' V';
    graph($('Trace'),profile,at);
  }
  function select(key){
    profile=data.scenarios[key];$('Mode').value=key;
    const {stats:s,endurance:e}=profile,show=v=>v.toFixed(2)+' W';
    readouts.Average.textContent=show(s.avg_W);
    readouts.Peak.textContent=show(s.peak_W);
    readouts.Energy.textContent=(s.Wh*1000).toFixed(2)+' mWh';
    readouts['Run estimate'].textContent=e?'≈ '+e.hours.toFixed(1)+' h':'Pulse only';
    $('Note').textContent=profile.note+(e?' Runtime assumes a full pack and repeated use to the modeled cutoff.':' No continuous rating.');
    $('Seek').max=profile.values.length-1;
    sample(0);play(false);
  }
  function play(on){
    playing=on;$('Play').textContent=playing?'Pause':'Play';
    start=performance.now()-index*data.dt*1000*(profile.endurance?1:12);
    schedule();
  }
  function seek(i){play(false);sample(i)}
  function schedule(){
    cancelAnimationFrame(animation);
    if(open&&(playing||direction))animation=requestAnimationFrame(tick);
  }
  function tick(now){
    if(!open)return;
    if(playing){
      const rate=profile.endurance?1:12;
      const i=Math.floor(Math.max(0,now-start)/(1000*data.dt*rate))%profile.values.length;
      if(i!==index)sample(i);
    }
    if(direction){
      render(at+direction*Math.max(0,now-prev)/1000,$('Follow').checked);
      prev=now;
      if(at===0||at===motion.total)stop();
    }
    schedule();
  }
  function close(){
    if(!open)return;
    open=false;if(motion)stop();cancelAnimationFrame(animation);
    motion?.pose(motion.total);
    $('Panel').hidden=$('Overlay').hidden=true;
  }
  return {close,async open(){
    open=true;
    $('Panel').hidden=$('Overlay').hidden=false;
    try{
      await (loading??=Promise.all([read('battery.json'),read('battery-service.json'),read('compact/service.bin','arrayBuffer')]).then(setup));
      if(!open)return;
      select($('Mode').value||'course');$('Home').click();
    }catch(err){
      $('Note').textContent='Battery preview unavailable. '+err.message;
      console.error(err);
    }
  }};
}
