const {chromium}=require('playwright'),assert=require('node:assert/strict');
const fs=require('node:fs');
(async()=>{
 const browser=await chromium.launch({headless:true,executablePath:process.env.CHROME_PATH||undefined,args:['--enable-unsafe-swiftshader']});
 try{
 const p=await browser.newPage({viewport:{width:1440,height:950}});
 const errors=[];
 p.on('pageerror',e=>{console.log(e.message);errors.push(e.message)});
 p.on('console',e=>{if(e.type()==='error'){console.log(e.text().slice(0,180));errors.push(e.text().slice(0,180))}});
 p.on('response',r=>{if(r.status()>=400)errors.push(r.url())});
 const el=id=>p.locator('#'+id);
 const url='http://127.0.0.1:'+(process.env.TITAN_PORT||8790)+'/';
 const shot=async key=>{await p.waitForTimeout(300);await p.screenshot({path:'.cache/wh-'+key+'.png'});console.log(key)};
 const set=async(id,v)=>el(id).evaluate((e,v)=>{e.value=v;e.dispatchEvent(new Event('input'))},v);
 await p.goto(url+'#wheel-assembled');
 assert.deepEqual(await p.locator('nav button').allTextContents(),['Compact V2','Wheel assemblies','Drive demo']);
 for(const path of ['lab.js','wheel-assembly.mp4','rolling-assembly.mp4','robotAE.png','catalog.json','sim']){
   assert.equal((await p.request.get(url+path)).status(),404,path);
 }
 await el('wheelPoster').waitFor({state:'hidden',timeout:30000});
 await shot('full');
 const view=async mode=>{await p.locator('[data-wheel="'+mode+'"]').click();await p.locator('[data-wheel="'+mode+'"][aria-pressed="true"]').waitFor()};
 const option=key=>p.locator('#wheelOptions button[value="'+key+'"]').click();
 await option('ear');await shot('ear');
 assert.match(await el('wheelReadings').innerText(),/0.22 mm/);
 assert.match(await el('wheelReadings').innerText(),/1.10 mm min/);
 assert.match(await el('wheelReadings').innerText(),/1.02 mm/);
 const clearance=await p.request.get(url+'compact-clearance.csv');
 assert.equal((await clearance.text()).trim().split('\n').length,45);
 assert.equal(await el('wheelStep').getAttribute('href'),'/compact/O03.step');
 assert.equal((await p.request.head(url+'compact/O03.step')).status(),200);
 await option('dome');await shot('dome');
 await el('wheelPhoto').click();await el('azPhoto').waitFor();
 await p.waitForFunction(()=>document.getElementById('azPhoto').src.endsWith('wheelDome.png'));
 await el('azInspect').click();
 await p.locator('#wheelOptions [value=dome][aria-pressed=true]').waitFor();
 assert.equal(await el('wheelSlice').isVisible(),false);
 // Capture the renderer's actual wheel group, including final world-space
 // transforms. This hook exists only in the test page.
 await p.evaluate(async()=>{
   const T=await import('/three.js');
   const capture=T.Scene.prototype.onBeforeRender;
   T.Scene.prototype.onBeforeRender=function(renderer,scene,camera,...args){
     if(renderer.domElement.parentElement?.id==='wheelViewport'){
       const body=this.children.find(o=>o.isGroup&&o.children.some(q=>q.name==='Wheel_pin-0'));
       if(body)window.inspection={body,camera,T};
     }
     capture.call(this,renderer,scene,camera,...args);
   };
 });
 await view('cutaway');await shot('outer');
 // Compare only the rendered viewport. A changing offset label alone
 // must not pass, and centering must reproduce the original CAD view.
 assert.equal(await el('wheelSlice').isVisible(),true);
 const sectionImage=()=>el('wheelViewport').screenshot();
 for(const key of ['outer','inner','roller','gap','keys','bearing','blind','thread','axle','bolt','seat']){
   await option(key);
   assert.equal(await el('wheelSlice').inputValue(),'0',key);
   const reference=await sectionImage();
   await set('wheelSlice',-.75);
   const rear=await sectionImage();
   assert.ok(!reference.equals(rear),key+' rear cut did not change');
   await set('wheelSlice',.75);
   const front=await sectionImage();
   assert.ok(!reference.equals(front)&&!rear.equals(front),key+' front cut did not change');
   await el('wheelCenter').click();
   assert.ok(reference.equals(await sectionImage()),key+' did not restore center');
 }
 await option('roller');
 const cameraState=()=>p.evaluate(()=>{
   const {camera}=window.inspection;
   return [camera.zoom,...camera.matrixWorld.toArray()];
 });
 const initialCamera=await cameraState();
 const area=await el('wheelViewport').boundingBox();
 await p.mouse.move(area.x+area.width/2,area.y+area.height/2);
 await p.mouse.down();await p.mouse.move(area.x+area.width*.58,area.y+area.height*.52,{steps:4});await p.mouse.up();
 await p.mouse.wheel(0,-120);await p.waitForTimeout(120);
 const movedCamera=await cameraState();
 assert.notDeepEqual(movedCamera,initialCamera);
 await el('wheelSlice').press('ArrowRight');
 assert.equal(await el('wheelOffset').innerText(),'+0.01 mm');
 await set('wheelSlice',1.15);
 assert.deepEqual(await cameraState(),movedCamera);
 await el('wheelFit').click();
 assert.equal(await el('wheelSlice').inputValue(),'1.15');
 await el('wheelCenter').click();
 assert.equal(await el('wheelOffset').innerText(),'0.00 mm');
 await option('outer');
 assert.match(await el('wheelReadings').innerText(),/0\.141 mm/);
 await option('inner');await shot('inner');
 assert.match(await el('wheelReadings').innerText(),/0\.202 mm/);
 for(const station of ['FR','RL','RR','FL']){
   await p.locator('[data-station="'+station+'"]').click();
   const pair=['FL','RR'].includes(station)?'FL-RR':'FR-RL';
   for(const side of ['Outer','Inner']){
     await option(side.toLowerCase());
     const path='/compact/Rim-'+side+'-'+pair+'.step';
     assert.equal(await el('wheelStep').getAttribute('href'),path);
     assert.equal((await p.request.head(new URL(path,url).href)).status(),200);
     await set('wheelSlice',-.66);
     assert.equal(await el('wheelOffset').innerText(),'-0.66 mm');
   }
 }
 await option('roller');await shot('roller');
 assert.ok((await el('wheelFit').boundingBox()).y+32<=950,'Roller fit button below viewport');
 for(const v of ['roller','thread','blind','keys']){
   await p.goto(url+'#wheel-'+v);
   await p.locator('#wheelOptions button[value="'+v+'"][aria-pressed="true"]').waitFor();
   assert.equal(await el('wheelStep').getAttribute('href'),'/compact/O04.step');
   assert.equal(await el('wheelSeats').isVisible(),true);
   assert.equal(await el('wheelDrawing').isVisible(),true);
   if(v==='thread')assert.match(await el('wheelReadings').innerText(),/0.22 mm/);
   if(v!=='roller')await shot(v);
 }
 assert.equal(await el('wheelStl').getAttribute('href'),'/compact/O04.stl');
 assert.equal(await el('wheelTread').getAttribute('href'),'/compact/O05.step');
 for(const asset of ['O04.step','O04.stl','O05.step','MR52ZZ.step']){
    assert.equal((await p.request.head(url+'compact/'+asset)).status(),200);
 }
 assert.equal((await p.request.head(url+'compact/O04.svg')).status(),200);
 const seats=await p.request.get(new URL(await el('wheelSeats').getAttribute('href'),url).href);
 assert.equal(seats.status(),200);
 assert.equal((await seats.text()).trim().split('\n').length,73);
 await option('gap');await shot('gap');
 assert.match(await el('wheelReadings').innerText(),/1\.02 mm/);
 assert.equal(await el('wheelGapCsv').isVisible(),true);
 await option('bearing');await shot('bearing');
 assert.equal(await el('wheelStep').getAttribute('href'),'/compact/MR52ZZ.step');
 assert.equal(await el('wheelStl').isVisible(),false);
 await option('rolling');await shot('race');
 assert.equal(await el('wheelTransport').isVisible(),true);
 const raceBefore=await sectionImage();
 await el('wheelCenter').click();
 const raceSection=await sectionImage();
 assert.ok(!raceSection.equals(raceBefore));
 await set('wheelAt',240);
 assert.equal(await el('wheelSlice').inputValue(),'0');
 assert.ok(!raceSection.equals(await sectionImage()),'Cut bearing did not rotate');
 await el('wheelSlice').press('End');
 assert.equal(await el('wheelAt').inputValue(),'240');
 await set('wheelAt',500);await shot('race180');
 assert.match(await el('wheelReadings').innerText(),/110.6°/);
 assert.ok(!raceBefore.equals(await el('wheelViewport').screenshot()));
 await el('wheelPlay').click();
 await p.waitForFunction(()=>+document.getElementById('wheelAt').value>506);
 await el('wheelPlay').click();
 for(const v of ['axle','bolt','seat']){await option(v);await shot(v)}
 assert.equal(await el('wheelSeats').isVisible(),false);
 assert.equal(await el('wheelStep').getAttribute('href'),'/compact/Compact-cap.step');
 assert.equal(await el('wheelStl').isVisible(),true);
 for(const key of ['wheelStep','wheelStl']){
   const uri=await el(key).getAttribute('href');
   assert.equal((await p.request.head(new URL(uri,url).href)).status(),200);
 }
 await view('exploded');await shot('exploded');
 assert.equal(await el('wheelSlice').isVisible(),false);
 const inspect=async(hand,t)=>{
   await set('wheelAt',t);
   return p.evaluate(async hand=>{
     const {body,camera,T}=window.inspection;
     const {explodedPose}=await import('/wheel_sequence.js');
     const pose=explodedPose(+document.querySelector('#wheelAt').value/1000);
     const part=name=>body.getObjectByName(name);
     const mesh=body.children.filter(o=>o.visible);
     if(mesh.length!==63||mesh.some(o=>/^(cross|hex|socket|hold|press)/.test(o.name)))throw Error('Unexpected exploded parts');
     const close=(a,b)=>{if(Math.abs(a-b)>1e-6)throw Error(a+' vs '+b)};
     const up=new T.Vector3(0,0,1);
     for(let i=0;i<9;i++){
       const theta=-hand*i*2*Math.PI/9;
       const axis=new T.Vector3(hand,0,1).normalize().applyAxisAngle(up,theta);
       const center=new T.Vector3(0,24.8,0);
       const base=new T.Vector3(0,24.8+pose.lift,0).applyAxisAngle(up,theta);
       for(const [id,z] of Object.entries({Roller:0,Core:0,Wheel_pin:pose.pin,Outer_bearing:pose.bearing,Blind_bearing:-pose.bearing})){
         const obj=part(id+'-'+i);
         const pivot=center.clone().applyMatrix4(obj.matrixWorld);
         close(pivot.distanceTo(base.clone().addScaledVector(axis,z)),0);
         close(new T.Vector3(hand,0,1).normalize().applyQuaternion(obj.quaternion).distanceTo(axis),0);
       }
     }
     for(let i=0;i<5;i++){
       const a=-i*2*Math.PI/5;
       const center=new T.Vector3(0,13.6,0).applyMatrix4(part('Wheel_screw-'+i).matrixWorld);
       close(center.distanceTo(new T.Vector3(-13.6*Math.sin(a),13.6*Math.cos(a),pose.bolt)),0);
     }
     return {camera:camera.matrixWorld.toArray(),assembly:mesh.map(o=>o.matrixWorld.toArray())};
   },hand);
 };
 for(const [station,hand] of [['FR',1],['FL',-1]]){
   await p.locator('[data-station="'+station+'"]').click();
   const a=await inspect(hand,0);
   for(const t of [95,200,330,480,630,720,800,980,1000]){
     assert.deepEqual((await inspect(hand,t)).camera,a.camera);
     if(station==='FL'&&[200,480,630,1000].includes(t))await shot('exploded'+t);
   }
   assert.deepEqual(await inspect(hand,0),a);
 }
 await inspect(-1,710);
 const box=await el('wheelViewport').boundingBox();
 await p.mouse.move(box.x+box.width/2,box.y+box.height/2);
 await p.mouse.down();await p.mouse.move(box.x+box.width*.65,box.y+box.height*.6,{steps:5});await p.mouse.up();
 const rotated=await inspect(-1,710);
 assert.deepEqual((await inspect(-1,280)).camera,rotated.camera);
 await option('wheel');await set('wheelAt',950);await shot('wheelOnly');
 await option('stack');await shot('shaftStack');
 await option('roller');await shot('split');
 await view('mesh');await shot('mesh');
 // The animation must never restore rim screws hidden by an isolated mesh view.
 const visibleParts=()=>p.evaluate(()=>window.inspection.body.children.filter(o=>o.visible).map(o=>o.name).sort());
 await option('tread');
 assert.deepEqual(await visibleParts(),['Blind_bearing-0','Core-0','Outer_bearing-0','Roller-0','Wheel_pin-0']);
 await option('core');await shot('core');
 assert.deepEqual(await visibleParts(),['Core-0']);
 await option('pin');await shot('pin');
 assert.deepEqual(await visibleParts(),['Wheel_pin-0']);
 await p.goto(url+'#wheel-face');await p.locator('#wheelOptions [value=face][aria-pressed=true]').waitFor();await shot('splineMesh');
 assert.deepEqual(await visibleParts(),['Spider-0']);
 await p.goto(url+'#wheel-stress');
 await el('wheelForce').waitFor();
 for(const [i,which] of ['Outer','Inner'].entries()){
   await el('wheelHalf').selectOption(String(i));
   const data=JSON.parse(fs.readFileSync('results/post-'+which+'.json'));
   assert.equal(await el('wheelStressCsv').getAttribute('href'),'/post-'+which+'.csv');
   for(const force of ['tangent','lateral','radial']){
     await el('wheelForce').selectOption(force);
     assert.ok((await el('wheelReadings').innerText()).includes(data[force].peak.toFixed(2)+' MPa'));
     if(force==='tangent')await shot('stress'+which);
   }
 }
 await p.goto(url+'#wheel-seat');await p.locator('#wheelOptions [value=seat][aria-pressed=true]').waitFor();await shot('thrustSeat');
 await view('animation');
 for(const t of [1750,5650,10200,38000,43500,58100,79800,86500,94000,95600,99000]){
   await set('wheelAt',t);await shot('play'+t);
 }
 await p.goto(url+'#wheel-preload');
 await p.waitForFunction(()=>+document.querySelector('#wheelAt').value>=91000&&+document.querySelector('#wheelAt').value<97000);
 await set('wheelAt',92860);await shot('spring-seat');
 const checkSocket=async t=>{
   await set('wheelAt',t);
   return p.evaluate(()=>{
     const {body,T}=window.inspection;
     const part=id=>body.getObjectByName(id+'-0');
     const tool=part('socket'),nut=part('Axle_locknut');
     if(!tool.visible||!nut.visible||!tool.material.map||!tool.geometry.hasAttribute('uv'))
       throw Error('Missing socket rotation mark or hardware');
     if(tool.quaternion.angleTo(nut.quaternion)>1e-6||Math.abs(tool.position.z-nut.position.z-20.4)>1e-6)
       throw Error('Nut slipped inside socket');
     if(!part('Axle_stud').visible||!part('Axle_shaft').visible||part('hold')||part('encoder'))
       throw Error('Incorrect 4195 drive stack');
     return new T.Vector3(1,0,0).applyQuaternion(tool.quaternion).toArray();
   });
 };
 const axis=await checkSocket(95000);
 const quarter=await checkSocket(95065);
 assert.ok(Math.abs(axis[0]*quarter[0]+axis[1]*quarter[1])<.02);
 assert.deepEqual(await checkSocket(95000),axis);
 await set('wheelAt',97000);
 assert.ok(!(await visibleParts()).includes('socket-0'));
 for(const station of ['RR','RL','FR','FL']){
   await p.locator('[data-station="'+station+'"]').click();
   await set('wheelAt',44000);await shot(station);
 }
 await view('assembled');await el('wheelPhoto').click();
 await el('azPhoto').waitFor();
 await shot('photo');
 await p.locator('[data-tab="demo"]').click();
 await el('demoAt').waitFor();
 await p.waitForFunction(()=>+document.getElementById('demoAt').value>5);
 await el('demoPlay').click();
 const canvas=p.locator('#afView canvas');
 await set('demoAt',10);await shot('start');
 const before=await canvas.screenshot();
 await set('demoAt',367);await shot('move');
 assert.ok(!before.equals(await canvas.screenshot()),'Drive demo canvas did not change');
 const last=Number(await el('demoAt').getAttribute('max'));
 assert.ok(last>=2500);
 const demo=JSON.parse(fs.readFileSync('compact4195/studio/compact-demo.json','utf8'));
 assert.equal(last,demo.frames.length-1);
 await set('demoAt',Math.round(last*.27));await shot('right');
 await el('demoPivot').click();
 await p.waitForFunction(()=>document.querySelector('#demoPhase').textContent.startsWith('Pivot'));
 assert.equal(await el('demoPlay').innerText(),'Pause');
 for(const i of [demo.pivot.start,last/2,demo.pivot.end-1]){
   await set('demoAt',i);
   const sample=demo.frames[i];
   assert.equal(await el('demoYaw').innerText(),(sample.yaw*180/Math.PI).toFixed(1)+'°');
   assert.equal(await el('demoRate').innerText(),(sample.motion[1]*.00875).toFixed(1)+'°/s');
   assert.equal(await el('demoRange').innerText(),sample.cm.toFixed(1)+' cm');
   assert.deepEqual(await p.locator('#demoWheels output').allTextContents(),sample.motor576.map((v,j)=>v+' / '+sample.hub64[j]));
   if(i===last/2)await shot('pivot');
 }
 const delta=(demo.frames[demo.pivot.end-1].yaw-demo.frames[demo.pivot.start].yaw)*180/Math.PI;
 assert.equal(await el('demoPhase').innerText(),'Pivot · '+delta.toFixed(1)+'°');
 assert.ok(Math.abs(demo.pivot.degrees-360)<.25);
 await p.locator('[data-demo="overhead"]').click();await set('demoAt',Math.round(last*.71));await shot('left');
 await p.locator('[data-demo="follow"]').click();await shot('follow');
 await el('demoSpeed').selectOption('.5');
 await set('demoAt',last-32);
 assert.equal(await el('demoPlay').innerText(),'Play');
 await el('demoPlay').click();
 await p.waitForFunction(()=>document.querySelector('#demoLap').textContent==='Lap 2' && +document.querySelector('#demoAt').value<200, null, {timeout:10000});
 assert.equal(await el('demoPlay').innerText(),'Pause');
 assert.equal(await el('demoSpeed').inputValue(),'.5');
 assert.equal(await p.locator('[data-demo="follow"]').getAttribute('aria-pressed'),'true');
 await el('demoPlay').click();
 const frozen=await el('demoAt').inputValue();
 await p.waitForTimeout(300);
 assert.equal(await el('demoAt').inputValue(),frozen);
 await el('demoStart').click();
 await p.waitForFunction(()=>document.querySelector('#demoLap').textContent==='Lap 1' && +document.querySelector('#demoAt').value>0);
 assert.equal(await el('demoPlay').innerText(),'Pause');
 await el('demoLive').click();await el('afDrive').waitFor();await shot('drive');
 await p.locator('[data-af="built"]').click();await shot('chassis');
 for(const key of ['drivers','timing','scope','heat','sonar']){await p.locator('[data-af="'+key+'"]').click();await shot(key)}
 await p.setViewportSize({width:390,height:850});
 await p.locator('[data-tab="wheel"]').click();await el('wheel').waitFor();await shot('mobile');
 await view('cutaway');await option('roller');await set('wheelSlice',-.75);
 await shot('mobileSlice');
 assert.ok((await el('wheelSlice').boundingBox()).width>=100);
 assert.ok(await p.evaluate(()=>document.documentElement.scrollWidth<=innerWidth));
 assert.deepEqual(errors,[]);
 }finally{await browser.close()}
})().catch(e=>{console.error(e);process.exitCode=1});
