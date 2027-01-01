import * as T from 'three';
import {verifyBinary} from '/installed.js';
import {pitch,engagement} from '/wheel_sequence.js';
import {rotateScrew,stroke} from '/battery.js';
import {flexible} from '/flex4195.js';

const $=id=>document.getElementById(id);
const names=['built','cooler','power','drivers','feedback','plugs','entry','imu','mount'];
const zero=[0,0,0];
const ease=x=>x*x*(3-2*x);

export async function installation(parts,leads,viewer){
  const {read,chassis,frame,draw}=viewer;
  const [bay,plan,binary,gravity]=await Promise.all([read('battery-service.json'),read('service.json'),read('compact/service.bin','arrayBuffer'),read('gravity.json')]);
  await verifyBinary(binary,plan.digest,'Service motion');
  if(bay.digest!==plan.digest)throw Error('Stale battery assembly');
  const table=new Float32Array(binary),{report,steps}=plan;
  const {hardware,movingJackets}=report.wheelBounds;
  const minGap=g=>(Math.floor(Math.min(...Object.values(g))*100)/100).toFixed(2);
  $('qWheelGap').textContent='Wheel clearance through service · probe connectors ≥ '+
    minGap(hardware)+' mm · probe wires ≥ '+minGap(movingJackets)+' mm';
  const slider=$('qStep'),chapter=$('qChapter'),issues=$('qIssues'),panel=$('qService');
  const owner=new Map(),objects=new Map(),clips=new Map();
  for(const [key,members] of Object.entries(plan.groups))for(const n of members)owner.set(n,key);
  for(const m of parts){
    if(!owner.has(m.name))throw Error('Unassigned assembly part '+m.name);
    objects.set(m.name,m);
  }
  for(const [m,w] of leads){
    clips.set(w.name,{mesh:m,anchors:plan.anchors[w.name],wire:w});
    objects.set(w.name,m);
  }
  if(clips.size!==report.segments)throw Error('Service harness mismatch');
  // Random access. Cache completed stages once, so dragging backward never
  // accumulates transforms or leaves a moving part behind.
  const poses=[{offsets:{},curves:{}}];
  for(const step of steps){
    const prev=poses.at(-1),offsets={...prev.offsets},curves={...prev.curves};
    for(const [k,d] of Object.entries(step.move))
      offsets[k]=d.map((v,i)=>v+(prev.offsets[k]||zero)[i]);
    for(const [name,track] of Object.entries(step.curves))curves[name]=track.at(-1)[1];
    poses.push({offsets,curves});
  }
  let id='',raf=0,dir=0,active=-1,range=[],base=[],progress=0;
  const bench=gravityBench(viewer,parts,gravity,()=>jump(0));
  function pause(){
    cancelAnimationFrame(raf);raf=0;dir=0;
    $('qPlay').textContent='Assemble';$('qReverse').textContent='Separate';
  }
  function stop(){
    pause();bench.exit(false);
    for(const [m,p,,q] of base){m.position.copy(p);if(q)m.quaternion.copy(q)}
    for(const c of clips.values())if(c.home){
      c.mesh.geometry=c.home;c.mesh.position.set(0,0,0);c.home=null;
    }
    base=[];active=-1;
  }
  function open(view){
    id=view;panel.hidden=!names.includes(id);
    if(panel.hidden)return;
    base=parts.map(m=>[m,m.position.clone(),owner.get(m.name),
      m.name.includes('/Wheel_screw_')||bay.fasteners[owner.get(m.name)]?m.quaternion.clone():null]);
    for(const c of clips.values())c.home=c.mesh.geometry;
    const shown=new Set(base.filter(([m])=>m.visible).map(x=>x[2]));
    range=steps.map((s,i)=>i).filter(i=>id==='built'||Object.keys(steps[i].move).some(g=>shown.has(g)));
    if(!range.length){panel.hidden=true;return}
    chapter.replaceChildren(new Option('Installed · 4195','-1'));
    range.forEach((k,i)=>chapter.add(new Option((i+1)+' · '+steps[k].label,i)));
    $('qWheelGap').hidden=$('qGravity').hidden=$('qChecks').hidden=id!=='built';
    pose(0);
  }
  const extent=()=>ease(Math.min(1,progress/11))*.6+ease(T.MathUtils.clamp((progress-55)/13,0,1))*.4;
  function pose(u){
    if(bench.on)bench.exit(true);
    progress=u;
    slider.value=(1-u/range.length)*1000;
    const i=Math.min(range.length-1,Math.floor(u)),k=range[i];
    const fastener=bay.fasteners[Object.keys(steps[k].move)[0]],travel=-Object.values(steps[k].move)[0][2];
    const t=fastener&&travel?stroke(u-i,travel,bay.engagement)/travel:ease(u-i);
    const {offsets,curves}=poses[k],step=steps[k];
    const current={...offsets};
    for(const [key,d] of Object.entries(step.move))
      current[key]=d.map((v,j)=>v*t+(offsets[key]||zero)[j]);
    for(const [m,p,key,q] of base){
      const d=current[key]||zero;
      m.position.set(p.x+d[0],p.y+d[1],p.z+d[2]);
      if(q){
        m.quaternion.copy(q);
        if(bay.fasteners[key])rotateScrew(m,bay.fasteners[key],d[2],bay.pitch,bay.engagement);
        else m.rotateZ(Math.min(engagement,Math.abs(d[1]))*2*Math.PI/pitch);
      }
    }
    for(const [name,c] of clips){
      const mesh=c.mesh;
      mesh.position.fromArray(current[c.anchors[0]]||zero);
      const track=step.curves[name];
      if((!track&&curves[name]===undefined)||u===0){
        mesh.geometry=c.home;
        continue;
      }
      let a=curves[name],b=a,f=0;
      if(track){
        let j=1;
        while(j<track.length-1&&track[j][0]<t)j++;
        const [x,start]=track[j-1],[y,end]=track[j];
        a=start;b=end;f=(t-x)/(y-x);
      }
      c.flex??=flexible(c.wire);
      mesh.geometry=c.flex.update(table,a,b,f);
    }
    active=u===0?-1:i;
    chapter.value=String(active);
    $('qPercent').textContent=(100-100*u/range.length).toFixed(1)+'%';
    $('qStage').textContent=active===-1?'Installed · 4195':
      u===range.length?'Separated · supported parts':k<bay.steps.length?(dir<0?bay.steps[k].fit:bay.steps[k].label):(dir<0?'Fit · ':dir>0?'Release · ':'')+step.label;
    slider.setAttribute('aria-valuetext',$('qStage').textContent);
    $('qBefore').disabled=u===range.length;
    $('qAfter').disabled=!u;
    if(id==='built')review(active===-1?0:k+1);
    draw(extent());
  }
  function play(direction){
    if(dir===direction){pause();return}
    pause();dir=direction;
    if(dir>0&&progress>=range.length)pose(0);
    if(dir<0&&progress<=0)pose(range.length);
    $(dir<0?'qPlay':'qReverse').textContent='Pause';
    let last=performance.now();
    function tick(time){
      // Cap frame advances on slow GPUs. Never skip a short insertion.
      const op=range[Math.min(range.length-1,Math.max(0,dir<0?Math.ceil(progress)-1:Math.floor(progress)))];
      const span=Math.min(125,Math.max(0,time-last))*Number($('qRate').value)/(1000*(bay.steps[op]?.seconds||1.3));
      last=time;
      pose(T.MathUtils.clamp(progress+span*dir,0,range.length));
      if(progress>0&&progress<range.length||!span)raf=requestAnimationFrame(tick);
      else pause();
    }
    raf=requestAnimationFrame(tick);
  }
  function jump(x){
    pause();pose(T.MathUtils.clamp(x,0,range.length));
  }
  slider.oninput=()=>jump((1-Number(slider.value)/1000)*range.length);
  chapter.onchange=()=>jump(+chapter.value<0?0:+chapter.value+.5);
  $('qHome').onclick=()=>jump(0);
  $('qPlay').onclick=()=>play(-1);
  $('qReverse').onclick=()=>play(1);
  $('qBefore').onclick=()=>jump(active+1.5);
  $('qAfter').onclick=()=>jump(active-.5);
  function focus(items){
    chassis.updateMatrixWorld(true);
    const box=new T.Box3();
    for(const obj of items)if(obj?.visible)box.expandByObject(obj,true);
    if(box.isEmpty())return;
    const center=box.getCenter(new T.Vector3());
    frame(center,Math.max(56,box.getSize(new T.Vector3()).length()*1.55));
  }
  $('qServiceFocus').onclick=()=>{
    if(bench.on)bench.exit(true);
    const keys=Object.keys(steps[range[Math.max(0,active)]].move);
    focus(base.filter(([,p,k])=>keys.includes(k)).map(([m])=>m));
  };
  const scope=$('qFilter');
  const inScope=([,,,a,b])=>scope.value==='all'||[a,b].some(n=>n in movingJackets||n in hardware);
  scope.onchange=()=>{const current=stage;stage=-1;review(Math.max(0,current))};
  const collision=row=>['crossing','overlap'].includes(row[6]);
  const nextFinding=$('qNextOverlap');
  let findCollision=true;
  nextFinding.onclick=()=>{
    const count=report.stages.length;
    for(let d=1;d<=count;d++){
      const i=(stage+d)%count;
      if(!report.stages[i].issues.some(k=>{
        const row=report.findings[k];
        return inScope(row)&&(findCollision?collision(row):row[6]==='tight');
      }))continue;
      jump(i?i-.5:0);
      issues.selectedIndex=0;
      $('qLocate').click();
      break;
    }
  };
  let stage=-1;
  function review(index){
    if(index===stage)return;
    stage=index;
    const r=report.stages[index];
    const counts={},order=['crossing','overlap','tight','close','interface','review'];
    const pending=r.issues.map(i=>report.findings[i]).filter(inScope).sort((a,b)=>order.indexOf(a[6])-order.indexOf(b[6]));
    for(const row of pending)counts[row[6]]=(counts[row[6]]||0)+1;
    findCollision=report.findings.some(row=>inScope(row)&&collision(row));
    nextFinding.textContent=findCollision?'Next overlap':'Next tight bend';
    nextFinding.disabled=!findCollision&&!report.findings.some(row=>inScope(row)&&row[6]==='tight');
    const prefix=index?'New or worse than seated':'Installed';
    $('qReport').textContent=prefix+' · '+r.frames+' poses · '+((counts.overlap||0)+(counts.crossing||0))+
      ' overlap flags · '+(counts.tight||0)+' tight bends. Full run '+report.frames+' poses.';
    issues.replaceChildren();
    for(const [n,row] of pending.entries()){
      const [,,type,a,b,value,status]=row;
      issues.add(new Option(status+' · '+a+(b?' / '+b:'')+(type==='solid'?'':' · '+value.toFixed(2)+' mm'),n));
    }
    issues.hidden=$('qLocate').disabled=!pending.length;
    $('qLocate').onclick=()=>{
      const [,fraction,,a,b]=pending[+issues.value];
      // Invert smoothstep so review opens precisely at the sampled position.
      const t=.5-Math.sin(Math.asin(1-2*fraction)/3);
      jump(index?index-1+T.MathUtils.clamp(t,.00001,.99999):0);
      focus([objects.get(a),objects.get(b)]);
    };
  }
  $('qGravity').ontoggle=()=>{
    if(!$('qGravity').open)bench.exit(true);
    else if(!bench.on)bench.enter();
  };
  return {open,stop,battery:{job:bay,table},get extent(){return extent()}};
}

function gravityBench({scene,chassis,frame,draw,cam,orbit,getWidth},parts,gravity,prepare){
  const root=new T.Group(),dock=$('qDock'),which=$('qCase'),slider=$('qTime');
  let saved=null,raf=0,groups,caseData;
  scene.add(root);
  for(const key of Object.keys(gravity.tests))dock.add(new Option(key,key));
  dock.value='NT0';
  function halt(){
    cancelAnimationFrame(raf);raf=0;$('qDrop').textContent='Run gravity test';
  }
  function exit(restore){
    halt();
    if(!saved)return;
    root.clear();chassis.visible=true;
    if(restore)frame(saved.target,saved.width,saved.position,saved.zoom);
    saved=null;$('qGravity').open=false;
  }
  function enter(){
    halt();
    if(!saved){
      prepare();
      saved={target:orbit.target.clone(),width:getWidth(),position:cam.position.clone(),zoom:cam.zoom};
      chassis.updateMatrixWorld(true);
      chassis.visible=false;
    }
    root.clear();
    const key=dock.value,trial=gravity.tests[key];
    caseData=trial[which.value];
    const {x,y,side}=trial;
    groups=Array.from({length:1},()=>{
      const g=new T.Group();
      g.matrixAutoUpdate=false;root.add(g);
      return g;
    });
    for(const m of parts){
      const member=m.name.startsWith('Dock/'+key+'/');
      const selected=member&&!/\/(header|pin\d+)$/.test(m.name);
      if(!member&&m.name!=='AF01'&&!/^[FR][LR]\/(Roller|Rim|Wheel_|Face|Axle|Core|Outer|Inner|Drive|Pin|Magnet)/.test(m.name))continue;
      const clone=m.clone();
      clone.matrixAutoUpdate=false;
      clone.matrix.copy(m.matrixWorld);clone.visible=true;
      const parent=selected?groups[0]:root;
      parent.add(clone);
    }
    const free=which.value==='free',target=new T.Vector3(x,free?side*38:y,free?34:49);
    frame(target,free?140:30,target.clone().add(new T.Vector3(83,side*39,16)));
    show(0);
  }
  function show(i){
    slider.value=i;
    const {x,y,heavy}=gravity.tests[dock.value];
    for(const [j,[dx,dy,dz,w,a,b,c]] of [caseData.frames[i]].entries()){
      const g=groups[j];
      g.matrix.makeRotationFromQuaternion(new T.Quaternion(a,b,c,w));
      g.matrix.multiply(new T.Matrix4().makeTranslation(-x,-y,-49.85));
      g.matrix.premultiply(new T.Matrix4().makeTranslation(x+dx,y+dy,49.85+dz));
      g.matrixWorldNeedsUpdate=true;
    }
    const t=i/gravity.rate;
    const contacts=Object.entries(caseData.contacts).filter(([,time])=>time<=t)
      .map(([s])=>s.replace(/wheel-?1/,'wheel')).join(' · ');
    $('qResult').textContent=t.toFixed(2)+' s · peak travel '+caseData.peak.toFixed(2)+' mm. '+
      (which.value==='secured'?'2 g check '+heavy.peak.toFixed(2)+' mm. ':'')+
      'Contacts so far · '+(contacts||'none')+'. MuJoCo · simplified contact shapes.';
    draw();
  }
  function play(){
    if(raf){halt();return}
    if(!saved)enter();
    const start=performance.now(),from=slider.value>=120?0:+slider.value;
    $('qDrop').textContent='Pause';
    function loop(now){
      const i=Math.min(120,from+Math.floor((now-start)*gravity.rate/4000));
      show(i);
      if(i===120)halt();
      else raf=requestAnimationFrame(loop);
    }
    raf=requestAnimationFrame(loop);
  }
  dock.onchange=which.onchange=enter;
  $('qDrop').onclick=play;
  $('qReturn').onclick=()=>exit(true);
  slider.oninput=()=>{halt();show(+slider.value)};
  return {enter,exit,get on(){return !!saved}};
}

export async function studies(demo,read){
  const {thermal,dc}=await read('studies.json');
  const panel=$('qPlot'),canvas=panel.querySelector('canvas'),range=panel.querySelector('input');
  const at=i=>(i*demo.dt).toFixed(2)+' s';
  const charts={
    timing:['Front left · motor / hub (rev)',demo.frames.map((s,i)=>[s.motor576[0]/576,s.hub64[0]/64,
      at(i)+' · '+s.motor576[0]+' motor / '+s.hub64[0]+' hub sectors']),'compact-demo.json','Motor (576 per turn) · Hub (64 per turn)'],
    sonar:['Front echo · cm',demo.frames.map((s,i)=>[s.cm,null,at(i)+' · '+s.echo+' µs · age '+(s.age/1000).toFixed(1)+' ms']),'compact-demo.json','Front distance · zero indicates no echo'],
    heat:['Junction temperature · °C',thermal.map(s=>[+s.logic_C,+s.servo_C,'Ambient '+s.ambient+' °C · Efficiency '+s.eff+' · h '+s.h+' W/m²K · cyclic '+(+s.cyclic_ok?'pass':'fail')]),'converters.csv','Logic · Servo'],
    scope:['Lowest supply voltage · V',dc.map(s=>[+s.min_servo_V,+s.min_logic_V,s.ocv_V+' V pack · VM '+s.VM_A+' A · '+(s.failures||'pass')]),'monitor-corners.csv','Servo · Logic']
  };
  let timer,current;
  function paint(){
    if(panel.hidden)return;
    const [,rows]=charts[current],i=+range.value;
    const [a,b,label]=rows[i],colors=['#77e5d1','#ffbe68'];
    panel.querySelector('output').textContent=label+'   /   '+a.toFixed(3)+(b===null?'':' · '+b.toFixed(3));
    const w=canvas.width=canvas.clientWidth*2,h=canvas.height=canvas.clientHeight*2;
    const g=canvas.getContext('2d'),values=rows.flatMap(([a,b])=>b===null?[a]:[a,b]);
    const low=Math.min(...values),high=Math.max(...values);
    const x=i=>98+(w-115)*i/(rows.length-1),y=v=>h-29-(h-60)*(v-low)/(high-low||1);
    g.font='22px monospace';g.fillStyle='#bccee0';
    for(let j=0;j<=5;j++){
      const v=low+(high-low)*j/5;
      g.fillText(v.toFixed(2),0,y(v)+7);
      g.fillRect(98,y(v),w-115,1);
    }
    colors.forEach((c,j)=>{
      if(rows[0][j]===null)return;
      g.strokeStyle=c;g.lineWidth=j?2.5:5;g.beginPath();
      rows.forEach((s,k)=>g.lineTo(x(k),y(s[j])));
      g.stroke();
    });
    g.fillStyle='#fff';g.fillRect(x(i),15,2,h-30);
  }
  function pause(){clearInterval(timer);timer=null;$('qRun').textContent='Play'}
  range.oninput=paint;
  $('qRun').onclick=()=>{
    if(timer)return pause();
    $('qRun').textContent='Pause';
    timer=setInterval(()=>{range.value=(+range.value+1)%(+range.max+1);paint()},+range.max>500?10:100);
  };
  new ResizeObserver(paint).observe(canvas);
  return {show(id){
    pause();current=id;
    panel.hidden=$('qStudy').hidden=!charts[id];
    if(panel.hidden)return false;
    const [title,rows,file,legend]=charts[id];
    panel.querySelector('h2').textContent=title;
    $('qCsv').href='/'+file;$('qScale').textContent=legend;
    range.max=rows.length-1;range.value=0;paint();return true;
  }};
}
