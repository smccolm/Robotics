// Rows come from the compiled host firmware, one comparison per injected fault.
const $=id=>document.getElementById('bb'+id);
const ax=id=>document.getElementById('ax'+id);
const ms=x=>(x/1000).toFixed(3)+' ms';
const notes={
  expiry:'The movement command is nearly due. The task, timer service and PWM counter stop together. Orange marks the original deadline.',
  halt_all:'The task, timer service and PWM counter stop together. The separate slow clock can still request reset.',
  brake:'The motor brake was active and servo signals were already inhibited. The marker shows when motor permission ends.',
  serviced:'The PWM counter is frozen. Timer service can still switch both pins to their static latches.',
  no_rc:'All three functions stop and the slow clock also stops. Both requests stay active. A separate energy disconnect is necessary.',
  only_rc:'The RTC oscillator stops with software service. MCPWM keeps running and the original pulse expires.',
  frozen_time:'The interrupt continues with a frozen system timestamp. It cannot keep renewing the slow watchdog.',
  pads:'Reset occurs but both pins are forced active. A reset request cannot correct an electrical short.',
  stuck_cut:'A bridge fault selects unsafe latches in this test. The revised controller leaves the reset deadline armed when safe pin levels cannot be confirmed.',
  stop:'The controller receives a valid STOP and selects its inactive latches. No watchdog reset is necessary.'
};
function data(text){
  const [head,...rows]=text.trim().split(/\r?\n/);
  const cols=head.split(',');
  const map=new Map();
  for(const line of rows){
    const fields=line.split(',');
    const row=Object.fromEntries(cols.map((n,i)=>[n,i?Number(fields[i]):fields[i]]));
    if(!row.ready||row.lag_us)continue;
    map.set([row.case,row.rc_hz,row.phase_us,row.pad_delay_us].join('/'),row);
  }
  return map;
}
export function clockView(read,refresh,volts){
  let tables,loading,rows;
  const choice=$('Case'),phase=$('Phase'),rate=$('Rate'),delay=$('Delay');
  for(const input of [choice,rate,delay])input.onchange=()=>refresh(true);
  phase.oninput=()=>refresh(false);
  $('Volts').onclick=()=>volts(choice.value==='pads'?'held':'release');
  function update(reset){
    const k=choice.value;
    const fixed=!['expiry','brake','halt_all'].includes(k);
    $('Variables').hidden=fixed;
    const key=[k,fixed?136000:rate.value,phase.value,fixed?40:delay.value].join('/');
    rows=tables.map(m=>m.get(key));
    const limit=rows[0].budget_us;
    const span=Math.ceil(Math.max(limit*1.18,...rows.map(r=>r.release_us*1.12))/1000)*1000;
    ax('Time').max=span;
    if(reset)ax('Time').value=limit;
    ax('Heading').textContent='SLOW CLOCK';
    ax('Span').textContent=ms(limit)+' limit';
    ax('Plot').setAttribute('aria-label','Comparison of reset and pad release in two RTC watchdog configurations');
    ax('Note').textContent=notes[k];
    $('Offset').textContent=phase.value+' µs';
    document.getElementById('afHint').textContent='From end of scan   ·   Pin levels   ·   Simulation';
    for(const [j,row] of rows.entries()){
      const panel=ax(j?'After':'Before'),heading=document.createElement('b');
      const margin=limit-row.release_us;
      heading.textContent=(j?'Revised':'First trial')+' · '+(row.release_us<0?'Still enabled':ms(Math.abs(margin))+(margin>=0?' early':' late'));
      heading.style.color=row.release_us<0||margin<0?'#ffb58f':'#78ebce';
      panel.replaceChildren(heading,document.createTextNode(
        (row.reset_us<0?'No reset':'Reset '+ms(row.reset_us))+'   ·   '+(row.release_us<0?'No release':'Off '+ms(row.release_us))));
    }
    return span;
  }
  function draw(ctx,w,h,left,right,t,small){
    if(!rows)return;
    const span=+ax('Time').max,x=a=>left+(right-left)*a/span;
    const pane=(h-55)/2;
    const line=(u,v,m,n,col,th=1)=>{
      ctx.strokeStyle=col;ctx.lineWidth=th;ctx.beginPath();ctx.moveTo(u,v);ctx.lineTo(m,n);ctx.stroke();
    };
    const label=(s,u,v,c,align='left')=>{
      ctx.fillStyle=c;ctx.textAlign=align;ctx.font='600 '+(small?10:12)+'px system-ui';ctx.fillText(s,u,v);
    };
    for(const [j,r] of rows.entries()){
      const top=22+j*pane;
      const end=r.release_us,off=end<0?span:end;
      const col=j?'#76edcd':'#95c0ee';
      ctx.fillStyle=j?'#112d30':'#172c40';ctx.fillRect(0,top,w,pane-7);
      const pad= t<off?'Enabled':'Released';
      label(j?'REVISED  /  2.85 ms':'FIRST  /  3.50 ms',8,top+18,col);
      label(pad,right,top+18,'#e9f3ff','right');
      const y=n=>top+38+(pane-53)*n;
      for(const [i,name] of ['Reset','Motor EN','Servo OE'].entries()){
        const center=y(.14+i*.32),dy=Math.min(12,(pane-54)*.08);
        const up=i!==1,at=i?end:r.reset_us;
        const held=i===2&&r.case==='brake';
        const before=center+(up&&!held?dy:-dy),after=center+(up?-dy:dy);
        label(name,6,center+4,'#bedaeb');
        line(left,center+dy,right,center+dy,'#486574');
        const color=i?col:'#c49bff';
        line(left,before,at<0?right:x(at),before,color,2);
        if(at>=0){
          line(x(at),before,x(at),after,color,2);
          line(x(at),after,right,after,color,2);
        }
        ctx.fillStyle='#eef8ff';ctx.beginPath();
        ctx.arc(x(t),at<0||t<at?before:after,3,0,Math.PI*2);ctx.fill();
      }
      const limit=x(r.budget_us);
      if(off>r.budget_us){
        ctx.fillStyle='#fc704534';ctx.fillRect(limit,top+26,x(off)-limit,pane-38);
      }
      ctx.setLineDash([5,4]);line(limit,top+22,limit,top+pane-10,'#ffc376',1.5);ctx.setLineDash([]);
      line(x(t),top+22,x(t),top+pane-10,'#ffffff90');
    }
    label('LIMIT',x(rows[0].budget_us),13,'#ffc376','center');
    const count=small?4:8;
    for(let i=0;i<=count;i++){
      const tick=i*span/count;
      label((tick/1000).toFixed(2),x(tick),h-10,'#b8cfe0','center');
    }
    label('ms',8,h-10,'#b8cfe0');
    ax('Stamp').textContent=ms(t);
  }
  return {draw,update,load:async()=>{
    loading??=Promise.all(['initial','watchdog'].map(k=>read('bb-'+k+'.csv','text').then(data)));
    try{tables=await loading} catch(e){loading=null;throw e}
  }};
}
