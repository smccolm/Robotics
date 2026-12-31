// AT · Cold-start comparisons. Values are simulated, no link to hardware.
const $=id=>document.getElementById(id);
const colors=['#65e5cb','#ffb76f','#d0a4ff','#93c5fd'];
const stamp=t=>t.toFixed(Number.isInteger(t*2)?1:2)+' s';
function values(row){return [row[1],row[2],Math.max(...row.slice(4,8)),row[3]]}

export function heatView(){
  const chart=$('atChart'),panel=$('atPanel'),plot=$('atPlot'),axis=$('atTime');
  const labels=[...$('atTiles').querySelectorAll('b')];
  const controls=['atTest','atDesign','atH','atAmbient'].map($);
  let record,profile,series,all=true,records,pending,base;
  const isStop=()=>['latched','release'].includes(record.load);
  const until=()=>series.at(-1)[0];
  function setup(){
    if(!records||chart.hidden)return;
    record=records.find(r=>r.ambient===+$('atAmbient').value&&r.h===+$('atH').value&&r.load===$('atTest').value);
    profile=record.profiles.find(p=>p.design===$('atDesign').value);
    const compare=profile.design==='slow'?'bare_slow':'revised';
    base=record.profiles.find(p=>p.design===compare);
    series=profile.curve.filter(r=>all||r[0]<=60);
    axis.max=series.length-1;
    axis.value=axis.max;axis.disabled=false;
    $('atEarly').setAttribute('aria-pressed',String(!all));
    $('atAll').setAttribute('aria-pressed',String(all));
    const guard=profile.guard||record.guard;
    const cut=guard.ms/1000;
    const event=$('atEvent');
    event.querySelector('strong').textContent=isStop()?'Energy limit at '+stamp(cut)+(profile.guard||profile.design==='revised'?' · sensor at cut '+guard.measured.toFixed(1)+' °C':''):
      record.load==='idle'?'Actuators off':'Overload with protection bypassed in simulation';
    event.querySelector('span').textContent={
      latched:'3.03 A servo demand ends. Logic continues at 1.54 A.',
      release:'3.03 A servo demand ends. Logic drops to 0.944 A.',
      peak:'3.03 A servo and 1.54 A logic held to the junction limit.',
      idle:'0.944 A logic load. No servo or motor demand.'
    }[record.load];
    const warning=$('atWarning');
    warning.dataset.limit=profile.limit!==null?'hot':profile.bond!==null?'warm':'clear';
    warning.textContent=(profile.limit!==null?'125 °C reached by '+stamp(profile.limit)+'. Trace ends here.':
      'Both junctions below 125 °C for 10 min.')+(profile.bond===null?'':' A bond reaches 62 °C by '+stamp(profile.bond)+'.');
    $('atCaveat').textContent={
      fitted:'Logic heat sink with full contact. The sensor bond can exceed the restart limit even when both junctions stay below 125 °C.',
      small:'Half the deck area for heat spreading. Same package resistance and full contact.',
      lost:'No heat reaches the sink. The retaining walls still obstruct airflow. Inspect the bond before use.',
      weak:'Half the contact area, reduced airflow and twice the resistance to the top of the package.',
      slow:'Half the deck area and 24 K/W to the ground pads. Compare AT under the same conditions.',
      bare_slow:'Half the deck area and 24 K/W to the ground pads, without sink or retaining walls.'
    }[profile.design]||'Cold start. The bond is the surface under a sensor. Readings lag behind it. Check real cooling before use.';
    draw();
  }
  const layout=()=>{
    const w=plot.clientWidth,h=plot.clientHeight;
    return {w,h,left:42,right:w-18,top:23,bottom:h-32};
  };
  function draw(){
    if(chart.hidden||!series)return;
    const {w,h,left,right,top,bottom}=layout();
    if(w<110||h<85)return;
    const ratio=Math.min(2,devicePixelRatio||1);
    plot.width=Math.round(w*ratio);plot.height=Math.round(h*ratio);
    const c=plot.getContext('2d');
    c.scale(ratio,ratio);
    const x=v=>left+(right-left)*v/until();
    const y=v=>bottom-(bottom-top)*(v-15)/118;
    const sample=series[+axis.value];
    const cx=x(sample[0]);
    const match=base.curve.find(r=>r[0]===sample[0]);
    const delta=match?sample[1]-match[1]:null;
    const temp=sample.length===9&&profile.design!=='lost'?'Sink '+sample[8].toFixed(1)+' °C':'';
    const paired=['fitted','weak','lost','slow'].includes(profile.design);
    $('auDelta').textContent=[temp,paired?(match?'Logic '+(delta>0?'+':'')+delta.toFixed(1)+' °C vs bare':'Bare run ended at 125 °C'):''].filter(Boolean).join(' · ');
    $('auDelta').hidden=!$('auDelta').textContent;
    $('atStamp').textContent=stamp(sample[0]);
    values(sample).forEach((v,i)=>labels[i].textContent=v.toFixed(1)+' °C');
    function line(ax,ay,bx,by,color,dash=[]){
      c.beginPath();c.moveTo(ax,ay);c.lineTo(bx,by);
      c.lineWidth=1;c.setLineDash(dash);c.strokeStyle=color;c.stroke();
    }
    c.font='12px Consolas,monospace';
    c.textBaseline='middle';c.textAlign='right';
    for(const v of [25,45,62,85,105,125]){
      const ink=v===125?'#ff9085':v===62?'#c5acee':'#9fb3c7';
      line(left,y(v),right,y(v),[62,125].includes(v)?ink:'#334654',[62,125].includes(v)?[5,5]:[]);
      c.fillStyle=ink;c.fillText(v+'°',left-7,y(v));
    }
    c.fillStyle='#afc5d6';
    const ticks=w<490?4:6;
    for(let i=0;i<=ticks;i++){
      const t=i*until()/ticks;
      c.textAlign=i===ticks?'right':i?'center':'left';
      line(x(t),top,x(t),bottom,'#273c4b');
      c.fillText(Number(t.toFixed(1))+' s',x(t),bottom+17);
    }
    if(isStop()){
      const end=x((profile.guard||record.guard).ms*.001);
      c.fillStyle='#ffb76f14';c.fillRect(left,top,end-left,bottom-top);
      line(end,top,end,bottom,'#f7b06e',[3,4]);
      c.textAlign='left';c.fillStyle='#ffbb77';c.fillText('CUT',end+4,top-10);
    }
    for(const i of [3,2,0,1]){
      c.lineWidth=2.4;c.lineJoin='round';c.setLineDash(i===2?[6,3]:[]);
      c.strokeStyle=colors[i];c.beginPath();
      series.forEach((r,j)=>{const a=x(r[0]),b=y(values(r)[i]);j?c.lineTo(a,b):c.moveTo(a,b)});
      c.stroke();
    }
    line(cx,top,cx,bottom,'#d5e4ebaa');
    values(sample).forEach((v,i)=>{
      c.beginPath();c.fillStyle=colors[i];c.arc(cx,y(v),4,0,Math.PI*2);c.fill();
    });
  }
  function scrub(e){
    if(!series)return;
    const {left,right}=layout();
    const t=until()*(e.clientX-plot.getBoundingClientRect().left-left)/(right-left);
    let ix=0;
    for(let i=1;i<series.length;i++)if(Math.abs(series[i][0]-t)<Math.abs(series[ix][0]-t))ix=i;
    axis.value=ix;draw();
  }
  plot.onpointerdown=e=>{plot.setPointerCapture(e.pointerId);scrub(e)};
  plot.onpointermove=e=>{if(plot.hasPointerCapture(e.pointerId))scrub(e)};
  axis.oninput=draw;
  $('atEarly').onclick=()=>{all=false;setup()};
  $('atAll').onclick=()=>{all=true;setup()};
  controls.forEach(el=>el.onchange=setup);
  function resize(){
    if(chart.hidden)return;
    $('atSheet').style.top=($('afBar').offsetTop+$('afBar').offsetHeight+16)+'px';
    draw();
  }
  const obs=new ResizeObserver(resize);
  obs.observe(plot);obs.observe($('afBar'));
  return active=>{
    chart.hidden=panel.hidden=!active;
    if(!active)return;
    resize();
    if(records)return setup();
    pending??=Promise.all(['at','au'].map(key=>fetch('/'+key+'-traces.json').then(r=>{
      if(!r.ok)throw Error(r.status);return r.json()
    }))).then(([old,current])=>old.map(row=>{
      const group=current.find(g=>g.h===row.h&&g.ambient===row.ambient);
      return {...row,profiles:[...row.profiles,...group.profiles.filter(p=>p.load===row.load)]};
    }));
    pending.then(rows=>{records=rows;setup()}).catch(()=>{
      pending=null;$('atWarning').textContent='Temperature data unavailable. Reopen Heat to retry.';
    });
  };
}
