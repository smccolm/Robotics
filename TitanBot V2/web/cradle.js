import * as T from 'three';

// Bench fixture, front left. Clone the stationary STEP meshes before the
// rolling joints are created. The installed motor datum is the slider end.
export function cradleView(scene,chassis,draw,mat,look){
  const $=id=>document.getElementById(id);
  const fixture=new T.Group(),pieces=[],tools=[];
  fixture.rotation.y=Math.PI;
  fixture.position.set(162,0,32.5);
  scene.add(fixture);fixture.visible=false;
  const slider=$('ahTime'),play=$('ahPlay');
  chassis.traverse(source=>{
    if(!source.isMesh||!/^(FL\/TT_|AH01-FL|AH02-FL|AH_FL_)/.test(source.name))return;
    const m=source.clone(),n=m.name;
    const bolt=/bolt(\d)$/.exec(n);
    if(bolt){
      const pivot=new T.Group(),z=Number(bolt[1])?23.9:6.3;
      pivot.position.set(81,25.5,z);m.position.sub(pivot.position);
      pivot.add(m);fixture.add(pivot);
      const key=new T.Mesh(new T.CylinderGeometry(1.96/Math.sqrt(3),1.96/Math.sqrt(3),17,6),mat('#69cec7',true));
      key.rotation.y=Math.PI/6;
      pivot.add(key);
      tools[Number(bolt[1])]={pivot,key};
    }else{
      pieces.push(m);
      fixture.add(m);
    }
  });
  const ramp=(v,a,b)=>Math.min(1,Math.max(0,(v-a)/(b-a)));
  const guide=[
    ['01   ·   Find the key','Rest the flat roof on the bench. Line up the small side boss with the flared slot. The open end faces the motor terminals.'],
    ['02   ·   Seat the gearbox','Lower the gearbox until the flat case touches the roof. Check both holes by sight. Stop if the boss catches.'],
    ['03   ·   Load the nuts','Seat two M2.5 nuts from the inboard side and four M3 nuts in the feet. Hold loose nuts with removable tape until each screw starts.'],
    ['04   ·   First cross-bolt','Start the screw nearest the roof by hand. The 2 mm hex bit turns with the screw at 0.45 mm per revolution.'],
    ['05   ·   Second cross-bolt','Start the other screw. Bring both heads into contact evenly. Check the shaft turns freely and the case stays square.'],
    ['06   ·   Close the base','Center the selected shim. Keep the motor inverted, lower the keel and start all four M3 screws from below. Fit the encoder and wheel last.']
  ];
  let frame;
  function update(){
    const t=Number(slider.value);
    const i=t<5?0:t<24?1:t<38?2:t<64?3:t<90?4:5;
    $('ahStep').textContent=guide[i][0];$('ahHelp').textContent=guide[i][1];
    slider.setAttribute('aria-valuetext',guide[i][0]);
    for(const p of pieces){
      const n=p.name;
      if(n.startsWith('FL/'))p.position.z=-27*(1-ramp(t,4,24));
      if(n.startsWith('AH02')){
        p.visible=t>=90;p.position.z=-11*(1-ramp(t,90,100));
      }
      if(n.includes('_base')||n.includes('_nut')){
        p.visible=t>=24;
        const sign=/_base[13]$/.test(n)?1:-1;
        p.position.y=sign*11*(1-ramp(t,24,38));
      }
    }
    tools.forEach(({pivot,key},j)=>{
      const q=t-(j===1?38:64);
      pivot.visible=q>=0;
      const engaged=3*(1-ramp(q,10,23));
      pivot.position.y=25.5+29*(1-ramp(q,0,10))+engaged;
      pivot.rotation.y=2*Math.PI*engaged/.45;
      key.visible=q<26;
      key.position.y=16.10+8.5+5*ramp(q,23,26);
    });
    draw();
  }
  function stop(){cancelAnimationFrame(frame);frame=null;play.textContent='Play assembly'}
  function animate(){
    if(frame){stop();return}
    if(Number(slider.value)>=100)slider.value=0;
    if(Number(slider.value)===0)look(false);
    play.textContent='Pause';
    const start=performance.now()-Number(slider.value)*210;
    function tick(now){
      slider.value=Math.min(100,(now-start)/210);
      update();
      if(Number(slider.value)<100)frame=requestAnimationFrame(tick);else stop();
    }
    frame=requestAnimationFrame(tick);
  }
  play.onclick=animate;
  slider.oninput=()=>{stop();update()};
  $('ahKey').onclick=()=>{stop();slider.value=0;look(true);update()};
  return active=>{stop();fixture.visible=active;$('ahPanel').hidden=!active;if(active)update()};
}
