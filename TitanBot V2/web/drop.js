import * as T from 'three';
import {verifyBinary} from '/installed.js';

// Linear-elastic post response from the same two P60 journal sectors
// as print_fea. Superpose tensor components before taking von Mises.
export async function postLoads(scene,wheel,$,labels,seek){
  const [info,bin]=await Promise.all([fetch('/p60-fea.json').then(r=>r.json()),
    fetch('/p60-fea.bin').then(r=>r.arrayBuffer())]);
  if(info.wheel!==wheel.sha256)throw Error('Post solution and wheel revisions differ.');
  await verifyBinary(bin,info.sha256,'P60 post');
  const models={};
  for(const [name,s] of Object.entries(info.models)){
    const p=new Float32Array(bin,s.positions,s.count*3),g=new T.BufferGeometry();
    g.setAttribute('position',new T.BufferAttribute(p.slice(),3));
    g.setAttribute('color',new T.BufferAttribute(new Float32Array(p.length),3));
    g.setIndex(new T.BufferAttribute(new Uint32Array(bin,s.indices,s.size),1));
    const mesh=new T.Mesh(g,new T.MeshBasicMaterial({vertexColors:true,side:T.DoubleSide,
      polygonOffset:true,polygonOffsetFactor:1,polygonOffsetUnits:1}));
    const wire=new T.Mesh(g,new T.MeshBasicMaterial({color:0x112434,wireframe:true,transparent:true,opacity:.24}));
    mesh.visible=false;mesh.add(wire);scene.add(mesh);
    const modes=Object.fromEntries(s.stats.map(r=>[r.load,new Float32Array(bin,s[r.load],9*s.count)]));
    models[name]={mesh,wire,g,p,modes,stats:s.stats};
  }
  const angle=$('Angle'),plot=$('Plot');
  angle.replaceChildren(...Object.keys(info.history).sort((a,b)=>a-b).map(a=>new Option(a+'°',a)));
  angle.value='0';
  let side='outer',impact=false,last=1;
  const history=()=>info.history[angle.value];
  const index=t=>Math.round(t*(history().length-1));
  const time=t=>history()[index(t)][0].toFixed(3)+' ms';
  function chart(t){
    const h=history(),ctx=plot.getContext('2d'),max=h.at(-1)[2],end=h.at(-1)[0];
    ctx.clearRect(0,0,640,184);
    for(const [j,c] of [[2,'#70efd6'],[side==='outer'?3:5,'#f3b65f']]){
      ctx.beginPath();ctx.strokeStyle=c;ctx.lineWidth=4;
      for(const r of h)ctx.lineTo(638*r[0]/end,174-160*r[j]/max);
      ctx.stroke();
    }
    const x=638*h[index(t)][0]/end;
    ctx.beginPath();ctx.strokeStyle='white';ctx.lineWidth=2;ctx.moveTo(x,0);ctx.lineTo(x,184);ctx.stroke();
    $('End').textContent=time(1);
  }
  const colors=['#2256ac','#25afcf','#54d396','#ffe474','#e64532'].map(v=>new T.Color(v));
  const ink=new T.Color();
  function paint(t){
    last=t;
    if(!impact)side=$('Half').value;
    for(const [key,s] of Object.entries(models))s.mesh.visible=key===side;
    const {g,p,modes,stats,wire}=models[side],v=g.attributes.position,c=g.attributes.color;
    const row=history()[index(t)],j=side==='outer'?3:5;
    const a=impact?'compression':$('Force').value,b=row[j+1]<0?'lateral-':'lateral+';
    const f=impact?row[j]/20:1,h=impact?Math.abs(row[j+1])/10:0;
    const stress=new Float32Array(9);
    const limit=impact?100:12;
    let peak=0,deflection=0;
    for(let i=0;i<v.count;i++){
      for(let k=0;k<9;k++)stress[k]=f*modes[a][i*9+k]+h*modes[b][i*9+k];
      const [x,y,z,xx,yy,zz,xy,xz,yz]=stress;
      const vm=Math.sqrt(1.5*(xx*xx+yy*yy+zz*zz+2*(xy*xy+xz*xz+yz*yz)));
      peak=Math.max(peak,vm);deflection=Math.max(deflection,Math.hypot(x,y,z));
      v.setXYZ(i,p[3*i]+x,p[3*i+1]+y,p[3*i+2]+z);
      const level=Math.min(3.9999,4*vm/limit),n=Math.floor(level);
      ink.copy(colors[n]).lerp(colors[n+1],level-n);
      c.setXYZ(i,ink.r,ink.g,ink.b);
    }
    wire.visible=impact&&$('Grid').getAttribute('aria-pressed')==='true';
    c.needsUpdate=v.needsUpdate=true;
    $('StressCsv').href='/p60/p60-'+side+'.csv';
    const values=[['Surface peak',peak.toFixed(2)+' MPa'],['Max displacement',deflection.toFixed(3)+' mm']];
    if(impact){
      chart(t);
      labels('First contact · '+side+' post',
        'Level 200 mm drop, equal wheel loads. The replay ends at the first tread compression limit. The elastic post estimate excludes later impact and failure.',
        [['Normal force',row[2].toFixed(1)+' N'],['Tread work',row[7].toFixed(3)+' / '+info.energy.toFixed(3)+' J'],...values]);
    }else{
      const r=stats.find(r=>r.load===a);
      labels(side==='outer'?'Pin entry':'Blind seat','Printed P60 post · fixed base, 1.6 GPa assumed resin modulus. Displacement shown at actual scale.',
        [['Applied load',Math.round(r.N)+' N'],['Tetrahedra',r.tets.toLocaleString()],['Element peak',r.peak_MPa.toFixed(2)+' MPa'],...values]);
    }
  }
  $('Grid').onclick=()=>{$('Grid').setAttribute('aria-pressed',String($('Grid').getAttribute('aria-pressed')!=='true'));seek(last)};
  $('Peak').onclick=()=>seek(1);
  angle.onchange=()=>seek(last);
  $('Force').onchange=$('Half').onchange=()=>seek(last);
  plot.onclick=e=>{
    const h=history(),ms=h.at(-1)[0]*e.offsetX/plot.clientWidth;
    const j=h.findIndex(r=>r[0]>=ms);
    seek(j<0?1:j/(h.length-1));
  };
  return {time,paint,show(drop,key){impact=drop;side=key},
    hide(){for(const s of Object.values(models))s.mesh.visible=false}};
}
