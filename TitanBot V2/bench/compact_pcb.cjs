const {chromium}=require('playwright');
const assert=require('node:assert/strict');
const fs=require('node:fs');
fs.mkdirSync('.cache',{recursive:true});

(async()=>{
  const browser=await chromium.launch({headless:true,executablePath:process.env.CHROME_PATH||undefined,
    args:['--enable-unsafe-swiftshader']});
  try{
    const page=await browser.newPage({viewport:{width:1480,height:940}});
    const errors=[];
    page.on('pageerror',e=>errors.push(e.message));
    page.on('console',e=>{if(e.type()==='error')errors.push(e.text().slice(0,240))});
    page.on('response',r=>{if(r.status()>=400)errors.push(r.url())});
    const el=s=>page.locator(s);
    const click=s=>el(s).click();
    const snap=async key=>{await page.screenshot({path:'.cache/pcb-'+key+'.png'});console.log(key)};
    const spread=n=>el('#pcbSpread').evaluate((e,n)=>{e.value=n;e.dispatchEvent(new Event('input'))},n);
    const amount=()=>el('#pcbSpread').inputValue();
    const data=JSON.parse(fs.readFileSync('compact4195/studio/compact-pcb.json','utf8'));
    await page.goto('http://127.0.0.1:'+(process.env.TITAN_PORT||8790)+'/#view-deck');
    await el('#pcbPanel[data-ready=true]').waitFor({timeout:30000});
    assert.equal(await el('#pcbLayers button').count(),11);
    await page.evaluate(async()=>{
      const T=await import('/three.js'),before=T.Scene.prototype.onBeforeRender;
      T.Scene.prototype.onBeforeRender=function(r,s,c,...args){
        if(r.domElement.parentElement?.id==='afView'){
          const board=s.getObjectByName('AF01 stack');
          if(board)window.pcbInspection={s,c,board,T};
        }
        before.call(this,r,s,c,...args);
      };
    });
    const state=()=>page.evaluate(()=>{
      const {c,board,s}=window.pcbInspection;
      const planes=board.children.filter(o=>o.isGroup&&o.visible);
      const overlays=[];
      s.traverseVisible(o=>{if(o.isMesh&&o.material.isMaterial&&!o.material.depthTest)overlays.push(o.name)});
      return {layers:planes.map(o=>o.name),z:planes.map(o=>o.position.z),
        pose:[...c.matrixWorld.toArray(),c.zoom],overlays};
    });
    await spread(0);
    const start=await state();
    assert.deepEqual(start.layers,data.layers.map(l=>l.name));
    assert.deepEqual(start.z,data.layers.map(l=>l.z||0));
    assert.deepEqual(start.overlays,[]);
    await snap('assembled');
    await click('#pcbViews [value=via]');await snap('via');
    const hits=await page.evaluate(holes=>{
      const {board,T}=window.pcbInspection;
      const ray=new T.Raycaster();
      return holes.map(([x,y])=>{
        ray.set(new T.Vector3(x,y,100),new T.Vector3(0,0,-1));
        return ray.intersectObject(board,true).map(o=>o.object.name);
      });
    },['via','mount','pad'].map(kind=>data.holes.find(h=>h[3]===kind)));
    assert.deepEqual(hits,[[],[],[]]);
    await spread(475);const half=await state();await snap('partial');
    await spread(1000);
    const open=await state();
    for(let i=1;i<11;i++)assert.ok(open.z[i-1]-open.z[i]>18);
    assert.equal(await el('#pcbLabels span:visible').count(),11);
    await snap('all');
    await spread(475);assert.deepEqual(await state(),half);
    await spread(0);assert.deepEqual(await state(),start);
    await click('#pcbPlay');
    await page.waitForFunction(()=>+document.getElementById('pcbSpread').value>50);
    await click('#pcbPlay');
    const paused=await amount();
    assert.ok(+paused>0&&+paused<1000);
    await page.waitForTimeout(250);assert.equal(await amount(),paused);
    await click('#pcbPlay');
    await page.waitForFunction(()=>document.getElementById('pcbPlay').textContent==='Collapse');
    assert.equal(await amount(),'1000');
    await click('#pcbPlay');
    await page.waitForFunction(()=>+document.getElementById('pcbSpread').value<940);
    await spread(380);await page.waitForTimeout(150);assert.equal(await amount(),'380');
    await click('#pcbModes [value=copper]');await spread(1000);
    assert.deepEqual((await state()).layers,['F.Cu','In1.Cu','In2.Cu','B.Cu']);
    await snap('copper');
    const box=await el('#afView').boundingBox();
    await page.mouse.move(box.x+box.width*.5,box.y+box.height*.5);
    await page.mouse.down();await page.mouse.move(box.x+box.width*.57,box.y+box.height*.54,{steps:3});await page.mouse.up();
    const moved=await state();
    await spread(620);assert.deepEqual((await state()).pose,moved.pose);
    for(const l of data.layers){
      await click('[data-layer="'+l.name+'"]');
      assert.deepEqual((await state()).layers,[l.name]);
      if(l.name==='In2.Cu')await snap('inner');
    }
    await click('[data-layer="F.Cu"]');
    await click('#pcbViews [value=via]');await snap('cuVia');
    const mesh=()=>el('#afView canvas').screenshot();
    const full=await mesh();
    await el('#afNet').selectOption('VS');
    assert.ok(!full.equals(await mesh()));
    assert.match(await el('#pcbTrace').innerText(),/F\.Cu/);
    await click('#pcbSolo');await click('#pcbViews [value=bottom]');await snap('bottom');
    await click('[data-af=built]');
    assert.equal(await el('#pcbPanel').isVisible(),false);
    assert.equal(await el('#pcbControls').isVisible(),false);
    await click('[data-af=deck]');assert.equal(await amount(),'0');
    await page.setViewportSize({width:390,height:844});await spread(1000);await snap('mobile');
    assert.ok(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth));
    assert.ok((await el('#pcbSpread').boundingBox()).width>120);
    assert.deepEqual(errors,[]);
  }finally{await browser.close()}
})().catch(e=>{console.error(e);process.exitCode=1});
