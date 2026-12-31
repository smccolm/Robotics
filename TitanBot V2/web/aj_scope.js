// Read the same PAN terminal samples used for the engineering report.
export function servoScope(deck,local){
  const get=id=>document.getElementById(id);
  const plot=get('ajPlot'),ctx=plot.getContext('2d');
  const control='#ffbd71',paired='#74e6cf',muted='#acc2d2';
  let active=false,step='apply',at=100;
  function draw(){
    if(!active)return;
    const w=plot.clientWidth,h=plot.clientHeight,ratio=Math.min(devicePixelRatio,2);
    if(!w||!h)return;
    plot.width=w*ratio;plot.height=h*ratio;ctx.scale(ratio,ratio);
    const tap=get('ajCompare').value==='local',data=tap?local:deck;
    get('ajLeft').textContent=tap?'AJ · 896 µF':'Bare deck';
    get('ajRight').textContent=tap?'AJ + 17.6 µF each':'AJ · 896 µF';
    get('ajTable').href=tap?'/ak-edges.csv':'/aj-step.csv';
    get('ajSpice').href=tap?'/ak-spice.csv':'/aj-spice.csv';
    const sample=data.cases.find(s=>s.load===Number(get('ajLoad').value));
    const [a,b]=sample.traces.map(s=>s[step]);
    const falling=step==='apply';
    const low=Math.floor(Math.min(4.8,...a,...b)*10-0.5)/10;
    const high=Math.ceil(Math.max(5.5,...a,...b)*10+0.5)/10;
    const X=i=>52+(w-72)*i/(a.length-1),Y=v=>42+(h-94)*(high-v)/(high-low);
    function text(value,x,y,color=muted,align='left'){
      ctx.fillStyle=color;ctx.textAlign=align;ctx.fillText(value,x,y);
    }
    function line(x,y,u,v,color){
      ctx.strokeStyle=color;ctx.lineWidth=1;ctx.beginPath();ctx.moveTo(x,y);ctx.lineTo(u,v);ctx.stroke();
    }
    ctx.font='12px Consolas,monospace';
    for(let i=0;i<=1000;i+=w<460?250:100){
      const x=X(i);
      line(x,42,x,h-52,'#253d4d');text((i*data.dt_us).toFixed(1),x,h-31,muted,'center');
    }
    for(let d=Math.round(low*10);d<=Math.round(high*10);d++){
      const limit=d===48||d===55;
      if(!limit&&(d%((high-low)>1.3||h<280?5:2)||
          Math.min(Math.abs(Y(d/10)-Y(4.8)),Math.abs(Y(d/10)-Y(5.5)))<15))continue;
      const y=Y(d/10),color=limit?'#f79891':muted;
      line(52,y,w-20,y,limit?'#ad6464':'#304655');
      text((d/10).toFixed(1),41,y+4,color,'right');
    }
    for(const [trace,color] of [[a,control],[b,paired]]){
      ctx.lineWidth=2.4;ctx.strokeStyle=color;ctx.beginPath();
      trace.forEach((v,i)=>ctx.lineTo(X(i),Y(v)));ctx.stroke();
    }
    ctx.setLineDash([4,4]);line(X(at),42,X(at),h-52,'#cfdfed');ctx.setLineDash([]);
    text('PAN  /  V',12,20);text('Time  /  µs',w-20,h-8,muted,'right');
    text((at*data.dt_us).toFixed(2)+' µs',w-20,20,'white','right');
    for(const [trace,color,label,x] of [[a,control,tap?'AJ':'Bare',87],[b,paired,tap?'AK':'AJ',w>480?240:174]]){
      text(label+' '+trace[at].toFixed(3),x,20,color);
      ctx.fillStyle=color;ctx.beginPath();ctx.arc(X(at),Y(trace[at]),4,0,2*Math.PI);ctx.fill();
    }
    const summary=trace=>(falling?Math.min(...trace):Math.max(...trace)).toFixed(3)+' V';
    get('ajBefore').textContent=summary(a);get('ajAfter').textContent=summary(b);
    get('ajKind').textContent=falling?'Minimum at PAN':'Maximum at PAN';
    get('ajReading').textContent=(at*.05).toFixed(2)+' µs   ·   '+a[at].toFixed(3)+' V   /   '+b[at].toFixed(3)+' V';
    get('ajAt').setAttribute('aria-valuetext',get('ajReading').textContent);
  }
  plot.onpointermove=e=>{
    at=Math.min(1000,Math.max(0,Math.round((e.offsetX-52)*1000/(plot.clientWidth-72))));
    get('ajAt').value=at;draw();
  };
  get('ajAt').oninput=e=>{at=Number(e.target.value);draw()};
  get('ajCompare').onchange=get('ajLoad').onchange=draw;
  for(const id of ['apply','release'])get('aj'+id).onclick=()=>{
    step=id;
    for(const q of ['apply','release'])get('aj'+q).setAttribute('aria-pressed',String(q===step));
    draw();
  };
  new ResizeObserver(draw).observe(plot);
  return enabled=>{
    active=enabled;
    get('ajPanel').hidden=get('ajChart').hidden=!enabled;
    draw();
  };
}
