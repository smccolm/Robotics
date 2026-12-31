// Board coordinates in mm. All frames share the installed meshes with Wiring.
// Hold AA01 still and raise the deck to meet it so the clamp stays in focus.
import * as T from 'three';
const $=key=>document.getElementById('ba'+key);

export function entryView(scene,parts,leads,mat,report,tools,draw,focus){
  const assembly=new T.Group(),board=new T.Group(),deck=new T.Group(),form=new T.Group();
  scene.add(assembly,form);
  assembly.add(board,deck);
  assembly.visible=form.visible=false;
  const installed=new Map(parts.map(m=>[m.name,m]));
  function copy(parent,m,material=m.material){
    const mesh=m.isGroup?m.clone():new T.Mesh(m.geometry,material);
    mesh.name=m.name;
    parent.add(mesh);
    return mesh;
  }
  function tool(parent,key,color,metal=true){
    const {v,t}=tools[key],g=new T.BufferGeometry();
    g.setAttribute('position',new T.Float32BufferAttribute(v.flat(),3));
    g.setIndex(t);g.computeVertexNormals();
    const m=new T.Mesh(g,mat(color,metal));
    parent.add(m);
    return m;
  }
  for(const m of parts){
    if(m.name.startsWith('Servo/')&&!m.name.includes('J3_screw_'))copy(board,m);
    if(m.name==='AF01')deck.add(m.clone());
    else if(/^(AWR_|AWL_|Pin_ENCF|ROE)/.test(m.name))copy(deck,m);
  }
  const housing=board.getObjectByName('Servo/AA01_J3_1');
  const pin=board.getObjectByName('Servo/AA01_contact_J4.2_1'),normal=pin.material;
  const bridge=copy(deck,installed.get('Base/Tool_bridge_1'),
    new T.MeshStandardMaterial({color:'#92bada',transparent:true,opacity:.46,depthWrite:false,side:T.DoubleSide}));
  tool(form,'BA04','#eda94f',false);
  const copper='#e9c38b';
  const pair=[1,2].map(i=>{
    const id='AA2.'+i;
    const [wire,w]=leads.find(([,w])=>w.name===id);
    const y=w.points[0][1];
    const lead=new T.Group(),pivot=new T.Group();
    assembly.add(lead,pivot);
    pivot.position.set(52.12,y,0);
    const screw=copy(pivot,installed.get('Servo/AA01_J3_screw_'+i+'_1'));
    screw.position.x=-pivot.position.x;screw.position.y=-y;
    const sleeve=board.getObjectByName('Servo/BA_sleeve_'+i);
    copy(lead,wire);
    const leg=tool(lead,'leg'+i,copper);
    const joint=copy(lead,installed.get('AZ_'+id+'_A'));
    const core=Array.from({length:7},(_,k)=>tool(lead,'core'+i+'_'+k,copper));
    if(i===1){
      const sample=new T.Group();
      form.add(sample);
      sample.rotation.x=-Math.PI/2;
      sample.position.set(-34,-41,2.5+w.r+y);
      for(const m of [wire,core[0],leg])copy(sample,m);
    }
    return {sleeve,lead,leg,joint,core,pivot};
  });
  const driver=new T.Group();
  assembly.add(driver);
  for(const name of ['tip','shank','hex','adapter','handle']){
    const m=tool(driver,name,name==='handle'?'#326688':'#a4b3c4',name!=='handle');
    m.position.x=-pair[0].pivot.position.x;
  }
  const step=$('Step'),modes=[...document.querySelectorAll('[data-ba]')];
  let mode='pair',anim=0,shell=false;
  function update(){
    const frame=report.positions[+step.value];
    const t=frame.t,blocked=mode==='block',gauge=mode==='form';
    const which=t<47?0:1;
    const p=frame.wires[which];
    const stage=t<22?'Feed both leads':t<28?'Engage VS':t<41?'Tighten VS':t<45?'Withdraw bit':t<49?'Move to GND':
      t<53?'Engage GND':t<66?'Tighten GND':t<72?'Withdraw bit':t<78?'Align tails':
      t<94?'Seat board':t<97?'Check fit':'Solder tails';
    $('Stage').textContent=stage;
    form.visible=gauge;assembly.visible=!gauge;
    bridge.visible=blocked;
    pin.material=blocked?mat('#ff4235'):normal;
    deck.visible=blocked||t>=72;
    deck.position.z=blocked?-report.seat.approach_mm:frame.deck;
    housing.visible=shell||blocked;
    for(const [i,a] of pair.entries()){
      const q=frame.wires[i];
      a.pivot.rotation.z=T.MathUtils.degToRad(q.turn);
      a.sleeve.position.z=-q.gap;
      a.lead.position.set(q.dx,0,q.dz);
      a.core.forEach((m,j)=>m.visible=j===Math.round(q.crush*6));
      a.joint.visible=frame.solder;
      a.leg.visible=!frame.solder;
    }
    driver.visible=p.driver||!!frame.transfer;
    driver.position.copy(pair[which].pivot.position);
    driver.position.z=frame.transfer?9:p.lift;
    if(frame.transfer)driver.position.y=frame.transfer.y;
    driver.rotation.z=T.MathUtils.degToRad(frame.transfer?.turn??p.turn);
    $('Values').classList.toggle('warning',blocked);
    if(gauge){
      $('Values').textContent='BA04   /   10 mm scale · Ø '+report.gauge.go_mm.toFixed(2)+' mm holes · 3.50 mm pitch';
      $('Advice').textContent='Match each bend to the channel. Short marks locate bare ends, long marks locate insulation. Lift out. After clamping, try both bare tails together in the two holes. Check again on the actual deck.';
    }else if(blocked){
      $('Values').textContent='Collision   /   '+report.seat.overlap_mm3.toFixed(4)+' mm³ at 12 mm lift';
      $('Advice').textContent='J4.2 (red) contacts the underside of the transparent bridge at '+report.seat.blocked_at_mm.toFixed(2)+' mm lift. Fit the servo board before this bridge. The overlap shown is the rejected path.';
    }else if(t<22){
      $('Values').textContent='AA2.1 VS   /   AA2.2 GND   ·   '+(-p.dx).toFixed(2)+' mm to go';
      $('Advice').textContent='Strip 5 mm at J3. Keep the insulation outside the clamp. Both bends leave 6.50 mm inside radius. Use Gauge to check the profile.';
    }else if(frame.transfer){
      $('Values').textContent='Tool clear   /   '+report.seat.tool_above_mm.toFixed(2)+' mm above loose board';
      $('Advice').textContent='Lift the bit clear of the housing. Align with the second screw before lowering it.';
    }else if(t<72){
      $('Values').textContent=(which?'J3.2   GND':'J3.1   VS')+'   ·   '+Math.abs(p.turn/360).toFixed(2)+' turns   ·   '+p.gap.toFixed(3)+' mm travel left';
      $('Advice').textContent='Support the two-pole housing while tightening. The model uses 1¼ turns for illustration. Set torque from the terminal specification, 0.22–0.25 N·m.';
    }else{
      $('Values').textContent='Deck   /   '+(-frame.deck).toFixed(2)+' mm to seat   ·   0.17 mm radial gap';
      $('Advice').textContent='Guide both tails straight into the deck. Stop if either binds. Verify the seat and polarity before soldering. Try Bridge first to see where access closes.';
    }
    draw();
  }
  function stop(){
    cancelAnimationFrame(anim);anim=0;$('Play').textContent='Play';
  }
  function select(k){
    stop();mode=k;
    const gauge=k==='form',blocked=k==='block';
    $('Controls').hidden=gauge||blocked;
    if(blocked)step.value=740;
    for(const b of modes)b.setAttribute('aria-pressed',String(b.dataset.ba===k));
    if(gauge)focus([16,-30,128],[12,14,2],55);
    else if(blocked)focus([16,-128,84],[70,-22,64],42);
    else if(k==='jaw')focus([32,-98,88],[50,-1,64],22);
    else focus([-16,-136,88],[46,0,56],49);
    update();
  }
  for(const b of modes)b.onclick=()=>select(b.dataset.ba);
  for(const b of document.querySelectorAll('[data-pose]'))b.onclick=()=>{
    stop();step.value=b.dataset.pose;
    if(+step.value>=720&&mode==='jaw')select('pair');
    else update();
  };
  step.oninput=()=>{stop();update()};
  $('Shell').onclick=()=>{
    shell=!shell;
    $('Shell').setAttribute('aria-pressed',String(shell));
    $('Shell').textContent=shell?'Hide housing':'Show housing';update();
  };
  $('Play').onclick=()=>{
    if(anim){stop();return}
    if(+step.value===1000)step.value=0;
    $('Play').textContent='Pause';
    const epoch=performance.now()-18*Number(step.value);
    function tick(now){
      if(document.getElementById('compact').hidden){stop();return}
      step.value=Math.round((now-epoch)/18);
      if(mode==='jaw'&&+step.value>=720){
        mode='pair';focus([-16,-136,88],[46,0,56],49);
        for(const b of modes)b.setAttribute('aria-pressed',String(b.dataset.ba===mode));
      }
      update();
      if(+step.value<1000)anim=requestAnimationFrame(tick);
      else stop();
    }
    anim=requestAnimationFrame(tick);
  };
  return active=>{
    $('Panel').hidden=!active;
    stop();
    if(!active){form.visible=assembly.visible=false;return}
    step.value=345;
    shell=false;$('Shell').setAttribute('aria-pressed','false');$('Shell').textContent='Show housing';
    select('pair');
  };
}
