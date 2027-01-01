import * as T from 'three';
const $=id=>document.getElementById(id);
const mix=(x,y,t)=>x.map((a,i)=>a+(y[i]-a)*t);
export function replayView(run,log,draw,aim){
  const {frames,dt}=log,last=frames.length-1;
  const slider=$('demoAt'),play=$('demoPlay');
  slider.max=last;
  let live=false,playing=false,frame=0,lap=1,stamp=null,animation,view='track';
  // Keep the recorded course visible across laps. Draw the last 3 s on top
  // with the same moving tail when the time cursor crosses the start line.
  const points=frames.map(({pose:[x,y]})=>new T.Vector3(x*1000,y*1000,.42));
  const path=new T.Group(),base=new T.Color(0x6d9fb0),bright=new T.Color(0x64ffda);
  const route=frames.map(({goal:[x,y]})=>new T.Vector3(x*1000,y*1000,.42));
  const course=new T.BufferGeometry().setFromPoints(route);
  path.add(new T.LineLoop(course,new T.LineBasicMaterial({color:base,toneMapped:false})));
  // A progress ring at the pivot follows measured yaw, including any overshoot.
  const first=log.pivot.start,lastTurn=log.pivot.end;
  const ring=new T.Group();
  ring.position.copy(route[first]);ring.position.z=.8;path.add(ring);
  function band(inner,outer,color){
    const mesh=new T.Mesh(new T.RingGeometry(inner,outer,360),new T.MeshBasicMaterial({color,toneMapped:false}));
    ring.add(mesh);return mesh;
  }
  band(182,184,0x58758c);
  const sweep=band(180,186,0xffbb67);
  const startYaw=frames[first].yaw;
  sweep.rotation.z=startYaw;
  const deg=180/Math.PI;
  const labels={
    Straight:['Forward','Reverse'], 'Square corner':['90° corner','90° corner'],
    Strafe:['Strafe left','Strafe right'], Spline:['Spline bend','Spline bend'],
    Exit:['Reverse','Forward'], Settle:['Brake','Lap finish']
  };
  const count=Math.min(last,Math.round(3/dt));
  // A tapered strip stays legible against the grid even on high-DPI displays.
  const normal=points.map((_,i)=>{
    const v=points[Math.min(last,i+3)].clone().sub(points[Math.max(0,i-3)]);
    return v.set(-v.y,v.x,0).normalize();
  });
  const colors=[],triangles=[];
  for(let j=0;j<count;j++){
    const c=base.clone().lerp(bright,Math.sqrt(j/(count-1)));
    colors.push(c.r,c.g,c.b,c.r,c.g,c.b);
    const k=j*2;
    if(j)triangles.push(k-2,k-1,k,k,k-1,k+1);
  }
  const trail=new T.BufferGeometry();
  const positions=new T.BufferAttribute(new Float32Array(6*count),3).setUsage(T.DynamicDrawUsage);
  trail.setAttribute('position',positions);
  trail.setAttribute('color',new T.Float32BufferAttribute(colors,3));
  trail.setIndex(triangles);
  const tail=new T.Mesh(trail,new T.MeshBasicMaterial({vertexColors:true,side:T.DoubleSide,toneMapped:false}));
  tail.frustumCulled=false;
  path.add(tail);
  path.visible=false;run.arena.add(path);
  const meters=['FL','FR','RL','RR'].map(id=>{
    const el=document.createElement('div'),bar=document.createElement('i'),value=document.createElement('b'),encoder=document.createElement('output');
    el.append(id,bar,value,encoder);$('demoWheels').append(el);return {bar,value,encoder};
  });
  const views=[...document.querySelectorAll('[data-demo]')];
  function update(){
    const i=Math.floor(frame),a=frames[i],b=frames[Math.min(last,i+1)],f=frame-i;
    const s={...a};
    for(const k of ['pose','xyh','hubs','shafts','axial_mm','rpm'])s[k]=mix(a[k],b[k],f);
    s.rollers=a.rollers.map((r,k)=>mix(r,b.rollers[k],f));
    // Normalise the interpolated rotation before using it in the rigid transform.
    const q=s.pose.slice(3),norm=Math.hypot(...q);
    s.pose.splice(3,4,...q.map(x=>x/norm));
    run.place(s,view!=='follow');
    const start=lap===1?Math.max(0,count-1-i):0;
    for(let j=start;j<count;j++){
      const k=(last+i+j-count+1)%last,p=points[k],n=normal[k];
      const r=.55+2.7*j/(count-1);
      positions.setXYZ(2*j,p.x+r*n.x,p.y+r*n.y,.65);
      positions.setXYZ(2*j+1,p.x-r*n.x,p.y-r*n.y,.65);
    }
    positions.needsUpdate=true;
    trail.setDrawRange(6*start,6*(count-1-start));
    $('demoLap').textContent='Lap '+lap;
    $('demoClock').textContent=(frame*dt).toFixed(2)+' / '+(last*dt).toFixed(2)+' s';
    const turning=i>=first&&i<lastTurn;
    const yaw=(a.yaw+f*(b.yaw-a.yaw))*deg;
    const delta=yaw-startYaw*deg;
    ring.visible=turning;
    sweep.geometry.setDrawRange(0,6*Math.max(0,Math.min(360,Math.round(delta))));
    const offsets=a.shafts.map((r,j)=>(r-a.hubs[j])*deg);
    const most=offsets.reduce((best,v,j)=>Math.abs(v)>Math.abs(offsets[best])?j:best,0);
    $('demoGearAngle').textContent=['FL','FR','RL','RR'][most]+'  '+offsets[most].toFixed(2)+'°  /  ±2.5°';
    $('demoPhase').textContent=turning?'Pivot · '+delta.toFixed(1)+'°':labels[a.phase][+(i>=lastTurn)];
    const goal=mix(a.goal,b.goal,f);
    $('demoOffset').textContent=(1000*Math.hypot(goal[0]-s.pose[0],goal[1]-s.pose[1])).toFixed(1)+' mm';
    $('demoNeedle').setAttribute('transform','rotate('+(-yaw)+')');
    $('demoYaw').textContent=yaw.toFixed(1)+'°';
    $('demoRate').textContent=(a.motion[1]*.00875).toFixed(1)+'°/s';
    $('demoRange').textContent=a.cm>0?a.cm.toFixed(1)+' cm':'No echo';
    $('demoRange').title='Echo age '+(a.age/1000).toFixed(1)+' ms';
    slider.value=Math.round(frame);
    $('afHint').textContent=(1000*a.speed).toFixed(0)+' mm/s   ·   '+a.V.toFixed(2)+' V   ·   '+a.A.toFixed(2)+' A   ·   '+a.supply.terminal_W.toFixed(2)+' W at battery';
    meters.forEach(({bar,value,encoder},j)=>{
      encoder.textContent=a.motor576[j]+' / '+a.hub64[j];
      const rpm=s.rpm[j];
      bar.style.setProperty('--size',Math.min(50,Math.abs(rpm)*.5)+'%');
      bar.classList.toggle('reverse',rpm<0);value.textContent=rpm.toFixed(1);
    });
    draw();
  }
  function camera(name){
    view=name;
    views.forEach(b=>b.setAttribute('aria-pressed',String(name===b.dataset.demo)));
    if(name==='track')aim([70,-1320,850],[-100,0,44],1430,940);
    if(name==='follow')aim([-365,-650,270],[0,0,62],478,305);
    if(name==='overhead')aim([-100,-.01,1320],[-100,0,0],1370,1290);
    update();
  }
  function tick(t){
    if(!live||!playing)return;
    if(stamp!==null){
      frame+=Math.min(120,t-stamp)*Number($('demoSpeed').value)/(dt*1000);
      if(frame>=last){
        lap+=Math.floor(frame/last);
        frame%=last;
      }
    }
    stamp=t;update();
    animation=requestAnimationFrame(tick);
  }
  function toggle(on){
    cancelAnimationFrame(animation);
    playing=on;stamp=null;
    if(playing){
      if(frame>=last){frame=0;lap++}
      animation=requestAnimationFrame(tick);
    }
    play.textContent=on?'Pause':'Play';
  }
  for(const b of views)b.onclick=()=>camera(b.dataset.demo);
  slider.oninput=()=>{frame=+slider.value;toggle(false);update()};
  play.onclick=()=>toggle(!playing);
  $('demoPivot').onclick=()=>{frame=first;toggle(true);update()};
  $('demoStart').onclick=()=>{frame=0;lap=1;toggle(true)};
  $('demoLive').onclick=()=>location.hash='live-drive';
  return {
    open(){
      run.preview(true);live=path.visible=true;
      frame=0;lap=1;camera('track');toggle(true);
    },
    close(){
      live=path.visible=false;toggle(false);run.close();
    }
  };
}
