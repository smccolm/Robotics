import * as T from 'three';
import {verifyBinary} from '/installed.js';

const $=id=>document.getElementById('pcb'+id);
const mm=n=>n.toFixed(3).replace(/0+$/,'').replace(/\.$/,'')+' mm';
const names={
  'F.SilkS':'Top legend','F.Mask':'Top mask','F.Cu':'Top · VS',
  'FR4.1':'Prepreg','In1.Cu':'Ground · GND','FR4.2':'Core',
  'In2.Cu':'Inner signals','FR4.3':'Prepreg','B.Cu':'Bottom · V5',
  'B.Mask':'Bottom mask','B.SilkS':'Bottom legend'
};

// The vertex table follows oriented contours. The holes are interior
// contours, including on the actual poured planes and at trace ends.
// Keep the broad faces flat and interpolate only the curved wall normals.
function extrude(buf,{offset,points:n,indices,rings},thickness){
  const xy=new Float32Array(buf,offset,2*n);
  const top=new Uint32Array(buf,offset+8*n,indices);
  const loops=new Int32Array(buf,offset+8*n+4*indices,rings);
  const count=thickness?4*n:n;
  const uv=new T.BufferAttribute(new Float32Array(2*count),2);
  const p=new T.BufferAttribute(new Float32Array(3*count),3);
  const normal=new T.BufferAttribute(new Int16Array(3*count),3,true);
  const idx=new Uint32Array(thickness?2*indices+6*n:indices);
  idx.set(top);
  for(let i=0;i<n;i++){
    const x=xy[2*i],y=xy[2*i+1],z=thickness/2;
    for(let j=i;j<count;j+=n)uv.setXY(j,x/6,y/6);
    p.setXYZ(i,x,y,z);normal.setXYZ(i,0,0,1);
    if(!thickness)continue;
    p.setXYZ(i+n,x,y,-z);normal.setXYZ(i+n,0,0,-1);
    p.setXYZ(i+2*n,x,y,z);p.setXYZ(i+3*n,x,y,-z);
  }
  const g=new T.BufferGeometry();
  if(thickness){
    for(let i=0;i<indices;i++)idx[indices+i]=n+top[indices-1-i];
    let start=0,plain=2*indices,plated=idx.length;
    for(const size of loops){
      const end=start+Math.abs(size);
      for(let i=start;i<end;i++){
        const prev=i===start?end-1:i-1,next=i===end-1?start:i+1;
        const dx=xy[2*next]-xy[2*prev],dy=xy[2*next+1]-xy[2*prev+1];
        const len=Math.hypot(dx,dy)||1;
        const a=i+2*n,b=next+2*n;
        normal.setXYZ(a,dy/len,-dx/len,0);normal.setXYZ(a+n,dy/len,-dx/len,0);
        // Negative contour sizes mark the walls of plated holes in FR4.
        if(size<0)plated-=6;
        idx.set([a,a+n,b,b,a+n,b+n],size<0?plated:plain);
        if(size>0)plain+=6;
      }
      start=end;
    }
    if(start!==n||plated!==plain)throw Error('Invalid PCB contours');
    if(plated<idx.length){
      g.addGroup(0,plain,0);
      g.addGroup(plated,idx.length-plated,1);
    }
  }
  g.setIndex(new T.BufferAttribute(idx,1));
  g.setAttribute('uv',uv);
  g.setAttribute('position',p);g.setAttribute('normal',normal);
  return g;
}

// Millimetre-scale surface finish. The weave and brushed texture are
// illustrative, and never change the copper boundaries or drill diameter.
function finishMap(woven){
  const n=256,data=new Uint8Array(n*n);
  let seed=281;
  const noise=()=>((seed=Math.imul(seed,1664525)+1013904223>>>0)/4294967296)-.5;
  for(let j=0;j<n;j++){
    const streak=noise();
    for(let i=0;i<n;i++){
      const x=i*Math.PI/8,y=j*Math.PI/8;
      const weave=35*Math.sin(x)*Math.sin(y)+12*(Math.cos(2*x)+Math.cos(2*y));
      data[j*n+i]=128+(woven?weave:streak*22)+noise()*65;
    }
  }
  const map=new T.DataTexture(data,n,n,T.RedFormat);
  map.wrapS=map.wrapT=T.RepeatWrapping;
  map.generateMipmaps=true;map.minFilter=T.LinearMipmapLinearFilter;map.magFilter=T.LinearFilter;
  map.needsUpdate=true;
  return map;
}

export function pcbView(scene,cam,orbit,read,draw){
  const root=new T.Group();
  root.name='AF01 stack';root.visible=false;scene.add(root);
  const surface=(color,metalness,roughness,options={})=>
    new T.MeshStandardMaterial({color,metalness,roughness,...options});
  const satin=finishMap(false),woven=finishMap(true);
  const copper=surface('#e89b60',.78,.40,{bumpMap:satin,bumpScale:.012});
  // Local grazing highlights give the laminate and foil distinct finishes.
  for(const [x,y,z,power] of [[-106,135,226,64000],[100,-128,-213,59000]]){
    const light=new T.PointLight(0xffefdd,power);
    light.position.set(x,y,z);root.add(light);
  }
  const barrel=surface('#c47e47',.69,.33);
  const glass=surface('#726541',.06,.60,{bumpMap:woven,bumpScale:.012});
  const ink=surface('#f5f4e4',.03,.46,{side:T.DoubleSide,polygonOffset:true,polygonOffsetFactor:-1,polygonOffsetUnits:-2});
  const mask=surface('#005560',.02,.54,{transparent:true,depthWrite:false,bumpMap:satin,bumpScale:.016});
  const selected=surface('#ffc050',.37,.34,{emissive:0xbe6c12,emissiveIntensity:.6});
  const muted=surface('#233235',.28,.55);
  const coats={Copper:copper,Dielectric:[glass,barrel],Legend:ink,SolderMask:mask};
  const layers=[],foils=[],cache=new Map();
  let active=false,mode='all',fraction=0,raf=0,toward=1,net='',preset='angle';
  let movingCamera=false,manual=false,span=315,height=142,via;
  const controls=$('Controls'),slider=$('Spread'),play=$('Play');
  const layerButtons=$('Layers');
  const views=[...$('Views').querySelectorAll('button')];
  const modes=[...$('Modes').querySelectorAll('button')];

  async function load(){
    const [info,buf]=await Promise.all([read('compact-pcb.json'),read('compact/pcb.bin','arrayBuffer')]);
    await verifyBinary(buf,info.sha256,'PCB');
    const holes=info.holes.filter(h=>h[3]==='via');
    // Use a populated region around the center of the board for inspection.
    via=holes.reduce((a,b)=>Math.hypot(a[0],a[1])<Math.hypot(b[0],b[1])?a:b);
    $('Counts').textContent=info.counts.pad+' pads · '+info.counts.via+' vias · '+info.counts.mount+' mounts';
    for(const layer of info.layers){
      const group=new T.Group();
      group.name=layer.name;root.add(group);
      for(const [id,connection] of layer.parts){
        const key=id+'/'+layer.thickness;
        if(!cache.has(key))cache.set(key,extrude(buf,info.meshes[id],layer.thickness));
        const mesh=new T.Mesh(cache.get(key),coats[layer.type]);
        mesh.name=connection||layer.name;
        group.add(mesh);
        if(layer.type==='Copper')foils.push(mesh);
      }
      const button=document.createElement('button');
      button.type='button';button.dataset.layer=layer.name;button.dataset.kind=layer.type;
      const code=document.createElement('span'),gauge=document.createElement('span');
      code.textContent=layer.name.startsWith('FR4.')?'FR4':layer.name;
      gauge.textContent=layer.thickness?mm(layer.thickness):'Ink';
      button.append(code,names[layer.name],gauge);
      button.onclick=()=>choose(mode===layer.name?'all':layer.name);
      layerButtons.append(button);
      const tag=document.createElement('span');
      tag.textContent=layer.name;tag.dataset.kind=layer.type;
      $('Labels').append(tag);
      layers.push({...layer,group,button,tag});
    }
    $('Panel').dataset.ready='true';
    return info.sha256;
  }
  // Clone only the transforms and installed finishes. All drawings share
  // the decoded contour meshes, while the inspector can spread, isolate
  // or recolor its own objects without moving the robot's board.
  const mountedFoils=[];
  let mountedMask;
  async function mount(display){
    const digest=await load();
    if(display.pcb!==digest)throw Error('Assembly and PCB revisions differ.');
    root.position.z=display.deckZ;
    finish();
    const assembly=new T.Group();
    assembly.name='AF01';
    assembly.userData.pcb=digest;
    mountedMask=mask.clone();
    // Broad, satin highlights keep the etched pattern legible in the
    // grazing light used for the chassis and the moving follow camera.
    mountedMask.roughness=.85;
    mountedMask.metalness=0;
    const mountedGlass=glass.clone();
    for(const {group,z} of layers){
      const foil=group.clone();
      foil.position.z=display.deckZ+z;
      for(const m of foil.children){
        if(m.material===copper)mountedFoils.push(m);
        if(m.material===mask)m.material=mountedMask;
        if(Array.isArray(m.material))m.material=[mountedGlass,barrel];
        m.receiveShadow=true;
        m.castShadow=foil.name==='FR4.1';
      }
      assembly.add(foil);
    }
    return assembly;
  }

  function traceMounted(value){
    for(const mesh of mountedFoils)mesh.material=!value?copper:mesh.name===value?selected:muted;
    mountedMask.opacity=value?.19:.10;
    mountedMask.blending=value?T.NormalBlending:T.CustomBlending;
  }

  function highlight(value){
    net=value;
    for(const mesh of foils)mesh.material=!net?copper:mesh.name===net?selected:muted;
    finish();
    $('Trace').textContent=net?[...new Set(foils.filter(m=>m.name===net).map(m=>m.parent.name))].join(' · '):'';
  }
  function finish(){
    // Transmitted color follows the etched foil while the mask is
    // seated. Fade in the separate material finishes as the stack opens.
    const seated=mode==='all'?1-T.MathUtils.smoothstep(fraction,0,.15):0;
    mask.blending=net?T.NormalBlending:T.CustomBlending;
    mask.blendSrc=T.SrcAlphaFactor;mask.blendDst=T.SrcColorFactor;
    mask.blendSrcAlpha=T.OneFactor;mask.blendDstAlpha=T.OneMinusSrcAlphaFactor;
    mask.opacity=net?.19:.87-.77*seated;
    glass.color.set('#726541').lerp(new T.Color('#08171a'),seated);
  }
  function stop(){
    cancelAnimationFrame(raf);raf=0;
    play.textContent=toward>0?'Spread':'Collapse';
  }
  function animate(){
    if(raf){stop();return}
    const from=fraction,to=toward>0?1:0;
    const start=performance.now(),duration=Math.max(450,Math.abs(to-from)*3800);
    function step(t){
      const u=Math.min(1,Math.max(0,(t-start)/duration));
      fraction=from+(to-from)*u*u*(3-2*u);
      if(u===1){toward=-toward;stop()}
      else raf=requestAnimationFrame(step);
      layout();
    }
    play.textContent='Pause';raf=requestAnimationFrame(step);
  }
  function choose(next){
    stop();mode=next;manual=false;cam.zoom=1;
    if(mode!=='all'&&mode!=='copper')preset=mode.startsWith('B.')?'bottom':'top';
    else preset='angle';
    layout();
  }
  function layout(){
    if(!active||!layers.length)return;
    finish();
    const solo=mode!=='all'&&mode!=='copper';
    const visible=layers.filter(l=>mode==='all'||l.name===mode||(mode==='copper'&&l.type==='Copper'));
    const space=solo?0:fraction*(mode==='copper'?44:19);
    for(const layer of layers){
      const idx=visible.indexOf(layer);
      layer.group.visible=idx>=0;
      layer.group.position.z=solo?0:layer.z+space*((visible.length-1)/2-idx);
      layer.button.setAttribute('aria-pressed',String(mode===layer.name));
      layer.button.classList.toggle('pcbHidden',idx<0);
    }
    for(const b of modes)b.setAttribute('aria-pressed',String(b.value===mode));
    for(const b of views)b.setAttribute('aria-pressed',String(!manual&&preset===b.value));
    slider.disabled=play.disabled=solo;
    slider.value=Math.round(1000*fraction);
    $('Amount').textContent=solo?'Solo':Math.round(100*fraction)+'%';
    slider.setAttribute('aria-valuetext',$('Amount').textContent);
    $('Solo').hidden=!solo;
    if(!manual){
      const close=preset==='via',flat=preset==='top'||preset==='bottom';
      const u=solo?0:fraction;
      const elevation=close?84:flat?89.999:66-u*(mode==='copper'?43:56);
      const pitch=elevation*Math.PI/180,yaw=flat||close?0:(-9+u*6)*Math.PI/180;
      const extent=1.6+space*(visible.length-1);
      const sx=285*Math.cos(yaw)+86*Math.abs(Math.sin(yaw));
      const sy=86*Math.cos(yaw)+285*Math.abs(Math.sin(yaw));
      span=close?12:1.07*sx;
      height=close?6:1.12*(sy*Math.sin(pitch)+extent*Math.cos(pitch));
      movingCamera=true;
      orbit.target.set(close?via[0]:-10.5,close?via[1]:0,root.position.z);
      cam.position.set(Math.sin(yaw)*Math.cos(pitch),-Math.cos(yaw)*Math.cos(pitch),
        Math.sin(pitch)*(preset==='bottom'?-1:1)).multiplyScalar(510).add(orbit.target);
      orbit.update();movingCamera=false;
    }
    draw();
  }
  // Label at the projected left edge. Hide on orbit and on narrow
  // screens where the names would obscure the actual board geometry.
  function annotate(){
    const labels=$('Labels');
    labels.hidden=!active||manual||fraction<.8||!['all','copper'].includes(mode);
    if(labels.hidden)return;
    const width=labels.clientWidth,height=labels.clientHeight;
    for(const {group,tag} of layers){
      tag.hidden=!group.visible;
      if(tag.hidden)continue;
      const at=new T.Vector3(-153,0,root.position.z+group.position.z).project(cam);
      const edge=width*(1+at.x)/2;
      if(edge<83||height<295){labels.hidden=true;return}
      tag.style.top=(height*(1-at.y)/2)+'px';
      tag.style.left=(edge-10)+'px';
    }
  }
  orbit.addEventListener('start',()=>{
    if(active&&!movingCamera){
      manual=true;$('Labels').hidden=true;
      for(const b of views)b.setAttribute('aria-pressed','false');
    }
  });
  for(const b of modes)b.onclick=()=>choose(b.value);
  for(const b of views)b.onclick=()=>{
    stop();preset=b.value;manual=false;cam.zoom=1;
    if(preset!=='angle'&&(mode==='all'||mode==='copper')){
      fraction=0;toward=1;stop();
    }
    layout();
  };
  $('Solo').onclick=()=>choose('all');
  function prepareSpread(){
    if(!manual&&preset!=='angle'){preset='angle';cam.zoom=1}
  }
  play.onclick=()=>{prepareSpread();animate()};
  slider.oninput=()=>{
    prepareSpread();fraction=+slider.value/1000;
    if(fraction===1)toward=-1;
    if(fraction===0)toward=1;
    stop();layout();
  };
  document.addEventListener('visibilitychange',()=>{if(document.hidden)stop()});
  return {
    show(on){
      active=on;stop();root.visible=on;$('Labels').hidden=true;
      $('Panel').hidden=controls.hidden=!on;
      if(!on)return;
      mode='all';preset='angle';manual=false;fraction=0;toward=1;stop();
      layout();
    },
    mount,highlight,traceMounted,annotate,
    get framing(){return movingCamera},
    frame:ratio=>Math.max(span,ratio*height),
    pause:stop
  };
}
