const $=id=>document.getElementById(id);

// Always return to the installed pose before handing the scene to drive,
// camera or another service chapter. Wheel motion belongs to runningGear.
export function installation(parts,leads,groups,frameCamera){
  const slider=$('qStep'),panel=$('qService');
  let moves=[],connected=[],frame,steps,span;
  function stop(){
    cancelAnimationFrame(frame);frame=0;
    $('qPlay').textContent='Assemble';
    for(const [m,base] of moves)m.position.copy(base);
    for(const m of connected)m.visible=true;
    moves=[];connected=[];
  }
  function pose(t){
    slider.value=Math.round(t*1000);
    const ease=u=>u<=0?1:u>=1?0:1-u*u*(3-2*u);
    for(const [m,base,index,x,y,z,split] of moves){
      const f=ease(steps.length*t-index);
      m.position.copy(base);
      m.position.x+=x*f+split*ease(steps.length*t-index+1);
      m.position.y+=y*f;m.position.z+=z*f;
    }
    for(const m of connected)m.visible=t>=.999;
    $('qPercent').textContent=Math.round(100*t)+'%';
    $('qStage').textContent=t>=.999?'Installed · 4195':steps[Math.floor(t*steps.length)];
    frameCamera(span*ease(t));
  }
  function open(id){
    panel.hidden=!['built','cooler','power','drivers','feedback','plugs','entry','imu','mount'].includes(id);
    if(panel.hidden)return;
    const phases=new Map();
    for(const m of parts){
      if(!m.visible)continue;
      const n=m.name;
      const move=(order,label,z,x=0,y=0,split=0)=>{
        phases.set(order,label);
        moves.push([m,m.position.clone(),order,x,y,z,split]);
      };
      const wheel=/^([FR][LR])\/(.*)$/.exec(n);
      if(n.startsWith('Dock/')){
        const tag=n.split('/')[2];
        if(tag==='seat')continue;
        phases.set(6,'Mate the released connector housings');
        const direction=tag==='-1'||tag.endsWith('.-1')||tag==='stop'?-1:1;
        const side=Math.sign(m.geometry.attributes.position.getY(0));
        move(7,'Return the latches to their edge saddles',0,0,35*side,direction*5);
      }else if(/^Decoder\/|^Axle\//.test(n))move(2,'Lower the two axle cards onto the support holes',21);
      else if(/^Pickup\/|^Hall\//.test(n))move(0,'Locate the stationary Hall pickups',0,0,n.split('/')[1][1]==='L'?9:-9);
      else if(wheel){
        const [,station,tag]=wheel;
        if(/^PH (?!header)/.test(tag))move(1,'Seat the six-way PH motor plugs',8);
        else if(!/^(TT_|Axle_(stud|shaft))/.test(tag)&&id!=='feedback')
          move(3,'Fit wheel units onto the drive studs',0,0,station[1]==='L'?38:-38);
      }else if(n==='AV_screw')move(5,'Secure the IMU with the 12 mm screw',35);
      else if(n==='AU01'||m.parent===groups.roof||/^AM_|^AK_PAN/.test(n))move(8,'Fit the cooling tray and camera bridge',74);
      else if(/^AG_|^AU0[23]|^Base\/(R2850|Monitor)|^AW[LR]_(?!back)|^AV_(?!nut|bottom)|^Thermal\/(Q02|Bead|Bond)/.test(n))
        move(4,'Seat the removable modules on the sockets',20);
      else if(/^Servo\/|^Permit\/|^ServoPlug_/.test(n))move(5,'Install the permit and servo modules',44);
    }
    const order=[...phases.keys()].sort((a,b)=>a-b);
    steps=order.map(k=>phases.get(k));
    for(const m of moves)m[2]=order.indexOf(m[2]);
    span=id==='built'?117:id==='cooler'?174:id==='plugs'?115:id==='mount'?18:70;
    connected=leads.map(([m])=>m).filter(m=>m.visible);
    if(connected.length)steps.push('Reconnect leads and verify contact order');
    pose(1);
  }
  function play(dir){
    if(frame){
      cancelAnimationFrame(frame);frame=0;$('qPlay').textContent='Assemble';return;
    }
    const now=performance.now();
    let start=slider.value/1000;
    if(dir===1&&start===1)start=0;
    if(dir===-1&&!start)start=1;
    $('qPlay').textContent='Pause';
    function tick(time){
      const t=Math.max(0,Math.min(1,start+dir*(time-now)/7200));
      pose(t);
      if(dir>0?t<1:t>0)frame=requestAnimationFrame(tick);
      else {frame=0;$('qPlay').textContent='Assemble'}
    }
    tick(now);
  }
  slider.oninput=()=>{if(frame)play(1);pose(slider.value/1000)};
  $('qHome').onclick=()=>{if(frame)play(1);pose(1)};
  $('qPlay').onclick=()=>play(1);
  $('qReverse').onclick=()=>play(-1);
  return {open,stop};
}

export async function studies(demo,read){
  const {thermal,dc}=await read('studies.json');
  const panel=$('qPlot'),canvas=panel.querySelector('canvas'),range=panel.querySelector('input');
  const at=i=>(i*demo.dt).toFixed(2)+' s';
  const charts={
    timing:['Front left · motor / hub (rev)',demo.frames.map((s,i)=>[s.motor576[0]/576,s.hub64[0]/64,
      at(i)+' · '+s.motor576[0]+' motor / '+s.hub64[0]+' hub edges']),'compact-demo.json','Motor (576 per turn) · Hub (64 per turn)'],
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
