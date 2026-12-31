import * as T from 'three';

// Clone the four stationary STEP assemblies before the
// rolling joints are created. The installed motor datum is the slider end.
export function cradleView(scene,chassis,draw,mat,look){
  const $=id=>document.getElementById(id);
  const slider=$('ahTime'),play=$('ahPlay'),station=$('ahStation');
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
    return {fixture,light,tools,pieces,hand};
  }
  const stations=Object.fromEntries(['FL','FR','RL','RR'].map(tag=>[tag,build(tag)]));
  let {fixture,light,tools,pieces,hand}=stations.FL;
  const ramp=(v,a,b)=>Math.min(1,Math.max(0,(v-a)/(b-a)));
  const guide=[
    ['01   ·   Find the key','Rest the roof near the bench edge with screw heads facing out. Hold the cradle steady. Align the round boss with the flared slot.'],
    ['02   ·   Seat the gearbox','Lower the gearbox until the flat case touches the roof. Check both holes by sight. Stop if the boss catches.'],
    ['03   ·   Load the nuts','Seat two M2.5 nuts from the inboard side and four M3 nuts in the feet. Hold loose nuts with removable tape until each screw starts.'],
    ['04   ·   Start near the roof','Slide the bolt in freely. Turn the 2 mm driver one turn by hand. Leave 2.55 mm under the head. Back out if it catches.'],
    ['05   ·   Start the second bolt','Leave the first bolt loose. Start the other by one turn. If it binds, remove both and reseat the gearbox.'],
    ['06   ·   Seat the heads','Both nuts have caught. Bring each head just into contact. Check the shaft turns freely and the case stays square.'],
    ['07   ·   Close the base','Center the selected shim. Hold the motor inverted, lower the keel and start all four M3 screws from below. Fit the encoder and wheel last.']
  ];
  let frame;
  function update(){
    light.visible=false;
    const t=Number(slider.value);
    const i=t<5?0:t<25?1:t<38?2:t<50?3:t<62?4:t<90?5:6;
    $('ahStep').textContent=guide[i][0];$('ahHelp').textContent=guide[i][1];
    slider.setAttribute('aria-valuetext',guide[i][0]);
    for(const p of pieces){
      const n=p.name;
      if(n.includes('/TT_'))p.position.z=-27*(1-ramp(t,4,24));
      if(n.startsWith('AH02')){
        p.visible=t>=90;p.position.z=-11*(1-ramp(t,90,100));
      }
      if(n.includes('_base')||n.includes('_nut')){
        p.visible=t>=25;
        const sign=n.includes('_nut')?-hand:/_base[13]$/.test(n)?1:-1;
        p.position.y=sign*11*(1-ramp(t,25,38));
      }
    }
    tools.forEach(({pivot,key},j)=>{
      const q=t-(j===1?38:50),s=t-(j===1?62:76);
      pivot.visible=q>=0;
      const engaged=3-.45*ramp(q,7,10)-2.55*ramp(s,2,12);
      pivot.position.y=hand*(25.5+29*(1-ramp(q,0,6))+engaged);
      pivot.rotation.y=hand*2*Math.PI*engaged/.45;
      key.visible=(q>=6&&q<12)||(s>=0&&s<14);
      const lift=s>=0?1-ramp(s,0,2)+ramp(s,12,14):1-ramp(q,6,7)+ramp(q,10,12);
      key.position.y=hand*(16.1+8*lift);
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
    ({fixture,light,tools,pieces,hand}=stations[station.value]);
    fixture.visible=true;
    look(false);update();
  };
  play.onclick=animate;
  slider.oninput=()=>{stop();if(light.visible)look(false);update()};
  $('ahKey').onclick=()=>{stop();slider.value=0;look(hand>0);update()};
  $('ahSight').onclick=()=>{
    stop();slider.value=24;look('bores');update();light.visible=true;draw();
    $('ahStep').textContent='02   ·   Sight the holes';
    $('ahHelp').textContent='Light shines through both real holes. Sight them before loading nuts. Check both screws slide freely, then remove them. If either catches, lift and reseat the motor.';
  };
  $('ahHandle').onclick=()=>{stop();slider.value=68;look('tool');update()};
  return active=>{stop();light.visible=false;fixture.visible=active;$('ahPanel').hidden=!active;if(active)update()};
}
