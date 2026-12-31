const $=name=>document.getElementById('ax'+name);
const ms=t=>(t/1000).toFixed(3)+' ms';
const pins={ready:'Status',volts:'Voltage',amps:'Current',probeA:'ADC 1',probeB:'ADC 2',
  write:'PWM write',verify:'Readback',motion:'IMU'};
const notes={
  nominal:'Five sensor reads plus a servo write and readback take 522 clocks at 100 kHz. Both controllers accept the same command.',
  first:'The current read holds up arming for 26 ms. AX and AY refuse this update. Select AW to see the late enable. The arm command is neutral.',
  readback:'A 7.5 ms pause delays servo verification. The scan deadline interrupts the prior drive while the controller waits.',
  held:'The voltage read stalls for 30 ms. AX and AY also limit the unfinished scan. AW waits for the 19 ms watchdog.',
  silent:'The command is already 150 ms old. The task stalls after an update. The new hardware pulse ends just before command expiry. The software timer also runs.',
  masked:'Timer service stops before the scan. The controller detects the interruption and refuses to renew motor enable.',
  after:'The task and its interrupt stop after the last valid update. A hardware compare lowers EN and raises OE. If the peripheral clock also stops, both pins can stay active.',
  radio:'A 32 ms delay occurs in packet reception before the sensor scan. Compare the hardware pulse to the 19 ms software watchdog.',
  expired:'A 7.2 ms delay in readback straddles command expiry. Compare when the previous drive loses power.',
  brake:'The command has expired, but the task is responsive. The bridge is enabled for braking with the servo output inhibited.',
  range:'Forward motion is requested without a valid echo. Both builds command a brake and inhibit servo output.',
  bank:'A changed byte in the servo readback invalidates the bank. Both builds require inhibited setup again.',
  post:'The IMU stalls for 30 ms after the motor update. The pulse ends even if the processor cannot service its timer.',
  pwm:'A 7.4 ms pause separates the last two duty writes. The scan deadline helps limit exposure. The writes are still sequential.',
  stop:'STOP arrives after a 12 ms receive delay. Both controllers accept it even when ordinary motion packets would be refused.'
};
function bus(r){
  const segments=[];
  let start;
  for(const [t,k] of r.events){
    if(pins[k])start=[t,k];
    else if(k==='idle'&&start){segments.push([...start,t]);start=null}
  }
  return segments;
}
function level(r,k,t){
  let state;
  for(const [at,id,x] of r.events)if(id===k&&at<=t)state=x;
  return state;
}
function reading(r,t){
  if(t>r.end_us)return 'Trace ended';
  const job=bus(r).find(([s,,e])=>s<=t&&t<e);
  return (job?pins[job[1]]:'Idle')+'  ·  EN '+level(r,'EN',t)+'  ·  OE '+level(r,'OE',t);
}
function summary(r){
  if(r.first_off_us>=0 && !r.enabled)return 'Cut at '+ms(r.first_off_us);
  if(!r.enabled)return 'Stayed off';
  if(r.brake)return 'Brake at '+ms(r.last_on_us);
  if(r.path==='silence')return 'Still enabled at '+ms(r.end_us);
  return (r.path==='arm'?'Enabled at ':'Renewed at ')+ms(r.last_on_us);
}

import {clockView} from '/rtc.js';
const resetNotes={
  release:'S3 pad drivers release at zero. The deck resistors pull EN down and OE up. Time here starts after the modeled reset delay.',
  load:'The reset test with four times the assumed external capacitance. Both local motor receivers must reach the low threshold.',
  weak:'Opposing 30 kΩ pulls challenge the deck biases at four times external capacitance. These pulls are assumed.',
  oehighz:'GPIO8 stays driven high. Releasing GPIO47 alone cannot force either motor bridge into sleep.',
  enhighz:'GPIO47 stays low. The shared SLEEP line can inhibit both motor and servo paths after GPIO8 releases.',
  held:'Both pads remain driven despite the reset. The logic circuit cannot isolate power in this case.',
  offset:'The local motor references are 450 mV below Z02. Both sleep inputs remain outside the guaranteed low range.',
  broken:'The PWM_OE wire opens. The local AA01 pull-up charges the receiver input.'
};
const gateNotes={
  normal:'A falling enable request and rising inhibit request pass through Z02. Measurements are relative to the start of the simulated pin transition.',
  heavy:'Four times the assumed wiring and load capacitance slows both edges. The NAND output model has fixed resistance and no internal delay.',
  oeheld:'The servo request stays low. The last NAND still inhibits AA01 when the shared SLEEP line falls.',
  enheld:'The enable pin is stuck high. The servo input crosses its threshold, but neither driver enters sleep.',
  both:'Both pins remain at their drive levels. This is also the negative control with the CPU, interrupt service and peripheral clock all stopped.',
  open:'When the AA01 link opens, its local 10 kΩ pull-up must charge the input. The simulated inhibit arrives over a microsecond later.',
  shift:'Both driver grounds are 450 mV below Z02. The local voltage remains above the 0.500 V limit. Low is no longer assured.'
};
const crossing=n=>n==null?'Limit missed':n.toFixed(1)+' ns';
function receiverPlot(ctx,r,w,h,left,right,index,small){
  const x=i=>left+(right-left)*i/(r.ns.length-1), yStep=(h-42)/2;
  const color=['#87b9ec','#e9b968','#77e4c4','#be9bff','#f3c06f'];
  const text=(s,u,v,c='#aec4d7',a='left',b=false)=>{
    ctx.fillStyle=c;ctx.textAlign=a;ctx.font=(b?'600 ':'')+(small?11:12)+'px system-ui';
    ctx.fillText(s,u,v);
  };
  const line=(x1,y1,x2,y2,c)=>{
    ctx.beginPath();ctx.moveTo(x1,y1);ctx.lineTo(x2,y2);ctx.strokeStyle=c;ctx.stroke();
  };
  const sample=r.volts[index];
  for(const j of [0,1]){
    const top=8+j*yStep, bot=top+yStep-14, y=v=>bot-4-(bot-top-38)*v/4.7;
    ctx.fillStyle=j?'#12282f':'#182839';ctx.fillRect(0,top,w,bot-top);
    ctx.lineWidth=1;
    text(j?'AT RECEIVERS':'AT Z02',7,top+16,'#d4e2f2','left',true);
    let keyX=right;
    for(const id of (j?[4,3,2]:[1,0])){
      const value=['EN','OE','L','R','OE'][id]+' '+sample[id].toFixed(3)+' V';
      text(value,keyX,top+16,color[id],'right',true);keyX-=ctx.measureText(value).width+12;
    }
    for(const tick of [0,1,2,3,4]){
      line(left,y(tick),right,y(tick),'#7794aa33');text(tick+' V',left-9,y(tick)+4,'#aec4d7','right');
    }
    if(j)for(const lim of [.5,2.74]){
      ctx.setLineDash([5,4]);line(left,y(lim),right,y(lim),'#ffc377');ctx.setLineDash([]);
      text(lim+' V',right-2,y(lim)-4,'#ffbf72','right');
    }
    const n=small?4:8;
    const zero=x(r.ns.indexOf(0));
    ctx.setLineDash([3,4]);line(zero,top+25,zero,bot,'#f0f6ff99');ctx.setLineDash([]);
    for(let step=0;step<=n;step++){
      const i=Math.round((r.ns.length-1)*step/n);
      line(x(i),top+25,x(i),bot,'#718a9e36');
      if(j)text(String(r.ns[i]),x(i),bot+18,'#b6cada','center');
    }
    for(const id of (j?[2,3,4]:[0,1])){
      ctx.lineWidth=id===2?4:1.8;ctx.strokeStyle=color[id];
      ctx.setLineDash(id===3?[5,5]:[]);ctx.beginPath();
      r.volts.forEach((v,i)=>ctx.lineTo(x(i),y(v[id])));
      ctx.stroke();ctx.setLineDash([]);
    }
    ctx.lineWidth=1;line(x(index),top+25,x(index),bot,'#e0f4ffcc');
    for(const id of (j?[2,3,4]:[0,1])){
      ctx.beginPath();ctx.arc(x(index),y(sample[id]),3,0,2*Math.PI);ctx.fillStyle=color[id];ctx.fill();
    }
  }
  text('ns',7,h-29);
  $('Stamp').textContent=r.ns[index]+' ns';
  for(const [target,heading,msg,fail] of [
    ['Before','Motor sleep',r.sleep_ns==null?'Limit missed · '+Math.max(...r.final.slice(2,4)).toFixed(4)+' V at end':crossing(r.sleep_ns)+' · Both at or below 0.500 V',r.sleep_ns==null],
    ['After','Servo inhibit',r.oe_ns==null?'Limit missed · '+r.final[4].toFixed(4)+' V at end':crossing(r.oe_ns)+' · AA01 at or above 2.740 V',r.oe_ns==null]]){
      const b=document.createElement('b');b.textContent=heading;
      if(fail)b.style.color='#ffae8b';
      $(target).replaceChildren(b,document.createTextNode(msg));
  }
}

export function timingView(read){
  const plot=$('Plot'),time=$('Time'),phase=$('Phase'),choice=$('Case');
  let files, loading, pair, limit, span, left, right, gates, analog=false;
  const variant=$('Variant'), gate=$('Gate');
  let clock=false,loadedClock=false;
  const bb=clockView(read,reset=>update(reset),key=>{
    clock=false;analog=true;gate.value='reset_'+key;update(true);
  });
  function redraw(){
    const w=plot.clientWidth,h=plot.clientHeight;
    if(!w||!h||(!pair&&!clock&&!analog)||$('Chart').hidden)return;
    const t=Number(time.value),ctx=plot.getContext('2d'),d=devicePixelRatio;
    plot.width=Math.round(w*d);plot.height=Math.round(h*d);ctx.scale(d,d);
    const small=w<550;
    left=small?62:92;right=w-(small?13:24);
    if(clock)return bb.draw(ctx,w,h,left,right,t,small);
    if(analog)return receiverPlot(ctx,gates[gate.value],w,h,left,right,t,small);
    const X=us=>left+(right-left)*us/span;
    const pane=(h-46)/2;
    const label=(s,x,y,color='#aac1d3',bold=false,align='left')=>{
      ctx.font=(bold?'600 ':'')+(small?11:12)+'px system-ui';
      ctx.fillStyle=color;ctx.textAlign=align;ctx.fillText(s,x,y);
    };
    function stroke(a,y,b,v,color,width=1){
      ctx.beginPath();ctx.lineWidth=width;ctx.strokeStyle=color;
      ctx.moveTo(a,y);ctx.lineTo(b,v);ctx.stroke();
    }
    for(const [i,r] of pair.entries()){
      const top=20+i*pane,c=i?'#76eccd':'#b4c7e8';
      const row=(pane-30)/3;
      const y=idx=>top+22+row*(idx+.5);
      ctx.fillStyle=i?'#12282f':'#182839';
      ctx.fillRect(0,top,w,pane-6);
      label(i?'AY · HARDWARE':+variant.value?'AX · SOFTWARE':'AW · ORIGINAL',7,top+16,c,true);
      label(summary(r),right,top+16,c,true,'right');
      const end=X(r.end_us);
      if(r.end_us<span){
        ctx.fillStyle='#0b152183';ctx.fillRect(end,top+21,right-end,pane-29);
      }
      const hold=r.events.find(e=>e[1]==='hold');
      if(hold){
        ctx.fillStyle='#f0b46714';
        ctx.fillRect(X(hold[0]),top+21,X(hold[0]+hold[2])-X(hold[0]),pane-30);
      }
      label('I²C',7,y(0)+4);
      for(const [s,k,e] of bus(r)){
        const dx=X(e)-X(s);
        ctx.fillStyle=k==='verify'?'#dcac76':k==='write'?'#7bafdf':'#507990';
        ctx.fillRect(X(s),y(0)-10,Math.max(1,dx-1),20);
        if(dx>72)label(pins[k],(X(s)+X(e))/2,y(0)+4,['verify','write'].includes(k)?'#122032':'#eef9ff',true,'center');
      }
      for(const [j,k] of ['EN','OE'].entries()){
        const mid=y(j+1),swing=Math.min(12,row*.23),Y=v=>mid+(v?-swing:swing);
        label(j?'Servo OE':'Motor EN',7,mid+4);
        stroke(left,Y(0),end,Y(0),'#43606e');
        let last=0,v=level(r,k,0);
        for(const [at,s,u] of r.events){
          if(k!==s||!at)continue;
          stroke(X(last),Y(v),X(at),Y(v),c,2);
          stroke(X(at),Y(v),X(at),Y(u),c,2);
          last=at;v=u;
        }
        stroke(X(last),Y(v),end,Y(v),c,2);
        ctx.fillStyle=c;ctx.beginPath();ctx.arc(end,Y(v),3,0,2*Math.PI);ctx.fill();
        if(t<=r.end_us){
          ctx.beginPath();ctx.arc(X(t),Y(level(r,k,t)),4,0,2*Math.PI);
          ctx.fillStyle='#ffffff';ctx.fill();
        }
      }
    }
    const step=span/(small?4:8);
    for(let u=0;u<=span;u+=step){
      stroke(X(u),20,X(u),h-29,'#a1c0db27');
      label((u/1000).toFixed(2).replace(/\.?0+$/,'')||'0',X(u),h-7,'#b6cada',false,'center');
    }
    label('ms',7,h-7);
    ctx.setLineDash([5,4]);
    for(const top of [20,20+pane])stroke(X(limit),top+21,X(limit),top+pane-6,'#ffbc61',1.5);
    ctx.setLineDash([]);
    const edge=X(limit)>right-86;
    label(ms(limit),X(limit)+(edge?-4:4),13,'#ffbf6e',true,edge?'right':'left');
    for(const top of [20,20+pane])stroke(X(t),top+21,X(t),top+pane-6,'#e9f6ff8a');
    $('Stamp').textContent=ms(t);
    for(const [i,id] of ['Before','After'].entries()){
      const b=document.createElement('b');
      b.textContent=(i?'Revised':'Earlier')+'   ·   '+summary(pair[i]);
      $(id).replaceChildren(b,document.createTextNode(reading(pair[i],t)));
    }
  }
  function update(reset=false){
    if(!files)return;
    const k=choice.value;
    $('Firmware').hidden=analog||clock;gate.hidden=!analog;
    document.getElementById('bbChoices').hidden=!clock;
    $('Clock').setAttribute('aria-pressed',String(clock));
    const resetCase=analog&&gate.value.startsWith('reset_');
    $('Study').href=clock||resetCase?'/Reset.md':'/Pulse.md';
    $('Digital').setAttribute('aria-pressed',String(!analog&&!clock));
    $('Analog').setAttribute('aria-pressed',String(analog));
    $('Data').href=clock?'/bb-watchdog.csv':resetCase?'/bb-receivers.csv':analog?'/ay-gate.csv':'/ay-pulse.csv';
    if(clock){
      if(!loadedClock)return;
      span=bb.update(reset);redraw();return;
    }
    $('Heading').textContent=analog?'RECEIVER VOLTAGE':'OUTPUT TIMING';
    $('Plot').setAttribute('aria-label',analog?'Controller and local receiver voltage versus nanoseconds':'Motor enable, servo inhibit and I²C traffic versus milliseconds');
    document.getElementById('afHint').textContent=analog?
      'L / R · Driver sleep     OE · AA01 inhibit     Simulation':
      'EN high enables motors   ·   OE high inhibits servos   ·   Simulation';
    if(analog){
      span=gates[gate.value].ns.length-1;time.max=span;
      if(reset)time.value=Math.round(span*.26);
      $('Span').textContent='Z02 → drivers & AA01';
      $('Note').textContent=resetCase?resetNotes[gate.value.slice(6)]:gateNotes[gate.value];
      redraw();return;
    }
    pair=[files[+variant.value],files[2]].map(f=>f.examples[k][+phase.value]);
    const r=pair[1],command=['silent','masked','after','expired'].includes(k);
    limit=command?r.remaining_us:files[1].interval_us;
    span=Math.max(12000,4000*Math.ceil(Math.max(...pair.map(p=>p.end_us))/4000));
    time.max=Math.max(...pair.map(p=>p.end_us));
    if(reset)time.value=Math.min(+time.max,Math.round(limit+2000));
    $('Offset').textContent=r.phase_us+' µs';
    $('Span').textContent=command?'Command expiry':'Scan limit';
    $('Note').textContent=notes[k];
    redraw();
  }
  function scrub(e){
    if(!pair&&!clock&&!analog)return;
    const x=e.clientX-plot.getBoundingClientRect().left;
    time.value=Math.round((x-left)*span/(right-left));redraw();
  }
  plot.onpointerdown=e=>{plot.setPointerCapture(e.pointerId);scrub(e)};
  plot.onpointermove=e=>{if(plot.hasPointerCapture(e.pointerId))scrub(e)};
  $('Digital').onclick=()=>{analog=clock=false;update(true)};
  $('Analog').onclick=()=>{clock=false;analog=true;update(true)};
  async function showClock(){
    clock=true;analog=false;
    if(!loadedClock){
      try{await bb.load();loadedClock=true}
      catch{$('Note').textContent='Clock trials unavailable. Choose Clock loss to retry.';return}
    }
    update(true);
  }
  $('Clock').onclick=showClock;
  variant.onchange=gate.onchange=choice.onchange=()=>update(true);
  phase.oninput=()=>update();
  time.oninput=redraw;
  new ResizeObserver(redraw).observe(plot);
  return async (visible,openClock=false)=>{
    $('Chart').hidden=$('Panel').hidden=!visible;
    if(!visible)return;
    if(!files){
      try{
        loading??=Promise.all([...['previous','software','compact'].map(k=>read('ax-'+k+'.json')),read('ay-scope.json'),read('bb-scope.json')]);
        const loaded=await loading;files=loaded.slice(0,3);gates=loaded[3];
        for(const [k,r] of Object.entries(loaded[4]))gates['reset_'+k]={...r,label:'Reset · '+r.label};
        gate.replaceChildren(...Object.entries(gates).map(([k,q])=>new Option(q.label,k)));
        choice.replaceChildren(...Object.entries(files[1].titles).map(([k,v])=>new Option(v,k)));
        choice.value='after';
        update(true);
      }catch{
        loading=null;$('Note').textContent='Timing traces unavailable. Reopen Timing to retry.';
      }
    }else update();
    if(openClock)await showClock();
  };
}
