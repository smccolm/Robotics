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
 for(const path of ['lab.js','wheel-assembly.mp4','rolling-assembly.mp4','robotAE.png','catalog.json','sim','drop.json','compact/O04.step','compact/MR52ZZ.step']){
   assert.equal((await p.request.get(url+path)).status(),404,path);
 }
 await el('wheelPoster').waitFor({state:'hidden',timeout:30000});
 await shot('full');
 const view=async mode=>{await p.locator('[data-wheel="'+mode+'"]').click();await p.locator('[data-wheel="'+mode+'"][aria-pressed="true"]').waitFor()};
 const option=key=>p.locator('#wheelOptions button[value="'+key+'"]').click();
 await option('ear');await shot('ear');
 assert.match(await el('wheelReadings').innerText(),/62.35 g/);
 assert.equal(await el('wheelStep').getAttribute('href'),'/p60/parts/rim-FL-RR.step');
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
       const body=this.children.find(o=>o.isGroup&&o.children.some(q=>q.name?.endsWith('_1')));
       window.inspection={body,camera,T};
     }
     capture.call(this,renderer,scene,camera,...args);
   };
 });
 await view('cutaway');await shot('outer');
 // Compare only the rendered viewport. A changing offset label alone
 // must not pass, and centering must reproduce the original CAD view.
 assert.equal(await el('wheelSlice').isVisible(),true);
 const sectionImage=()=>el('wheelViewport').screenshot();
 for(const key of ['outer','inner','roller','gap','keys','bearing','blind','pickup','axle','bolt','seat']){
   await option(key);
   assert.equal(await el('wheelSlice').inputValue(),'0',key);
   if(key==='pickup'){
     assert.equal(await el('wheelStep').getAttribute('href'),'/p60/parts/magnet.step');
     assert.equal(await el('wheelStl').isVisible(),false);
     await shot('pickup');
   }
   const reference=await sectionImage();
   await set('wheelSlice',-.75);
   const rear=await sectionImage();
   assert.ok(!reference.equals(rear),key+' rear cut did not change');
   await set('wheelSlice',.75);
   const front=await sectionImage();
   assert.ok(!reference.equals(front)&&!rear.equals(front),key+' front cut did not change');
   await el('wheelCenter').click();
   assert.ok(reference.equals(await sectionImage()),key+' did not restore center'); console.log('Section',key);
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
 assert.equal(await el('wheelOffset').innerText(),'0.01 mm');
 await set('wheelSlice',1.15);
 assert.deepEqual(await cameraState(),movedCamera);
 await el('wheelFit').click();
 assert.equal(await el('wheelSlice').inputValue(),'1.15');
 await el('wheelCenter').click();
 assert.equal(await el('wheelOffset').innerText(),'0.00 mm');
 for(const station of ['FR','RL','RR','FL']){
   await p.locator('[data-station="'+station+'"]').click();
   const pair=['FL','RR'].includes(station)?'FL-RR':'FR-RL';
   assert.equal(await el('wheelGapCsv').getAttribute('href'),'/p60/'+pair+'-tread.csv');
   await option('roller');await set('wheelSlice',-.66);
   assert.equal(await el('wheelOffset').innerText(),'-0.66 mm');
   assert.equal(await el('wheelStep').getAttribute('href'),'/p60/P60-'+pair+'.step');
   await shot('roller-'+station);
 }
 await option('gap');
 assert.match(await el('wheelReadings').innerText(),/1\.27 mm/);
 await option('bearing');
 assert.equal(await el('wheelStep').getAttribute('href'),'/p60/parts/bush.step');
 await option('rolling');
 const initial=await sectionImage();
 await set('wheelAt',415);
 assert.ok(!initial.equals(await sectionImage()));
 await view('exploded');await shot('exploded');
 const matrices=()=>p.evaluate(()=>{
    const {body}=window.inspection;
    body.updateMatrixWorld();
    return Object.fromEntries(body.children.map(o=>[o.name,o.matrixWorld.toArray()]));
 });
 await set('wheelAt',0);
 const seated=await matrices();
 assert.equal(Object.keys(seated).length,56);
 assert.deepEqual(Object.keys(seated).filter(n=>/^Magnet|Target/.test(n)),['Magnet_1']);
 const lift=p=>p.Magnet_1[14]-p.Drive_1[14]-seated.Magnet_1[14]+seated.Drive_1[14];
 for(const t of [150,330,500,700,930,1000]){
   await set('wheelAt',t);
   const parts=await matrices();
   assert.ok(parts.Wheel_screw_1[14]>seated.Wheel_screw_1[14]);
   assert.deepEqual(parts.Rim_1,seated.Rim_1);
   if(t<=500)assert.ok(Math.abs(lift(parts))<.001);
   if(t>630)assert.ok(lift(parts)>0 && lift(parts)<=22.001);
   if(t===1000)assert.ok(Math.abs(lift(parts)-22)<.001);
   assert.deepEqual(parts.Roller_1,parts.Core_1);
 }
 await set('wheelAt',0);assert.deepEqual(await matrices(),seated);
 for(const key of ['roller','stack','wheel']){await option(key);await set('wheelAt',1000);await shot('spread-'+key)}
 await view('mesh');
 for(const key of ['rim','face','pin','tread','core']){
   await option(key);assert.equal(Object.keys(await matrices()).length,1);
   for(const id of ['wheelStep','wheelStl'])if(await el(id).isVisible()){
     assert.equal((await p.request.head(new URL(await el(id).getAttribute('href'),url).href)).status(),200);
   }
 }
 await view('animation');
 assert.equal(await el('wheelAt').getAttribute('max'),'61000');
 for(const t of [3500,12500,18100,25300,33400,44000,50000,56000,61000]){
   await set('wheelAt',t);await shot('play'+t);
   if(t>41000&&t<59000)assert.match(await el('wheelReadings').innerText(),/4\.625/);
 }
 assert.deepEqual(await matrices(),seated);
 assert.deepEqual(errors,[]);
 console.log('P60 geometry, slides and assembly passed');
 }finally{await browser.close()}
})().catch(e=>{console.error(e);process.exitCode=1});
