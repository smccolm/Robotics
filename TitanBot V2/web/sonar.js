// AR · Paired, offline B15 drive replays. The live lab runs its own physics.
export function sonarView(data,drive){
  const $=id=>document.getElementById(id);
  const chart=$('arChart'), canvas=$('arPlot'), ctx=canvas.getContext('2d');
  const mode=$('arCase'), time=$('arAt'), field=$('arField'), live=$('arLive');
  const names={normal:'Normal approach',missing:'No echo',short:'60 µs spike',long:'38 ms pulse',
    held:'Held high',late:'Late rise',duplicate:'Two pulses',frozen:'Frozen distance',jitter:'Frozen with jitter'};
  const detail={
    normal:'The nearer of two returns sets the forward limit. The example pulse is for a target 45 cm away.',
    missing:'The line stays low. The previous receiver reused its last distance until it expired.',
    short:'A 60 µs pulse falls below the 100 µs minimum. Forward clearance is revoked.',
    long:'The line stays high beyond the 24 ms limit. The falling edge arrives at 38.3 ms.',
    held:'The missing falling edge invalidates the cycle. The transmitter waits for the line to go low.',
    late:'An 8 ms rise falls outside the 2 ms window. Its width alone would suggest clear space.',
    duplicate:'A second pulse in the same cycle invalidates the reading. The previous receiver used its width.',
    frozen:'The wheels advance while the return stays at 2.8 ms. The controller checks the change across 11 encoder edges.',
    jitter:'The return varies by up to 18 µs around 2.8 ms. The controller checks the trend across several pings.'};
  const colors=['#69edd1','#ffb176'],ink='#d7e6f1',muted='#9ab1c4',grid='#344b5a';
  const labels={gap:['Jaw clearance', 'mm',650],cm:['Forward reading','cm',65],speed:['Speed','mm/s',260]};
  for(const key of Object.keys(data.pulses)){
    for(const select of [mode,live])select.add(new Option(names[key],key));
  }
  let pair=[],left=0,right=0,scheduled=false;
  function setCase(){
    pair=[0,1].map(old=>data.cases.find(c=>c.old===old&&c.mode===mode.value));
    time.min=pair[0].trace[0][0];
    time.max=Math.max(...pair.map(c=>c.trace.at(-1)[0]));
    time.value=pair[0].trip??time.max;
    $('arNote').textContent=detail[mode.value];
    for(const [i,c] of pair.entries()){
      $('arResult'+i).textContent=c.ok?'Trip at '+(c.trip/1e3).toFixed(2)+' s · '+Math.floor(c.gap)+' mm min.':
        c.gap<=0?'Contact · no range stop':'Stop check failed';
    }
    render();
  }
  function render(){
    if(chart.hidden||scheduled)return;
    scheduled=true;
    requestAnimationFrame(()=>{scheduled=false;draw()});
  }
  function draw(){
    const w=canvas.clientWidth,h=canvas.clientHeight;
    if(!w||!h||chart.hidden)return;
    const scale=window.devicePixelRatio||1;
    canvas.width=w*scale;canvas.height=h*scale;
    ctx.scale(scale,scale);
    const small=w<560;
    const t=Number(time.value),start=Number(time.min),end=Number(time.max);
    const [name,unit,max]=labels[field.value],k=data.columns.indexOf(field.value);
    const l=left=small?36:60,r=right=w-(small?14:36),top=small?20:32;
    const bottom=h-32,base=top+Math.min(94,.15*h),y0=base+(small?74:103);
    const x=ms=>l+(r-l)*(ms-start)/(end-start),y=v=>bottom-(bottom-y0)*v/max;
    const text=(s,a,b,color=muted,align='left',bold=false)=>{
      ctx.font=(bold?'600 ':'')+(small?'11':'13')+'px system-ui';
      ctx.textAlign=align;ctx.fillStyle=color;ctx.fillText(s,a,b);
    };
    const line=(pts,color,width=1,dash=[])=>{
      ctx.beginPath();ctx.setLineDash(dash);ctx.strokeStyle=color;ctx.lineWidth=width;
      pts.forEach(([a,b],i)=>i?ctx.lineTo(a,b):ctx.moveTo(a,b));
      ctx.stroke();ctx.setLineDash([]);
    };
    const pulse=data.pulses[mode.value],duration=mode.value==='held'||mode.value==='long'?40000:mode.value==='late'?12000:4000;
    const px=us=>l+(r-l)*us/duration;
    text('ECHO   /   sample cycle',l,top,ink,'left',true);
    text('0 – '+duration/1000+' ms',r,top,muted,'right');
    const high=top+16;
    for(const level of [high,base])line([[l,level],[r,level]],grid);
    text('1',l-9,high+4,muted,'right');text('0',l-9,base+4,muted,'right');
    let level=base,steps=[[l,base]];
    for(const [us,value] of pulse){
      steps.push([px(us),level]);level=value?high:base;steps.push([px(us),level]);
    }
    steps.push([r,level]);line(steps,'#afd4ff',2);
    text('Trigger',l,base+19);
    const last=pulse.at(-1);
    text(!last?'No edges':last[1]?'No falling edge':(last[0]-pulse.at(-2)[0])+' µs high',r,base+19,ink,'right');
    text(name+'  /  '+unit,l,y0-22,ink,'left',true);
    text((t/1000).toFixed(2)+' s',r,y0-22,ink,'right',true);
    for(let j=0;j<=5;j++){
      const v=max*j/5;
      line([[l,y(v)],[r,y(v)]],grid);
      text(String(v),l-9,y(v)+4,muted,'right');
    }
    for(let ms=1000;ms<end-50;ms+=small?1000:500){
      line([[x(ms),y0],[x(ms),bottom]],grid);
      text(ms/1000+' s',x(ms),bottom+21,muted,'center');
    }
    if(mode.value!=='normal'){
      line([[x(data.fault),y0],[x(data.fault),bottom]],muted,1,[4,5]);
      text('Fault',x(data.fault)+5,y0-5);
    }
    line([[x(t),y0],[x(t),bottom]],ink,1);
    for(const i of [1,0]){
      const c=pair[i],color=colors[i];
      const pts=c.trace.map(row=>[x(row[0]),y(row[k])]);
      line(pts,color,2,i?[6,4]:[]);
      const row=c.trace.find(row=>row[0]===t);
      const dot=(a,b,fill)=>{
        ctx.beginPath();ctx.arc(a,b,4,0,Math.PI*2);ctx.fillStyle=fill;ctx.fill();
      };
      dot(...pts.at(-1),color);
      if(row)dot(x(t),y(row[k]),color);
      $('arRead'+i).textContent=row?row[k].toFixed(1)+' '+unit+' · '+(row[5]?'Braking':row[4]?'Driving':'Disarmed'):'Run ended';
    }
    $('arClock').textContent=(t/1000).toFixed(2)+' s';
  }
  mode.value='duplicate';live.value=mode.value;
  mode.onchange=setCase;
  field.onchange=time.oninput=render;
  function seek(e){
    const px=e.clientX-canvas.getBoundingClientRect().left;
    time.value=+time.min+Math.round((px-left)/(right-left)*(time.max-time.min)/10)*10;
    render();
  }
  canvas.onpointerdown=e=>{canvas.setPointerCapture(e.pointerId);seek(e)};
  canvas.onpointermove=e=>{if(e.buttons===1)seek(e)};
  $('arTry').onclick=()=>{live.value=mode.value;drive()};
  function resize(){
    const bar=$('afBar');
    chart.style.paddingTop=bar.offsetTop+bar.offsetHeight+6+'px';
    render();
  }
  const observer=new ResizeObserver(resize);
  observer.observe(canvas);observer.observe($('afBar'));
  return active=>{
    chart.hidden=$('arPanel').hidden=!active;
    if(active){resize();setCase()}
  };
}
