import * as T from 'three';
import {STLLoader} from '/STLLoader.js';

import {ramp,crossPose,heights,checkHeight} from '/cradle_motion.js';

// Clone the four stationary STEP assemblies before the
// rolling joints are created. The installed motor datum is the slider end.
export function cradleView(scene,chassis,draw,mat,look){
  const $=id=>document.getElementById(id);
  const slider=$('ahTime'),play=$('ahPlay'),station=$('ahStation');
  // Only the bench view needs the printable tools. Share each actual STL
  // between the two matching stations and both orientations.
  const geometry=new Map();
  function loadHolder(holder,grade){
    if(!geometry.has(grade))geometry.set(grade,new STLLoader().loadAsync('/compact/AH05-G'+grade+'.stl'));
    geometry.get(grade).then(g=>{
      holder.geometry=g;
      holder.userData.ready=true;
      if(holder===current.holder&&current.fixture.visible&&!current.light.visible)update();
    }).catch(e=>{
      console.error(e);
      holder.userData.failed=true;
      if(holder===current.holder&&current.fixture.visible&&!current.light.visible)update();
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
    // One inspection light behind the inboard cheek. It only shows through
    // real openings in the three stacked parts. No marks on the front face.
    const light=new T.Mesh(new T.PlaneGeometry(7,22.6),new T.MeshBasicMaterial({color:0x85ffea,side:T.DoubleSide}));
    light.position.set(81*sx,3*hand,15.1+dz);light.rotation.x=Math.PI/2;light.visible=false;fixture.add(light);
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
    return {fixture,light,tools,pieces,hand,sx,holder,grade:dz?6:2};
  }
  const stations=Object.fromEntries(['FL','FR','RL','RR'].map(tag=>[tag,build(tag)]));
  let current=stations.FL;
  let {fixture,light,tools,pieces,hand}=current;
  const readings=['ahLowReading','ahHighReading','ahUncertainty'].map($);
  function gauge(){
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
    const offset=Number($('ahOffset').value)/100,tilt=Number($('ahTilt').value)/10;
    $('ahOffsetVal').value=offset.toFixed(2)+' mm';
    $('ahTiltVal').value=tilt.toFixed(1)+'°';
    const theta=tilt*Math.PI/180;
    const gap=(r,x)=>r-1.25*(1/Math.cos(theta)-1)-x*Math.tan(theta);
    const X=x=>30+9.2*x,Y=g=>59-160*g;
    const ink='#aac0cf',good='#74e6cf',bad='#ff988b';
    const svg=[];
    const line=(a,b,c,d,color,width=1)=>svg.push(
      `<line x1="${a}" y1="${b}" x2="${c}" y2="${d}" stroke="${color}" stroke-width="${width}"/>`);
    const label=(x,y,s,color=ink)=>svg.push(
      `<text x="${x}" y="${y}" font-size="10" fill="${color}" text-anchor="middle">${s}</text>`);
    for(const v of [.2,0,-.2]){
      label(13,Y(v)+3,v.toFixed(1));line(30,Y(v),X(27),Y(v),v?'#375063':bad);
    }
    let minimum=Infinity,limiting;
    for(const [a,b,r,title,place] of [[0,5.2,.15,'Near','near wall'],[5.35,23.95,.25-offset,'Gearbox','motor bore'],[24.1,27,.15,'Far','far wall']]){
      const g=gap(r,b),p=gap(r,a);
      if(g<minimum){minimum=g;limiting=place}
      label((X(a)+X(b))/2,12,title);
      line(X(b),16,X(b),100,'#375063');
      if(p>0&&g<0){
        const z=X(a+(b-a)*p/(p-g));
        line(X(a),Y(p),z,Y(0),good,3);line(z,Y(0),X(b),Y(g),bad,3);
      }else line(X(a),Y(p),X(b),Y(g),g>0?good:bad,3);
    }
    label(150,117,'Radial clearance (mm) along insertion →');
    $('ahPlot').innerHTML=svg.join('');
    const v=$('ahVerdict');
    v.textContent=(minimum>0?'Clear':'Stop')+' · '+minimum.toFixed(3)+' mm at '+limiting;
    v.style.color=minimum>0?good:bad;
  }
  $('ahOffset').oninput=$('ahTilt').oninput=dryFit;
  $('ahCatch').onclick=()=>{$('ahOffset').value=20;$('ahTilt').value=2;dryFit()};
  $('ahClear').onclick=()=>{$('ahOffset').value=$('ahTilt').value=0;dryFit()};
  let frame;
  function update(){
    fit.hidden=true;light.visible=false;
    const t=Number(slider.value);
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
      if(n.includes('/TT_'))p.position.z=-27*(1-ramp(t,3,21));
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
    draw();
  }
  function stop(){cancelAnimationFrame(frame);frame=null;play.textContent='Play assembly'}
  function animate(){
    if(frame){stop();return}
    if(Number(slider.value)>=100)slider.value=0;
    if(Number(slider.value)===0||light.visible)look(false);
    play.textContent='Pause';
    const start=performance.now()-Number(slider.value)*210;
    function tick(now){
      slider.value=Math.min(100,(now-start)/210);
      update();
      if(Number(slider.value)<100)frame=requestAnimationFrame(tick);else stop();
    }
    frame=requestAnimationFrame(tick);
  }
  station.onchange=()=>{
    stop();fixture.visible=false;light.visible=false;
    current=stations[station.value];
    for(const input of readings)input.value='';
    gauge();
    ({fixture,light,tools,pieces,hand}=current);
    if(!current.holder.userData.ready)loadHolder(current.holder,current.grade);
    fixture.visible=true;
    look(false);update();
  };
  // The controls stack below the model on phones. Return the requested
  // inspection to view without moving the page during a slider drag.
  $('ahPanel').querySelector('.afActions').addEventListener('click',e=>{
    if(e.target.closest('button')&&matchMedia('(max-width:860px)').matches)
      $('afView').scrollIntoView({block:'nearest'});
  });
  play.onclick=animate;
  slider.oninput=()=>{stop();if(light.visible)look(false);update()};
  $('ahKey').onclick=()=>{stop();slider.value=0;look(hand>0);update()};
  $('ahSight').onclick=()=>{
    stop();slider.value=21;look('bores');update();light.visible=true;fit.hidden=false;dryFit();draw();
    $('ahStep').textContent='02   ·   Sight the holes';
    $('ahHelp').textContent='Backlight shows nominal holes. Test the effect of tilt in the plot. Pass both screws by hand before fitting nuts. Keep them in place if both slide freely.';
  };
  $('ahPass').onclick=()=>{stop();slider.value=35.5;look('nuts');update()};
  $('ahPark').onclick=()=>{stop();slider.value=42.5;look('nuts');update()};
  $('ahLow').onclick=()=>{stop();slider.value=45;look('holder');update()};
  $('ahHigh').onclick=()=>{stop();slider.value=56;look('holder');update()};
  $('ahHandle').onclick=()=>{stop();slider.value=68;look('tool');update()};
  return active=>{stop();light.visible=false;fit.hidden=true;fixture.visible=active;$('ahPanel').hidden=!active;if(active){
    if(!current.holder.userData.ready)loadHolder(current.holder,current.grade);
    update();
  }};
}
