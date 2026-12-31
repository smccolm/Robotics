import * as T from 'three';

const $=id=>document.getElementById('av'+id);
const modes={
  seated:[[-14,-12,100],[-35.7,20.6,48],41,'Seat the screw through the carrier and spacer. Fit the nut under the loose deck before soldering either end of the four links.'],
  pads:[[-35.71,27.42,145],[-35.71,27.43,46],24,'Check CL, DA, G and + against SCL, SDA, GND and VIN. NC has no hole. Use the board marked AF01 AV.'],
  layers:[[-78,39,69],[-35.7,20.6,55],63,'Exploded view. Align the four posts with X53 and the single screw with H23. Leave VDD and SA0 open.'],
  below:[[-48,43,-16],[-35.7,20.6,43],43,'Check all four fillets and the M2 nut underneath. Remove the nut and desolder the links before lifting the carrier.']
};
const notes={
  turn:'A simulated 90°/s turn sweeps a 30 µT horizontal field across the board axes. The first reading is discarded.',
  wrong:'The compass reports an unexpected ID at startup. It receives no configuration writes. Gyro data remains available.',
  reset:'The gyro loses its configuration at 430 ms. The next check suppresses its data until reinitialization.',
  partial:'Only three of seven compass bytes arrive at 450 ms. The next complete vector is discarded to clear the latch.',
  overrun:'A compass overrun flag invalidates a whole vector. The gyro stays available.',
  stale:'Both devices stop marking data ready. Gaps show rejected packets on each channel.',
  field:'A 60 µT bias passes every digital check. A valid packet alone cannot establish heading.',
  clip:'The compass exceeds its selected range. Both reported field axes are suppressed.'
};

export function sensorView(scene,parts,mat,pads,report,draw,frame){
  const root=new T.Group(), pins=['SCL','SDA','GND','VIN'], nodes=[];
  scene.add(root);
  root.visible=false;
  let pin='SCL',mode='seated';
  const active=new T.MeshStandardMaterial({color:0x279888,toneMapped:false,emissive:0x49efce,side:T.DoubleSide,roughness:.27,metalness:.5});
  // Show the deck legends from deck_board.py on the component side. Keep
  // the clearance holes open, including the two unused carrier connections.
  const label=document.createElement('canvas');
  label.width=1024;label.height=96;
  const ctx=label.getContext('2d');
  ctx.textAlign='center';ctx.textBaseline='middle';
  ctx.fillStyle='#e6eee3';ctx.font='bold 78px Arial';
  ['NC','+','G','DA','CL'].forEach((s,i)=>ctx.fillText(s,102.4+204.8*i,48));
  const ink=new T.CanvasTexture(label);
  ink.colorSpace=T.SRGBColorSpace;
  const silk=new T.Mesh(new T.PlaneGeometry(12.7,1.19),
    new T.MeshBasicMaterial({map:ink,transparent:true,depthWrite:false}));
  silk.position.set(-35.71,31.5,46.022);
  root.add(silk);
  for(const [k,[,x,y,d,h]] of Object.entries(pads)){
    if(k.startsWith('IMU.')||Math.abs(x+35.7)>65||!h||h>=d)continue;
    for(const z of [46.01,44.39]){
      const pad=new T.Mesh(new T.RingGeometry(h/2,d/2,32),mat('#ceac61',true));
      pad.position.set(x,y,z);root.add(pad);
    }
  }
  // The STEP models a single envelope per passive. Differentiate the two
  // plated ends in the shader without changing fit or adding new geometry.
  function terminated(mesh){
    const g=mesh.geometry;g.computeBoundingBox();
    const size=g.boundingBox.getSize(new T.Vector3()),axis=size.x>size.y?'x':'y';
    const u=g.boundingBox.min[axis],len=size[axis];
    const surface=mesh.material.clone();
    surface.customProgramCacheKey=()=>mesh.name;
    surface.onBeforeCompile=s=>{
      s.vertexShader='varying float along;\n'+s.vertexShader.replace('#include <begin_vertex>',
        '#include <begin_vertex>\nalong=(position.'+axis+'-('+u.toFixed(6)+'))/'+len.toFixed(6)+';');
      s.fragmentShader='varying float along;\n'+s.fragmentShader.replace('#include <color_fragment>',
        '#include <color_fragment>\nif(abs(along-.5)>.30) diffuseColor.rgb=vec3(.44,.46,.49);');
    };
    mesh.material=surface;
  }
  function add(mesh,key,layer){
    root.add(mesh);
    nodes.push({mesh,key,layer,base:mesh.material});
  }
  for(const part of parts){
    const n=part.name;
    if(n!=='AF01'&&n!=='AV01'&&!n.startsWith('AV_'))continue;
    const level=n==='AV_screw'?19:n==='AV_nut'?-5:n==='AV01'?3:n==='AF01'?0:
      n.startsWith('AV_link_')?15:/^AV_(top|bottom)_/.test(n)?null:8;
    const m=part.clone();
    if(n==='AV_screw'||n==='AV_nut')m.material=mat('#ece4d5');
    if(n==='AV_board')m.material=mat('#155433');
    if(/^AV_package/.test(n)){
      m.geometry.computeBoundingBox();
      const v=m.geometry.boundingBox.getSize(new T.Vector3());
      if(Math.max(v.x,v.y)<2)terminated(m);
    }
    if(/^AV_(pad|bottom|top|link)_/.test(n))m.material=mat('#c6cbd0',true);
    add(m,n.split('_').at(-1),level);
  }
  for(const [i,key] of pins.entries()){
    const [,x,y,d,h]=pads['IMU.'+(i+1)];
    for(const z of [46.01,44.39]){
      const ring=new T.Mesh(new T.RingGeometry(h/2,d/2,48),mat('#d1b977',true));
      ring.position.set(x,y,z);
      add(ring,key,0);
    }
    const button=document.createElement('button');
    button.textContent=key;
    button.onclick=()=>{pin=key;refresh(false)};
    $('Pins').append(button);
  }
  const buttons=document.querySelectorAll('[data-av]');
  for(const b of buttons)b.onclick=()=>{mode=b.dataset.av;refresh(true)};
  function refresh(reset){
    const exploded=mode==='layers';
    for(const {mesh,layer,key,base} of nodes){
      mesh.visible=mode==='pads'?layer===0:!exploded||layer!==null;
      mesh.material=key===pin?active:base;
      if(mesh.name)mesh.position.z=exploded&&layer?layer:0;
    }
    for(const b of buttons)b.setAttribute('aria-pressed',b.dataset.av===mode);
    for(const b of $('Pins').children)b.setAttribute('aria-pressed',b.textContent===pin);
    const i=pins.indexOf(pin)+1,[net]=pads['IMU.'+i];
    $('Route').textContent='X53.'+i+'   ·   '+net+'  →  '+pin+'   ·   6.60 mm link';
    const [eye,target,width,step]=modes[mode];
    $('Step').textContent=step;
    if(reset)frame(eye,target,width);
    draw();
  }

  const plot=$('Plot'),slider=$('Time'),choice=$('Case');
  for(const c of report.cases)choice.add(new Option(c.label,c.id));
  function inspect(){
    const {id,points}=report.cases[choice.selectedIndex],i=Number(slider.value);
    const [ms,t,...raw]=points[i];
    $('Stamp').textContent=ms+' ms';
    $('Note').textContent=notes[id];
    $('Raw').textContent='Poll '+t+' ms · counts Z / X / Y\n'+raw.map(n=>n??'—').join(' / ');
    slider.setAttribute('aria-valuetext',ms+' milliseconds');
    const w=plot.clientWidth,h=plot.clientHeight,dpr=Math.min(2,devicePixelRatio);
    if(!w||!h)return;
    plot.width=w*dpr;plot.height=h*dpr;
    const g=plot.getContext('2d');
    g.scale(dpr,dpr);
    const x=j=>24+(w-30)*j/(points.length-1),y=v=>7+(100-v)*(h-14)/140;
    g.lineWidth=1;
    for(const v of [100,50,0,-40]){
      g.strokeStyle=v===0?'#637686':'#2a3948';
      g.fillStyle='#a3b8c9';g.font='10px Consolas,monospace';g.fillText(v,0,y(v)+3);
      g.beginPath();g.moveTo(24,y(v));g.lineTo(w-6,y(v));g.stroke();
    }
    g.strokeStyle='#e2edf7';g.beginPath();g.moveTo(x(i),0);g.lineTo(x(i),h);g.stroke();
    const axes=[['G','Z','°/s',.00875,'#fab96d'],['X','X','µT',1/68.42,'#74f0d2'],['Y','Y','µT',1/68.42,'#97baff']];
    axes.forEach(([el,label,unit,factor,color],k)=>{
      const v=raw[k];
      $(el).style.color=color;
      $(el).textContent=label+' '+(v==null?'—':(v*factor).toFixed(1)+' '+unit);
      g.beginPath();g.strokeStyle=g.fillStyle=color;g.lineWidth=2;
      let prev=null;
      points.forEach((p,j)=>{
        const n=p[k+2];
        if(prev!=null)g.lineTo(x(j),y(prev*factor));
        if(n!=null)g[prev==null?'moveTo':'lineTo'](x(j),y(n*factor));
        prev=n;
      });
      g.stroke();
      if(v!=null){g.beginPath();g.arc(x(i),y(v*factor),4,0,Math.PI*2);g.fill()}
    });
  }
  slider.max=report.cases[0].points.length-1;
  slider.oninput=choice.onchange=inspect;
  function seek(e){
    const r=plot.getBoundingClientRect();
    slider.value=Math.round((e.clientX-r.left-24)*slider.max/(r.width-30));
    inspect();
  }
  plot.onpointerdown=e=>{plot.setPointerCapture(e.pointerId);seek(e)};
  plot.onpointermove=e=>{if(plot.hasPointerCapture(e.pointerId))seek(e)};
  new ResizeObserver(()=>{if(root.visible)inspect()}).observe(plot);
  return visible=>{
    root.visible=visible;
    $('Scope').hidden=$('Panel').hidden=!visible;
    if(visible){
      document.getElementById('afHint').textContent='Drag the plot to read a packet   ·   Gaps show invalid data';
      refresh(true);inspect();
    }else draw();
  };
}
