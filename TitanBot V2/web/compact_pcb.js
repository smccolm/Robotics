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

  const library=new Map(),mountedFoils=[],boardSelect=$('Board'),netSelect=$('Net');
  let info,code,width,depth,center,spacing,mountedMask;
  function decode(id,board,meshes,buffer){
    const byLayer=board.layers.map(layer=>{
      const group=new T.Group();
      group.name=layer.name;
      for(const [index,connection] of layer.parts){
        const key=id+'/'+index+'/'+layer.thickness;
        if(!cache.has(key))cache.set(key,extrude(buffer,meshes[index],layer.thickness));
        const mesh=new T.Mesh(cache.get(key),coats[layer.type]);
        mesh.name=connection||layer.name;
        group.add(mesh);
      }
      return {...layer,group};
    });
    library.set(id,{board,byLayer});
  }

  // Inspector and installed copies have independent transforms and finishes.
  // Only the decoded, immutable geometry is shared across all instances.
  function assemble(id,name,pose,buf,profiles){
    const {board,byLayer}=library.get(id);
    const result=new T.Group();
    result.name=name;
    result.userData.card=id;
    const local=new T.Group();
    local.applyMatrix4(new T.Matrix4().set(...pose,0,0,0,1));
    result.add(local);
    const coat=mask.clone(),base=glass.clone();
    coat.color.set(board.color);coat.roughness=.85;coat.metalness=0;
    if(!board.custom)coat.opacity=.48;
    if(id==='AF01')mountedMask=coat;
    for(const {group,z,type} of byLayer){
      const layer=group.clone();
      layer.position.z=z;
      for(const m of layer.children){
        if(m.material===mask)m.material=coat;
        if(Array.isArray(m.material))m.material=[base,barrel];
        if(id==='AF01'&&type==='Copper')mountedFoils.push(m);
        m.receiveShadow=true;
        m.castShadow=layer.name==='FR4.1'||layer.name==='Body';
      }
      local.add(layer);
    }
    // Installation-only contacts and capped thermal bores. Bare drills
    // stay open in the layer inspector, as they do in the AF01 view.
    const add=(label,index,d,z)=>{
      const key=id+'/'+label;
      if(!cache.has(key))cache.set(key,extrude(buf,profiles[index],d));
      const extra=new T.Mesh(cache.get(key),copper);
      extra.name=label;extra.position.z=z;extra.receiveShadow=true;local.add(extra);
    };
    if(board.finish){
      const [i,d,base]=board.finish;
      add('Contact',i,d,base+d/2);
    }
    if(board.caps)add('Thermal fill',board.caps[0],board.thickness+.055,.0275);
    // Keep the original deck hierarchy for tools that measure in chassis Z.
    if(id==='AF01'){
      for(const layer of [...local.children]){
        layer.position.z+=pose[11];result.add(layer);
      }
      result.remove(local);
      result.userData.pcb=board.sha256;
    }
    return result;
  }

  function monitorTable(report){
    const {selected_um,budget_mOhm,ceiling_A,acceptance_model,hot_C,copper_ratio,package_typ_mOhm,joint_pair_assumed_mOhm}=report;
    $('Limits').textContent='Peak current was '+report.missions.peak_A.toFixed(2)+' A in drive trials and '+
      acceptance_model.highest_accepted_A.toFixed(2)+' A in passing DC cases. The 3S ceiling is '+
      ceiling_A+' A. Hot path limit '+budget_mOhm+' mΩ.';
    for(const [um,entry] of Object.entries(report.adverse)){
      const row=$('Cases').insertRow();
      if(+um===selected_um)row.className='selected';
      row.insertCell().textContent=um+' µm';
      row.insertCell().textContent=entry.path_mOhm.toFixed(2)+' mΩ';
      row.insertCell().textContent=(entry.margin_mOhm>0?'+':'')+entry.margin_mOhm.toFixed(2)+' mΩ';
    }
    $('Assumptions').textContent='Modeled at '+hot_C+' °C and '+Math.round(100*copper_ratio)+
      '% effective copper. Includes '+package_typ_mOhm+' mΩ typical package and '+joint_pair_assumed_mOhm+
      ' mΩ assumed for both joints. Measure on hardware.';
  }

  async function mount(display){
    const [deck,deckBin,cards,buf,monitor]=await Promise.all([
      read('compact-pcb.json'),read('compact/pcb.bin','arrayBuffer'),
      read('compact-cards.json'),read('compact/cards.bin','arrayBuffer'),read('monitor-load.json')
    ]);
    await Promise.all([verifyBinary(deckBin,deck.sha256,'AF01'),verifyBinary(buf,cards.sha256,'PCB library')]);
    if(display.pcb!==deck.sha256||display.cards!==cards.sha256||display.model!==cards.model)
      throw Error('Assembly and PCB revisions differ.');
    Object.assign(deck,{label:'Control deck',color:'#005560',custom:true,thickness:1.6,
      source:'KiCad / Gerber / Excellon',notes:'Via centers are open for inspection. The fabrication masks cover them.'});
    decode('AF01',deck,deck.meshes,deckBin);
    for(const [key,board] of Object.entries(cards.boards))decode(key,board,cards.meshes,buf);
    for(const [custom,title] of [[true,'Fabrication data'],[false,'Purchased · exterior only']]){
      const section=document.createElement('optgroup');
      section.label=title;
      for(const [id,{board}] of library)if(board.custom===custom)
        section.append(new Option(id+' · '+board.label,id));
      boardSelect.append(section);
    }
    monitorTable(monitor);
    finish();
    const assemblies=new Map();
    assemblies.set('AF01',assemble('AF01','AF01',[1,0,0,0,0,1,0,0,0,0,1,display.deckZ],deckBin,deck.meshes));
    for(const [name,[id,pose]] of Object.entries(cards.mounts))
      assemblies.set(name,assemble(id,name,pose,buf,cards.meshes));
    root.position.z=display.deckZ;
    $('Panel').dataset.ready='true';
    return {assemblies,replaced:cards.replaced,boards:cards.boards};
  }

  function chooseBoard(id){
    stop();
    code=library.has(id)?id:'AF01';
    const deck=code==='AF01';
    const model=library.get(code);
    info=model.board;
    for(const l of layers)root.remove(l.group);
    layers.length=foils.length=0;
    layerButtons.replaceChildren();$('Labels').replaceChildren();
    root.name=code+' stack';boardSelect.value=code;
    mask.color.set(info.color);
    const [x0,y0,x1,y1]=info.outline;
    width=x1-x0;depth=y1-y0;center=[(x0+x1)/2,(y0+y1)/2];
    spacing=deck?19:Math.max(width,depth)*.88/(info.layers.length-1);
    const wanted=info.holes.filter(h=>h[3]==='via');
    const points=wanted.length?wanted:info.holes.filter(h=>h[3]==='pad');
    via=points.slice().sort((a,b)=>Math.hypot(a[0],a[1])-Math.hypot(b[0],b[1]))[0];
    views.find(b=>b.value==='via').hidden=!via;
    views.find(b=>b.value==='via').textContent=wanted.length?'Via detail':'Hole detail';
    const labels={...names,'F.Cu':deck?'Top · VS':info.custom?'Top copper':'Top contacts',
      'B.Cu':deck?'Bottom · V5':info.custom?'Bottom copper':'Back contacts',
      'In1.Cu':deck?'Ground · GND':'Inner copper 1','In2.Cu':deck?'Inner signals':'Inner copper 2',
      'FR4.1':info.layers.some(l=>l.name==='FR4.2')?'Prepreg':'Core',Body:'Board body'};
    for(const layer of model.byLayer){
      const {group}=layer;
      root.add(group);
      if(layer.type==='Copper')foils.push(...group.children);
      const button=document.createElement('button');
      button.type='button';button.dataset.layer=layer.name;button.dataset.kind=layer.type;
      const ref=document.createElement('span'),gauge=document.createElement('span');
      ref.textContent=layer.name.startsWith('FR4.')?'FR4':layer.name;
      gauge.textContent=!layer.thickness?'Ink':info.custom?mm(layer.thickness):'Model';
      button.append(ref,labels[layer.name],gauge);
      button.onclick=()=>choose(mode===layer.name?'all':layer.name);
      layerButtons.append(button);
      const tag=document.createElement('span');
      tag.textContent=layer.name;tag.dataset.kind=layer.type;
      $('Labels').append(tag);
      layers.push({...layer,button,tag});
    }
    const nets=[...new Set(foils.map(m=>m.name))].filter(n=>!n.endsWith('.Cu')).sort();
    netSelect.replaceChildren(new Option('All board nets',''),...nets.map(n=>new Option(n,n)));
    netSelect.hidden=deck||!nets.length;
    document.getElementById('afNet').value='';
    for(const k of ['afNet','afNetLabel','afLinks'])document.getElementById(k).hidden=!deck;
    document.getElementById('afTitle').textContent=code+' · '+info.label;
    const copperCount=layers.filter(l=>l.type==='Copper').length;
    document.getElementById('afDesc').textContent=info.custom?
      copperCount+' copper layers · '+Number(info.thickness.toFixed(4))+' mm · '+info.source:
      info.source+' · Exterior reconstruction. Internal routing and layer count unverified.';
    $('Counts').textContent=info.holes.length?
      [ ['pad','through pads'],['via','vias'],['mount','mounts'] ].filter(([k])=>info.counts[k])
        .map(([k,label])=>info.counts[k]+' '+label).join(' · '):'Surface features only';
    $('Notes').textContent=info.notes+(info.custom?'':' Film thickness and print are illustrative.');
    $('Monitor').hidden=code!=='N01';
    $('Photo').href='#compact-studio?board='+code;
    mode='all';preset='angle';manual=false;fraction=0;toward=1;net='';cam.zoom=1;stop();
    highlight('');layout();
  }
  boardSelect.onchange=()=>{
    chooseBoard(boardSelect.value);
    history.replaceState(null,'',code==='AF01'?'#view-deck':'#view-deck?board='+code);
  };
  netSelect.onchange=()=>{highlight(netSelect.value);draw()};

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
    mask.opacity=net?.19:.87-(info && !info.custom ? .39 : .77)*seated;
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
    const step=mode==='copper'?(code==='AF01'?44:Math.max(width,depth)*.82/Math.max(1,visible.length-1)):spacing;
    const space=solo?0:fraction*step;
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
      const extent=info.thickness+space*(visible.length-1);
      const sx=width*Math.cos(yaw)+depth*Math.abs(Math.sin(yaw));
      const sy=depth*Math.cos(yaw)+width*Math.abs(Math.sin(yaw));
      span=close?Math.min(12,width*.35):1.07*sx;
      height=close?Math.min(6,depth*.45):1.12*(sy*Math.sin(pitch)+extent*Math.cos(pitch));
      movingCamera=true;
      orbit.target.set(close?via[0]:center[0],close?via[1]:center[1],root.position.z);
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
      const at=new T.Vector3(info.outline[0],center[1],root.position.z+group.position.z).project(cam);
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
      chooseBoard(new URLSearchParams(location.hash.split('?')[1]).get('board'));
    },
    mount,highlight,traceMounted,annotate,
    get framing(){return movingCamera},
    frame:ratio=>Math.max(span,ratio*height),
    pause:stop
  };
}
