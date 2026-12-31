import * as T from 'three';

const $=id=>document.getElementById('aw'+id);
const controls=key=>Array.from($('Panel').querySelectorAll('[data-'+key+']'));
const special={
  FLT:'Both nFAULT pins share GPIO40. A trip cannot identify the side.',
  SLP:'GPIO8 via Z02. Form B34 across SLP and SG and solder its legs into both boards.',
  SG:'B34 return. This leg also connects the carrier ground to AF01.',
  PG:'Motor power return to AF01. Inspect the deck joint before fitting the chassis.',
  VIN:'Motor rail. Check polarity and continuity to both carriers.',
  VMM:'Protected output. Leave this hole empty.',
  AISEN:'Leave empty. Verify the stock channel A sense bridge.',
  BISEN:'Leave empty. Verify the stock channel B sense bridge.'
};

function bands(mesh){
  const coat=mesh.material.clone();
  coat.customProgramCacheKey=()=>'MFR-12-1k8';
  coat.onBeforeCompile=s=>{
    s.vertexShader='varying float axial;\n'+s.vertexShader.replace('#include <begin_vertex>',
      '#include <begin_vertex>\naxial=position.x-64.57;');
    s.fragmentShader='varying float axial;\n'+s.fragmentShader.replace('#include <color_fragment>',
      '#include <color_fragment>\n'+
      'if(min(min(abs(axial-.42),abs(axial-1.92)),abs(axial-2.92))<.11)diffuseColor.rgb=vec3(.15,.044,.018);\n'+
      'if(abs(axial-.92)<.11)diffuseColor.rgb=vec3(.25,.27,.29);\n'+
      'if(abs(axial-1.42)<.11)diffuseColor.rgb=vec3(.009,.011,.014);');
  };
  mesh.material=coat;
}

export function driverView(scene,parts,mat,pads,report,csv,draw,frame){
  const root=new T.Group(),nodes=[],pins={L:[],R:[]};
  root.visible=false;scene.add(root);
  let side='L',mode='seated',key='SLP',labels=true;
  const lit=new T.MeshStandardMaterial({color:0x218977,emissive:0x51f5cf,metalness:.4,roughness:.23,side:T.DoubleSide});
  const add=(item,owner,link,dz)=>{
    nodes.push({item,owner,link,dz,base:item.material});root.add(item);
  };
  for(const m of parts){
    const n=m.name;
    if(n==='AF01')add(m.clone(),null,null,0);
    if(n.startsWith('Thermal/Q02-'))add(m.clone(),n.includes('-2-')?'L':'R',null,2.2);
    if(!/^AW[LR]_/.test(n))continue;
    const obj=m.clone(),[,role,pin]=n.split('_');
    if(role==='bias')bands(obj);
    if(pin)obj.material=mat('#ccd0d1',true);
    const height=role==='bias'?19:role==='post'?(['SLP','SG'].includes(pin)?19:12):
      ['fillet','back'].includes(role)?null:6;
    add(obj,n[2],pin,height);
  }
  // Generated scalar fields. Check the plotted identities against the viewer manifest.
  for(const line of csv.trim().split(/\r?\n/).slice(1)){
    const [s,ref,i,pin,X,Y,net,connection]=line.split(',');
    const [signal,x,y,d,h,role]=pads['DRV'+s+'.'+i];
    if((signal||'open')!==net||x!==+X||y!==+Y||role!=='DRV'+s+'.'+pin)throw Error(ref+'.'+i);
    pins[s].push({ref,i,pin,net,connection});
    for(const z of [46.01,44.39]){
      const ring=new T.Mesh(new T.RingGeometry(h/2,d/2,40),mat('#d8b679',true));
      ring.position.set(x,y,z);add(ring,s,pin,0);
    }
  }
  // Virtual inspection overlay. Flip the lettering around the same X axis as
  // the view from below, leaving X order and the physical row positions intact.
  function guide(s,words,x,y,z,pitch,flip=false,empty=false){
    const canvas=document.createElement('canvas');
    canvas.width=200*words.length;canvas.height=72;
    const ink=canvas.getContext('2d');
    ink.textAlign='center';ink.textBaseline='middle';
    ink.fillStyle=empty?'#ffc686':'#eff0ea';ink.font='bold 46px Arial';
    words.forEach((word,i)=>ink.fillText(word,100+200*i,37,175));
    const texture=new T.CanvasTexture(canvas);
    texture.colorSpace=T.SRGBColorSpace;texture.anisotropy=4;
    const label=new T.Mesh(new T.PlaneGeometry(pitch*words.length,pitch*.36),
      new T.MeshBasicMaterial({map:texture,transparent:true,depthWrite:false}));
    label.position.set(x,y,z);
    if(flip)label.rotation.x=Math.PI;
    root.add(label);nodes.push({item:label,owner:s,guide:flip?'below':'above',z});
  }
  for(const s of ['L','R']){
    const y=s==='L'?14:-14;
    for(const sign of [1,-1]){
      const words=pins[s].slice(sign>0?0:8,sign>0?8:16).map(p=>p.pin);
      guide(s,words,65,y+sign*7.23,sign>0?51.28:48.77,2.54);
      guide(s,words,65,y+sign*3.43,44.37,2.54,true);
    }
    for(const i of [1,2]){
      const [,x,py,d,h]=pads['PD'+s+'.'+i];
      for(const z of [46.01,44.39]){
        const pad=new T.Mesh(new T.RingGeometry(h/2,d/2,36),mat('#c4a35e',true));
        pad.position.set(x,py,z);add(pad,s,null,0);
      }
    }
    guide(s,[(s==='L'?'X36':'X41')+' EMPTY'],61.825,y+8.08,44.37,5,true,true);
  }
  const current=()=>pins[side].find(p=>p.pin===key);
  const motor=()=>/^[AB](IN|OUT)/.test(key)?current().net.slice(0,2):'';
  function refresh(reset=true){
    const y=side==='L'?14:-14,split=mode==='layers';
    controls('aw').forEach(b=>b.setAttribute('aria-pressed',b.dataset.aw===mode));
    controls('side').forEach(b=>b.setAttribute('aria-pressed',b.dataset.side===side));
    for(const {item,owner,link,dz,base,guide,z} of nodes){
      if(guide){
        item.visible=labels&&side===owner&&((mode==='below')===(guide==='below'));
        item.position.z=z+(split?6:0);
        continue;
      }
      item.visible=(!owner||owner===side)&&(!split||dz!==null);
      if(item.geometry.type!=='RingGeometry')item.position.z=split?dz||0:0;
      item.material=link===key?lit:base;
    }
    const {ref,i,net,connection}=current();
    $('Pin').replaceChildren(...pins[side].map(p=>new Option(p.i+'  ·  '+p.pin+'   /   '+p.net,p.pin)));
    $('Pin').value=key;
    $('Route').textContent=ref+'.'+i+'  ·  '+key+'   /   '+net+'  ·  '+(connection.replace(' -> ',' → ')||special[key]);
    $('Motor').hidden=!motor();
    $('Motor').textContent='Check '+motor()+' motor alignment';
    $('Step').textContent=split?'Exploded view. Seat the tile first. Solder 11 straight links before adding the formed resistor. Solder is hidden.':
      mode==='below'?'Inspect 13 deck joints. The two resistor legs share the SLP and SG holes. Leave X36 and X41 empty.':
      'One resistor per carrier. Leave X36 and X41 empty. Check the 0.85 mm nominal gap above the trimmed links.';
    document.getElementById('afHint').textContent=ref+'   ·   '+key+'   /   '+net+'   ·   Drag to orbit';
    if(reset){
      if(split)frame([92,y-85,88],[65,y,56],55);
      else if(mode==='below')frame([65,y-18,-36],[65,y,44],33);
      else frame([70,y-33,118],[65,y+.7,49],39);
    }
    draw();
  }
  $('Labels').onclick=()=>{
    labels=!labels;$('Labels').setAttribute('aria-pressed',labels);refresh(false);
  };
  controls('aw').forEach(b=>b.onclick=()=>{mode=b.dataset.aw;refresh()});
  controls('side').forEach(b=>b.onclick=()=>{side=b.dataset.side;refresh()});
  $('Pin').onchange=()=>{key=$('Pin').value;refresh(false)};
  const plot=$('Plot'),time=$('Time');
  for(const c of report.cases)$('Case').add(new Option(c.label,c.id));
  $('Case').value='trip';
  function scope(){
    if(!root.visible||!plot.clientWidth)return;
    const c=report.cases.find(d=>d.id===$('Case').value);
    const [start,old,cut,source]=c.traces[+time.value];
    const result=t=>t===null?(c.width?'miss':'on'):'+'+(t-start)+' µs';
    $('Result').textContent='Polling '+result(old)+'   ·   Revised '+result(cut)+(source?' ('+source+')':'');
    $('Stamp').textContent=start+' µs';
    time.disabled=!c.width;
    $('Note').textContent=(c.width?c.width+' µs low. '+c.early+' of '+c.trials+' cases cut before release. ':'No fault. '+c.cut+' of '+c.trials+' false cuts. ')+
      (c.delay===null?'No edge service. ':'Assumed edge delay '+c.delay+' µs. ')+
      (c.timer?'Timer every 1 ms, shown at '+report.phase+' µs offset.':'Timer off.');
    const ctx=plot.getContext('2d'),w=plot.clientWidth,h=plot.clientHeight,d=devicePixelRatio;
    plot.width=Math.round(w*d);plot.height=Math.round(h*d);
    ctx.scale(d,d);ctx.font='11px system-ui';ctx.lineWidth=1;
    const pos=t=>68+(w-81)*t/5000;
    ctx.fillStyle='#213445';ctx.fillRect(pos(0),0,pos(report.gap)-pos(0),70);
    ctx.textAlign='center';ctx.fillStyle='#a8bccf';
    for(let t=0;t<=5000;t+=1000){
      ctx.fillText(t===5000?'5 ms':t/1000,pos(t),86);
      ctx.strokeStyle='#445566';ctx.beginPath();ctx.moveTo(pos(t),0);ctx.lineTo(pos(t),70);ctx.stroke();
    }
    ctx.setLineDash([3,3]);ctx.strokeStyle='#b9cad8';ctx.beginPath();
    for(const t of [0,report.gap]){ctx.moveTo(pos(t),0);ctx.lineTo(pos(t),70)}
    ctx.stroke();ctx.setLineDash([]);
    ctx.lineWidth=2;ctx.textAlign='left';
    function wave(y,label,color,a,b){
      ctx.strokeStyle=ctx.fillStyle=color;ctx.fillText(label,0,y+10);
      ctx.beginPath();ctx.moveTo(pos(0),y);
      if(a!==null){
        ctx.lineTo(pos(a),y);ctx.lineTo(pos(a),y+12);ctx.lineTo(pos(b??5000),y+12);
        if(b!==null){ctx.lineTo(pos(b),y);ctx.lineTo(pos(5000),y)}
      }else ctx.lineTo(pos(5000),y);
      ctx.stroke();
    }
    wave(4,'nFAULT','#fbbe76',c.width?start:null,start+c.width);
    wave(29,'Old EN','#b6cadd',old,null);
    wave(54,'New EN','#5fe7c7',cut,null);
  }
  $('Case').onchange=time.oninput=scope;
  function scrub(e){
    if(time.disabled)return;
    const r=plot.getBoundingClientRect();
    time.value=Math.round((e.clientX-r.left-68)*500/(r.width-81));scope();
  }
  plot.onpointerdown=e=>{plot.setPointerCapture(e.pointerId);scrub(e)};
  plot.onpointermove=e=>{if(plot.hasPointerCapture(e.pointerId))scrub(e)};
  new ResizeObserver(scope).observe(plot);
  return {motor,station(k){side=k[1];key=(k[0]==='F'?'A':'B')+'OUT1';mode='seated';refresh()},
    show(visible){
      $('Panel').hidden=$('Scope').hidden=!visible;
      root.visible=visible;
      if(visible){refresh();scope()}else draw();
    }};
}
