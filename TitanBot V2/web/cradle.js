import * as T from 'three';
import {STLLoader} from '/STLLoader.js';

import {ramp,crossPose,forkPose,heights,checkHeight,dryPass,contactAngle,forkFit} from '/cradle_motion.js';

// Clone the four stationary STEP assemblies before the
// rolling joints are created. The installed motor datum is the slider end.
export function cradleView(scene,chassis,draw,mat,look){
  const $=id=>document.getElementById(id);
  const slider=$('ahTime'),play=$('ahPlay'),station=$('ahStation');
  // Only the bench view needs the printable tools. Share each actual STL
  // between the two matching stations and both orientations.
  const geometry=new Map();
  const fork=new T.Mesh(new T.BufferGeometry(),mat('#35c9b3'));
  let usingFork=false,stuck=false,fromPreview=false;
  function setFork(enabled){
    usingFork=enabled;
    fork.visible=false;
    $('ahForkMode').hidden=$('ahSection').hidden=!enabled;
    $('ahFork').setAttribute('aria-pressed',enabled);
    slider.setAttribute('aria-label',enabled?'Centering fork progress':'Motor assembly progress');
    if(enabled&&!geometry.has('fork')){
      const pending=new STLLoader().loadAsync('/compact/AH06.stl');
      geometry.set('fork',pending);
      pending.then(g=>{fork.geometry=g;fork.userData.ready=true})
        .catch(()=>{fork.userData.failed=true})
        .finally(()=>{if(usingFork)update()});
    }
  }
  function loadHolder(holder,grade){
    if(!geometry.has(grade))geometry.set(grade,new STLLoader().loadAsync('/compact/AH05-G'+grade+'.stl'));
    geometry.get(grade).then(g=>{
      holder.geometry=g;
      holder.userData.ready=true;
      if(holder===current.holder&&current.fixture.visible&&!current.light.visible&&!sorter.open&&!holes.visible)update();
    }).catch(e=>{
      console.error(e);
      holder.userData.failed=true;
      if(holder===current.holder&&current.fixture.visible&&!current.light.visible&&!sorter.open&&!holes.visible)update();
    });
  }
  function build(tag){
    const sx=tag[0]==='F'?1:-1,hand=tag[1]==='L'?1:-1,dz=sx===hand?0:.10;
    const fixture=new T.Group(),pieces=[],tools=[];
    // Use proper rotations so handed threads stay right handed.
    if(hand===1)fixture.rotation.y=Math.PI;else fixture.rotation.x=Math.PI;
    fixture.position.set(81+81*hand*sx,0,32.5);
    scene.add(fixture);fixture.visible=false;
    // Stand the inverted roof on the bench with the driver over open air.
    const bench=new T.Mesh(new T.BoxGeometry(128,81,8),mat('#465969'));
    bench.position.set(81*sx,5*hand,36.5);fixture.add(bench);
    // Independent backlights show the two calculated outcomes through
    // the actual openings. Keep the nominal solid geometry for reference.
    const light=new T.Group();
    for(const z of [23.9,6.3]){
      const beam=new T.Mesh(new T.PlaneGeometry(5,5),new T.MeshBasicMaterial({side:T.DoubleSide}));
      beam.position.set(81*sx,3*hand,z+dz);beam.rotation.x=Math.PI/2;light.add(beam);
    }
    light.visible=false;fixture.add(light);
    chassis.traverse(source=>{
      if(!source.isMesh||![tag+'/TT_', 'AH01-'+tag, 'AH02-'+tag,'AH_'+tag+'_'].some(prefix=>source.name.startsWith(prefix)))return;
      const m=source.clone(),n=m.name;
      const bolt=/bolt(\d)$/.exec(n);
      if(bolt){
        const pivot=new T.Group(),z=Number(bolt[1])?23.9:6.3;
        pivot.position.set(81*sx,25.5*hand,z+dz);m.position.sub(pivot.position);
        pivot.add(m);fixture.add(pivot);
        const key=new T.Group();
        function section(r,y,length,color,n=32){
          const part=new T.Mesh(new T.CylinderGeometry(r,r,length,n),mat(color,y<50));
          part.position.y=y+length/2;key.add(part);return part;
        }
        section(1.96/Math.sqrt(3),0,6,'#69cec7',6).rotation.y=Math.PI/6;
        section(1.85,6,44,'#97b6cd');
        section(6,50,8,'#28323c');section(9,58,82,'#135851',12);
        section(8.8,140,10,'#67d6c8');
        const stripe=new T.Mesh(new T.BoxGeometry(1.5,70,1),mat('#67d6c8'));
        stripe.position.set(0,99,8.6);key.add(stripe);
        if(hand<0)key.rotation.x=Math.PI;
        pivot.add(key);
        tools[Number(bolt[1])]={pivot,key};
      }else{
        pieces.push(m);
        fixture.add(m);
      }
    });
    if(!tools[0]||!tools[1]||!pieces.some(p=>p.name.includes('/TT_housing')))throw Error('Incomplete station '+tag);
    const holder=new T.Mesh(new T.BufferGeometry(),mat('#35c9b3'));
    holder.visible=false;
    fixture.add(holder);
    return {fixture,light,tools,pieces,hand,sx,holder,bench,grade:dz?6:2};
  }
  const stations=Object.fromEntries(['FL','FR','RL','RR'].map(tag=>[tag,build(tag)]));
  let current=stations.FL;
  let {fixture,light,tools,pieces,hand}=current;
  const readings=['ahLowReading','ahHighReading','ahUncertainty'].map($);
  // Project labels onto features of the empty print. The viewer looks
  // down on the bench with the hex recesses away from the operator.
  const sorter=$('ahIdentify'),marks=new T.Group();
  scene.add(marks);
  marks.visible=false;
  const holes=new T.Group();
  scene.add(holes);holes.visible=false;
  function leader(text,color,group=marks){
    const canvas=document.createElement('canvas');
    canvas.width=512;canvas.height=112;
    const ctx=canvas.getContext('2d');
    ctx.fillStyle='#10212c';ctx.roundRect(0,0,512,112,22);ctx.fill();
    ctx.fillStyle=color;ctx.font='bold 60px sans-serif';ctx.textAlign='center';
    ctx.fillText(text,256,77);
    const map=new T.CanvasTexture(canvas);map.colorSpace=T.SRGBColorSpace;
    const label=new T.Sprite(new T.SpriteMaterial({map,depthTest:false,depthWrite:false}));
    label.scale.set(25,5.47,1);label.renderOrder=12;
    const dot=new T.Mesh(group===holes?new T.TorusGeometry(1.8,.2,8,40):new T.SphereGeometry(.94),new T.MeshBasicMaterial({color,depthTest:false}));
    if(group===holes)dot.rotation.x=Math.PI/2;
    const line=new T.Line(new T.BufferGeometry(),new T.LineBasicMaterial({color,depthTest:false}));
    dot.renderOrder=line.renderOrder=11;
    group.add(label,line,dot);
    return (x,y,z,u,v,w=15)=>{
      dot.position.set(81+x,25.5+y,z);
      label.position.set(81+u,25.5+v,w);
      line.geometry.setFromPoints([dot.position,label.position]);
      line.geometry.computeBoundingSphere();
    };
  }
  const endLabel=leader('Overhang','#80f6dc'),slotLabel=leader('Slot','#ffbc70');
  const roofLabel=leader('1 · Roof','#80f6dc',holes),footLabel=leader('2 · Foot','#80f6dc',holes);
  const tabLabel=leader('Tab · free','#ffbc70',holes);
  function showHoles(){
    stop();slider.value=0;update();
    for(const p of pieces){
      p.visible=p.name.includes('/TT_');
      if(p.visible)p.position.z=current.grade===2?6.2:6.1;
    }
    // Bare motor on the bench, viewed toward the screw heads. The third
    // Ø3 hole passes through only 2.8 mm of the ear beyond the shaft.
    const sign=current.sx*hand;
    roofLabel(0,9.3,2.4,-23*sign,10,-5);
    footLabel(0,9.3,20,-23*sign,10,32);
    tabLabel(34.6*sign,1.4,11.2,33*sign,10,32);
    holes.visible=true;
    look('holes');
    $('ahStep').textContent='Choose the two full-width holes';
    $('ahHelp').textContent='Use the pair between the shaft and the metal motor can. They pass through 18.6 mm of case. The third hole goes through a 2.8 mm tab and stays empty.';
    $('ahGrade').textContent='Choose Show key to fit the gearbox. Both screw tips must pass freely before starting either nut.';
    $('afHint').textContent='Adafruit 3777   ·   Driver side   ·   Cradle removed';
    slider.setAttribute('aria-valuetext','Bare motor');
    draw();
  }
  function showLoose(){
    setFork(false);stop();slider.value=0;update();
    for(const p of pieces)if(p.name.includes('/TT_'))p.visible=false;
    const sign=current.sx*hand;
    current.bench.material=mat('#152632');
    endLabel(sign*21,0,6.2,sign*32,hand*19);
    slotLabel(sign*9.35,-hand*10.5,28.3,sign*18,-hand*24);
    marks.visible=true;
    look('sort');
    $('ahStep').textContent='Match the bare print';
    $('ahHelp').textContent='Compare both features with your part. Close this check to return to the gearbox.';
    $('afHint').textContent='Roof down   ·   Screw heads toward you';
    draw();
  }
  sorter.ontoggle=()=>{
    if(!fixture.visible)return;
    if(sorter.open)showLoose();
    else if(marks.visible){look(false);update()}
  };
  const tongue=$('ahTongue'),slot=$('ahSlot'),match=$('ahMatch');
  function identify(){
    // Viewed from the screw heads, with the closed roof on the bench.
    const candidate=Object.entries(stations).find(([,s])=>
      (s.sx*s.hand>0?'left':'right')===tongue.value&&
      (s.hand>0?'far':'near')===slot.value);
    const wrong=candidate&&candidate[0]!==station.value;
    match.classList.toggle('wrong',!!wrong);
    match.textContent=!candidate?'Check both features on the same part.':wrong?
      'Stop · This shape fits '+candidate[0]+'. Check the tray and orientation before inserting the motor.':
      station.value+' shape matches. Verify the grade separately, then seat the round boss in the slot.';
  }
  slot.onchange=tongue.onchange=identify;
  function facing(){
    $('ahFacing').textContent=usingFork?
      'Roof down. View from the '+(hand>0?'nut':'screw head')+' side. Shaft on your '+(current.sx>0?'right.':'left.') :
      'Roof down, heads toward you. Shaft on your '+(current.sx*hand>0?'left':'right')+
      '. Boss on the '+(hand>0?'far side by the nuts.':'near side by the heads.');
  }
  function gauge(){
    identify();
    facing();
    const [low,high]=heights(current.grade);
    $('ahLowTarget').textContent=low.toFixed(3)+' mm';
    $('ahHighTarget').textContent=high.toFixed(3)+' mm';
    $('ahAdvice').textContent=checkHeight(current.grade,...readings.map(el=>el.valueAsNumber));
  }
  for(const input of readings)input.oninput=gauge;
  gauge();
  const guide=[
    [0,'01   ·   Find the key','Rest the roof near the bench edge with screw heads facing out. Align the round motor boss with the flared slot.'],
    [4,'02   ·   Seat the gearbox','Lower the gearbox onto the flat seat. Sight both holes. If the case rocks or the boss catches, lift it out and reseat it.'],
    [22,'03   ·   Check both screws','Leave the nuts out. Slide the screw nearest the roof through by hand, then the second. Both tips should emerge freely. If either binds, stop and reseat.'],
    [36,'04   ·   Keep both holes aligned','Pull each screw back 4 mm. Keep both shanks through the motor. Check the tips have cleared the nut pockets.'],
    [43,'05   ·   Pilot low','Set the nut on the short pin, one flat down. Slide the holder on the bench. Center the flats and start one easy turn.'],
    [52,'05   ·   Withdraw the pilot','Slide the holder straight back. Keep the first screw loose. Flip the empty tool upside down.'],
    [54,'06   ·   Pilot high','Load the other nut and start one easy turn. If it catches, stop and check both holes again.'],
    [63,'06   ·   Remove the holder','Withdraw the tool. Check both nuts are seated squarely before turning either screw again.'],
    [65,'07   ·   Seat the heads','Both threads have started. Seat the heads gently by hand. Verify that the case stays square and the shaft still turns freely.'],
    [89,'08   ·   Load the feet','Slide four M3 nuts into the feet one at a time. Cover the openings with removable tape to prevent dropped nuts.'],
    [96,'09   ·   Check the shim','Center the matched shim. Next, lower the keel and start all four M3 screws from underneath. Remove the tape. Fit the disk and wheel last.']
  ];
  // Graph the clearance on the adverse side of the screw. A tilted cylinder
  // projects a slightly larger radius at every station. The assembly stays
  // nominal in the sight view, while the plot magnifies sub-mm errors.
  const fit=$('ahFit');
  function dryFit(){
    const offset=Number($('ahOffset').value)/100,spacing=Number($('ahPitch').value)/100,tilt=Number($('ahTilt').value)/10;
    const slip=Number($('ahSlip').value)/100;
    const shift=Number($('ahShift').value)/100;
    $('ahShiftVal').value=shift.toFixed(2)+' mm';
    $('ahSlipVal').value=slip.toFixed(2)+' mm';
    $('ahOffsetVal').value=offset.toFixed(2)+' mm';
    $('ahPitchVal').value=spacing.toFixed(2)+' mm';
    $('ahTiltVal').value=tilt.toFixed(1)+'°';
    const angle=contactAngle(offset,spacing,slip,shift);
    $('ahAngle').textContent=angle?'Ø2.50 · Contact at ≈ '+angle.toFixed(3)+'°':'Ø2.50 · Binds even at 0°';
    const [roof,foot]=dryPass(offset,spacing,tilt,slip,shift);
    [roof,foot].forEach((result,i)=>light.children[i].material.color.set(result.clear?0x85ffea:0xff7056));
    const worst=foot.minimum<roof.minimum?foot:roof;
    const {gap,r:radius,cheek,minimum,clear,limit}=worst;
    const who=Math.abs(roof.minimum-foot.minimum)<1e-9?'Both':worst===roof?'Roof':'Foot';
    const scale=Math.min(160,40/Math.max(.25,-minimum));
    const X=x=>30+9.2*x,Y=g=>59-scale*g;
    const ink='#aac0cf',good='#74e6cf',bad='#ff988b';
    const svg=[];
    const line=(a,b,c,d,color,width=1)=>svg.push(
      `<line x1="${a}" y1="${b}" x2="${c}" y2="${d}" stroke="${color}" stroke-width="${width}"/>`);
    const label=(x,y,s,color=ink)=>svg.push(
      `<text x="${x}" y="${y}" font-size="10" fill="${color}" text-anchor="middle">${s}</text>`);
    for(const v of [.2,0,-.2]){
      label(13,Y(v)+3,v.toFixed(1));line(30,Y(v),X(27),Y(v),v?'#375063':bad);
    }
    for(const [name,result] of [['Roof',roof],['Foot',foot]]){
      const badge=$('ah'+name+'Gap');
      badge.value=name+' '+result.minimum.toFixed(3)+' mm';
      badge.style.color=result.clear?good:bad;
    }
    for(const [a,b,r,title] of [[0,5.2,cheek,'Near'],[5.35,23.95,radius,'Gearbox'],[24.1,27,cheek,'Far']]){
      const g=gap(r,b),p=gap(r,a);
      label((X(a)+X(b))/2,12,title);
      line(X(b),16,X(b),100,'#375063');
      if(p>0&&g<0){
        const z=X(a+(b-a)*p/(p-g));
        line(X(a),Y(p),z,Y(0),good,3);line(z,Y(0),X(b),Y(g),bad,3);
      }else line(X(a),Y(p),X(b),Y(g),g>0?good:bad,3);
    }
    label(150,117,who+' · Radial clearance (mm) along insertion →');
    $('ahPlot').innerHTML=svg.join('');
    const v=$('ahVerdict');
    v.textContent=clear?'Clear · Pass both by hand':('Stop · '+who+' at '+limit);
    v.style.color=clear?good:bad;
    const reseat=shift>0&&dryPass(offset,spacing,tilt,slip,0).every(p=>p.clear);
    $('ahReseat').disabled=!shift;
    $('ahHelp').textContent=shift>0&&clear
      ?'The case can move in the slot. The graph assumes the screw and motor move in opposite directions. Sight both holes and slide both screws freely before adding nuts.'
      :reseat
      ?'The screw clears both printed walls. Withdraw both screws. Keep the roof flat, center the boss in its slot and sight both holes. Reseat gearbox keeps the same screw errors.'
      :clear
      ?'Roof is the lower hole. Lights show calculated fit on nominal geometry. Spacing error is cradle minus motor. Positive roof offset points toward the feet.'
      :limit==='motor bore'
        ?'Withdraw both screws. Check the boss and seat, then try again by hand. If the second still catches, check the hole spacing.'
        :'Back out and center the screw in the near wall. Support the head and sight straight through both walls. Leave the driver off until both screws pass by hand.';
    draw();
  }
  const widths=['ahSlotWidth','ahBladeWidth','ahWidthError'].map($);
  function bladeFit(){
    const result=forkFit(...widths.map(el=>el.valueAsNumber)),out=$('ahBladeFit');
    if(!result){out.textContent='Enter all three measurements.';return}
    if(result.stop){out.textContent='Stop. The slot may bind the fork or the boss. Check the cured print.';return}
    out.textContent='Possible offset up to '+(Math.ceil(result.play*1000-1e-9)/1000).toFixed(3)+' mm. '+
      (result.angle?'First screw contact at roughly '+result.angle.toFixed(3)+'° of tilt.':
        'Either screw can bind even when straight. Sight both holes by hand.');
  }
  for(const el of widths)el.oninput=bladeFit;
  bladeFit();
  const controls=[$('ahOffset'),$('ahPitch'),$('ahTilt'),$('ahSlip'),$('ahShift')];
  for(const el of controls)el.oninput=dryFit;
  function setFit(...values){controls.forEach((el,i)=>el.value=values[i]??0);dryFit()}
  $('ahPlaySlot').onclick=()=>setFit(0,0,0,6,20);
  $('ahReseat').onclick=()=>{$('ahShift').value=0;dryFit()};
  $('ahMiss').onclick=()=>setFit(0,0,2,8);
  $('ahCatch').onclick=()=>setFit(20,0,2);
  $('ahSecond').onclick=()=>setFit(10,15,1);
  $('ahClear').onclick=()=>setFit(0,0,0);
  function showFork(t,{lift,shift}){
    const {sx,grade}=current;
    if(fork.parent!==fixture)fixture.add(fork);
    fork.position.set(71.65*sx,25.5*hand-10.45,(grade===2?15.1:15.2)-4/Math.sqrt(3)-lift);
    fork.visible=!!fork.userData.ready;
    $('ahLoose').setAttribute('aria-pressed',!stuck);
    $('ahJammed').setAttribute('aria-pressed',stuck);
    $('ahPin').setAttribute('cx',shift);
    $('ahNose').setAttribute('transform','translate(0 '+(-4/Math.sqrt(3)-lift)+')');
    $('ahDrift').value=shift.toFixed(3)+' mm off';
    const [title,detail]=t<25?
      ['Lower the fork','Disconnect power. With the roof flat, lower the V into the flared slot. Leave both screws out.']:
      stuck?['Stop at first contact','The case cannot slide. Withdraw the fork. Clear the slot and check the roof seat. Never wedge the tool or force either screw.']:
      t<42?['Center the boss','Steady the case and slide it gently until both faces touch. Stop if it sticks. The animation assumes free sliding.']:
      t<82?['Check both screws','Keep the tool square. Slide the screw nearest the roof through by hand, then the other. Stop if either catches.']:
      ['Lift the fork out','Leave both screws through the motor. Remove the fork before fitting nuts. Choose Clear nut seats to continue.'];
    $('ahStep').textContent=title;
    slider.setAttribute('aria-valuetext',title);
    $('ahHelp').textContent=detail;
    $('afHint').textContent=stuck&&t>=25?'Stop   ·   Boss stuck against one edge':
      'AH06   ·   View from the '+(hand>0?'nut':'screw head')+' side';
    $('ahGrade').textContent=fork.visible?
      'One removable fork fits all four corners. Test fork play checks a 0.10 mm residual shift with the same 0.06 mm entry miss as At slot edge.':
      fork.userData.failed?'Fork STL unavailable. Use the guide in the kit.':'Loading AH06…';
  }
  let frame;
  function update(){
    fit.hidden=true;light.visible=false;marks.visible=false;holes.visible=false;
    facing();
    current.bench.material=mat('#465969');
    const progress=Number(slider.value);
    const locator=usingFork?forkPose(progress,stuck):null;
    const t=locator?.assembly??progress;
    const [,title,help]=guide.findLast(([at])=>at<=t);
    $('ahStep').textContent=title;$('ahHelp').textContent=help;
    slider.setAttribute('aria-valuetext',title);
    const poses=[crossPose(t,0),crossPose(t,1)];
    const {holder,grade,sx}=current;
    const j=poses.findIndex(p=>p.holder);
    holder.visible=j>=0&&!!holder.userData.ready;
    $('ahGrade').textContent='G'+grade+'   ·   '+grade+' holes in the grip. Stop after one turn and withdraw the pilot.';
    if(j>=0){
      $('ahGrade').textContent='G'+grade+'   ·   '+grade+' holes. Bare pilot top '+heights(grade)[1-j].toFixed(3)+' ±0.020 mm. Withdraw after one turn.';
      if(!holder.visible)$('ahGrade').textContent=holder.userData.failed?'Tool unavailable. See the A4 sheet.':'Loading printed holder…';
      // STL axes: nose to handle +Y, bench normal +Z. Flip without
      // reflecting the tool. Both soles stay on the same plane as AH01.
      holder.rotation.set(Math.PI,j?0:Math.PI,hand<0?Math.PI:0,'XZY');
      holder.position.set(sx*81,hand*(25.5-14.35-poses[j].holderTravel),32.5-(j?0:grade===2?34.93:34.73));
    }
    const gap=pose=>pose.visible?pose.headGap.toFixed(2):'–';
    $('afHint').textContent=t>=22&&t<89
      ? 'Under head (mm)   ·   Roof '+gap(poses[1])+'   ·   Foot '+gap(poses[0])
      : 'Drag to orbit   ·   Scroll to zoom   ·   Right-drag to pan';
    for(const p of pieces){
      const n=p.name;
      if(n.startsWith('AH01-'))p.visible=true;
      if(n.includes('/TT_')){
        p.visible=true;p.position.z=-27*(1-ramp(t,3,21));
        p.position.x=locator?-locator.shift:0;
      }
      if(n.startsWith('AH02')){
        p.visible=t>=96;p.position.z=-11*(1-ramp(t,96,100));
      }
      if(n.includes('_base')){
        const j=Number(n.at(-1)),start=89+j*1.75;
        p.visible=t>=start;
        p.position.y=(j%2?1:-1)*11*(1-ramp(t,start,start+1.75));
      }
      if(n.includes('_nut')){
        const pose=poses[Number(n.at(-1))];
        p.visible=pose.nutVisible;p.position.y=-hand*pose.nutTravel;
      }
    }
    tools.forEach(({pivot,key},j)=>{
      const pose=poses[j];
      pivot.visible=pose.visible;
      pivot.position.y=hand*(25.5+pose.headGap);
      pivot.rotation.y=hand*2*Math.PI*pose.turns;
      key.visible=pose.tool;
      key.position.y=hand*(16.1+8*pose.lift);
    });
    if(locator)showFork(progress,locator);
    draw();
  }
  function stop(){cancelAnimationFrame(frame);frame=null;play.textContent=usingFork?'Play alignment':'Play assembly'}
  function animate(){
    if(frame){stop();return}
    const end=usingFork&&stuck?25:100;
    if(Number(slider.value)>=end||(usingFork&&fromPreview))slider.value=0;
    fromPreview=false;
    if(Number(slider.value)===0||light.visible)look(usingFork?'fork':false);
    play.textContent='Pause';
    const speed=usingFork?110:210;
    const start=performance.now()-Number(slider.value)*speed;
    function tick(now){
      slider.value=Math.min(end,(now-start)/speed);
      update();
      if(Number(slider.value)<end)frame=requestAnimationFrame(tick);else stop();
    }
    frame=requestAnimationFrame(tick);
  }
  station.onchange=()=>{
    stop();fixture.visible=false;light.visible=false;
    current=stations[station.value];
    for(const input of readings)input.value='';
    widths[0].value='';bladeFit();
    for(const el of controls)el.value=0;
    ({fixture,light,tools,pieces,hand}=current);
    tongue.value=slot.value='';
    gauge();
    if(!current.holder.userData.ready)loadHolder(current.holder,current.grade);
    fixture.visible=true;
    if(sorter.open){showLoose();return}
    if(holes.visible){showHoles();return}
    look(usingFork?'fork':false);update();
  };
  // The controls stack below the model on phones. Return the requested
  // inspection to view without moving the page during a slider drag.
  $('ahPanel').querySelector('.afActions').addEventListener('click',e=>{
    if(e.target.closest('button')&&matchMedia('(max-width:860px)').matches)
      $('afView').scrollIntoView({block:'nearest'});
  });
  $('ahPanel').querySelector('.afActions').addEventListener('click',e=>{
    if(usingFork&&e.target.closest('button:not(#ahPlay):not(#ahFork)'))setFork(false);
    if(sorter.open){sorter.open=false;look(false);update()}
  },true);
  play.onclick=animate;
  slider.oninput=()=>{fromPreview=false;stop();if(light.visible||sorter.open||holes.visible)look(false);sorter.open=false;update()};
  function previewFork(jam){
    setFork(true);stop();fromPreview=true;stuck=jam;slider.value=jam?25:42;look('fork');update();
  }
  $('ahFork').onclick=()=>{
    if(usingFork){setFork(false);stop();slider.value=21;look(false);update()}
    else previewFork(false);
  };
  $('ahLoose').onclick=()=>previewFork(false);
  $('ahJammed').onclick=()=>previewFork(true);
  $('ahLimit').onclick=()=>{$('ahSight').click();setFit(0,0,0,6,10)};
  $('ahMap').onclick=showHoles;
  $('ahKey').onclick=()=>{stop();slider.value=0;look(hand>0);update()};
  $('ahSight').onclick=()=>{
    stop();slider.value=21;look('bores');update();light.visible=true;fit.hidden=false;dryFit();draw();
    $('ahStep').textContent='02   ·   Sight the holes';
  };
  $('ahPass').onclick=()=>{stop();slider.value=35.5;look('nuts');update()};
  $('ahPark').onclick=()=>{stop();slider.value=42.5;look('nuts');update()};
  $('ahLow').onclick=()=>{stop();slider.value=45;look('holder');update()};
  $('ahHigh').onclick=()=>{stop();slider.value=56;look('holder');update()};
  $('ahHandle').onclick=()=>{stop();slider.value=68;look('tool');update()};
  return active=>{holes.visible=false;setFork(false);stop();light.visible=false;fit.hidden=true;marks.visible=false;sorter.open=false;fixture.visible=active;$('ahPanel').hidden=!active;if(active){
    if(!current.holder.userData.ready)loadHolder(current.holder,current.grade);
    update();
  }};
}
