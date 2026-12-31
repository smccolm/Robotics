const $=name=>document.getElementById('ax'+name);
const ms=t=>(t/1000).toFixed(3)+' ms';
const pins={ready:'Status',volts:'Voltage',amps:'Current',probeA:'ADC 1',probeB:'ADC 2',
  write:'PWM write',verify:'Readback',motion:'IMU'};
const notes={
  nominal:'Five sensor reads plus a servo write and readback take 522 clocks at 100 kHz. Both controllers accept the same command.',
  first:'The current read holds up arming for 26 ms. The older controller wakes the outputs late. The new one stays off. The arm command is neutral.',
  readback:'A 7.5 ms pause delays servo verification. The new scan deadline interrupts the prior drive while the controller waits.',
  held:'The voltage read stalls for 30 ms. The previous 19 ms watchdog starts at the last output update. The new check also limits this sensor scan.',
  silent:'The command is already 150 ms old. The task stalls after an update. The revised timer checks the original 160 ms command limit every millisecond.',
  masked:'Both the task and the timer stop running. Neither firmware build can revoke permission during this interval. A separate physical disconnect is essential.',
  radio:'A 32 ms delay occurs in packet reception before the sensor scan. The independent 19 ms watchdog cuts the last published output.',
  expired:'A 7.2 ms delay in readback straddles command expiry. Compare when the previous drive loses power.',
  brake:'The command has expired, but the task is responsive. The bridge is enabled for braking with the servo output inhibited.',
  range:'Forward motion is requested without a valid echo. Both builds command a brake and inhibit servo output.',
  bank:'A changed byte in the servo readback invalidates the bank. Both builds require inhibited setup again.',
  post:'The IMU stalls for 30 ms after the motor update. The existing 19 ms watchdog is still required.',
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

export function timingView(read){
  const plot=$('Plot'),time=$('Time'),phase=$('Phase'),choice=$('Case');
  let files, loading, pair, limit, span, left, right;
  function redraw(){
    const w=plot.clientWidth,h=plot.clientHeight;
    if(!w||!h||!pair||$('Chart').hidden)return;
    const t=Number(time.value),ctx=plot.getContext('2d'),d=devicePixelRatio;
    plot.width=Math.round(w*d);plot.height=Math.round(h*d);ctx.scale(d,d);
    const small=w<550;
    left=small?62:92;right=w-(small?13:24);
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
      label(i?'REVISED':'EARLIER',7,top+16,c,true);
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
    pair=files.map(f=>f.examples[k][+phase.value]);
    const r=pair[1],command=['silent','masked','expired'].includes(k);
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
    if(!pair)return;
    const x=e.clientX-plot.getBoundingClientRect().left;
    time.value=Math.round((x-left)*span/(right-left));redraw();
  }
  plot.onpointerdown=e=>{plot.setPointerCapture(e.pointerId);scrub(e)};
  plot.onpointermove=e=>{if(plot.hasPointerCapture(e.pointerId))scrub(e)};
  choice.onchange=()=>update(true);
  phase.oninput=()=>update();
  time.oninput=redraw;
  new ResizeObserver(redraw).observe(plot);
  return async visible=>{
    $('Chart').hidden=$('Panel').hidden=!visible;
    if(!visible)return;
    if(!files){
      try{
        loading??=Promise.all(['previous','compact'].map(k=>read('ax-'+k+'.json')));
        files=await loading;
        choice.replaceChildren(...Object.entries(files[1].titles).map(([k,v])=>new Option(v,k)));
        choice.value='silent';
        update(true);
      }catch{
        loading=null;$('Note').textContent='Timing traces unavailable. Reopen Timing to retry.';
      }
    }else redraw();
  };
}
