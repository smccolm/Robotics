// Test the actual scene, including backward seeks and rapid changes of chapter.
const {chromium}=require('playwright');
const assert=require('node:assert/strict');
(async()=>{
  const browser=await chromium.launch({headless:true,executablePath:process.env.CHROME_PATH||undefined,
    args:['--enable-unsafe-swiftshader']});
  try{
    const page=await browser.newPage({viewport:{width:1480,height:950}});
    const errors=[];
    page.on('pageerror',e=>{console.error(e.message);errors.push(e.message)});
    page.on('response',r=>{if(r.status()>=400)errors.push(r.url())});
    const $=s=>page.locator(s);
    const snap=async n=>{if(process.env.SHOTS)await page.screenshot({path:'.cache/service-'+n+'.png'})};
    await page.goto(process.argv[2]||'http://127.0.0.1:8790/');
    await page.waitForFunction(()=>document.querySelector('#azPhoto').naturalWidth>0,null,{timeout:90000});
    await page.evaluate(async()=>{
      const T=await import('/three.js'),original=T.Scene.prototype.onBeforeRender;
      T.Scene.prototype.onBeforeRender=function(r,s,c,...args){
        if(r.domElement.parentElement?.id==='afView')window.serviceScene={s,r};
        original.call(this,r,s,c,...args);
      };
    });
    await $('[data-af=built]').click();
    await $('#qService').waitFor();
    const state=()=>page.evaluate(()=>{
      const {s}=serviceScene;
      const leads=[];
      s.traverseVisible(m=>{if(m.name.startsWith('Harness/'))leads.push(m)});
      return [leads.length,...['PackLeads/XM_collar_1','ServoPlug_0','Dock/NT2/plug','FL/PH plug',
        'Decoder/R/ZH5','Post/Z1/1/pin','AF01'].map(k=>s.getObjectByName(k)?.position.toArray())];
    });
    const start=await state();
    assert.equal(start[0],93);
    await $('#builtViews button[value=j1]').click();
    assert.equal(await page.evaluate(()=>{
      let count=0;
      serviceScene.s.traverseVisible(m=>{if(/^Post\/AA1\/[1-5]\/pin$/.test(m.name))count++});
      return count;
    }),5);
    await snap('j1');
    await $('#builtViews button[value=full]').click();
    await $('#qReverse').click();
    await page.waitForFunction(()=>+document.querySelector('#qStep').value<999);
    await $('#qReverse').click();
    await $('#qHome').click();
    assert.deepEqual(await state(),start);
    const choose=async pattern=>{
      const i=await $('#qChapter').evaluate((e,re)=>Array.from(e.options).find(o=>o.text.includes(re)).value,pattern);
      await $('#qChapter').selectOption(i);
    };
    await choose('undo M3 screw 1');
    await choose('Lower hatch');
    await snap('lower');
    await choose('AA01 · lift');
    await $('#builtViews button[value=j1]').click();
    await snap('j1-lift');
    await choose('converter and NT2');
    await $('#qServiceFocus').click();
    await snap('dock');
    await $('#qChecks summary').click();
    assert.ok(await $('#qLocate').isDisabled());
    await $('#qHome').click();
    await $('#qLocate').click();
    await $('#qHome').click();
    await $('#qFilter').selectOption('probes');
    assert.match(await $('#qReport').innerText(),/· 0 overlap flags/);
    const {report}=await (await page.request.get(new URL('/service.json',page.url()).href)).json();
    const {hardware,movingJackets}=report.wheelBounds;
    const gap=await $('#qWheelGap').textContent();
    for (const [values,limit] of [[hardware,20],[movingJackets,0]]){
      const min=Math.min(...Object.values(values));
      assert.ok(Number.isFinite(min)&&min>=limit&&min>0);
      assert.ok(gap.includes((Math.floor(min*100)/100).toFixed(2)+' mm'),gap);
    }
    assert.ok(await $('#qNextOverlap').isDisabled());
    await $('#qFilter').selectOption('all');
    await $('#qNextOverlap').click();
    assert.ok(await $('#qChapter').inputValue()!=='-1');
    await $('#qFilter').selectOption('all');
    await $('#qChecks summary').click();
    await $('#qHome').click();
    await $('#builtViews button[value=full]').click();
    // Avoid rasterising 172 high-poly scenes inside a single animation frame.
    // Inspect every Object3D in both directions between real rendered frames.
    const result=await page.evaluate(()=>{
      const {s,r}=serviceScene,render=r.render;
      const menu=document.querySelector('#qChapter');
      const check=()=>{
        s.updateMatrixWorld(true);
        let n=0;
        s.traverseVisible(m=>{
          if(!m.name.startsWith('Harness/'))return;
          n++;
          const a=m.geometry.attributes.position;
          for(let j=0;j<a.count;j+=64)if(!Number.isFinite(a.getX(j)+a.getY(j)+a.getZ(j)))throw Error(m.name);
        });
        if(n!==93)throw Error('Lost a lead at '+menu.value);
      };
      try{
        r.render=()=>{};
        const routes=Array.from(menu.options,o=>o.value);
        for(const i of [...routes,...routes.reverse()]){menu.value=i;menu.onchange();check()}
        return routes.length-1;
      }finally{r.render=render}
    });
    console.log('Chapters in each direction',result);
    assert.equal(result,60);
    await choose('FL.PH · pull inboard');
    assert.deepEqual((await state())[4],[0,-2.65,0]);
    await choose('FR.PH · pull inboard');
    const parked=(await state())[4];
    assert.ok(Math.abs(parked[0]+7.8)<1e-6 && Math.abs(parked[1]-.8)<1e-6 && parked[2]===0);
    await choose('AXR · ZH group');
    const mid=await state();
    assert.equal(mid[0],93);
    for(const i of [1,2,3,4,5,6,7])assert.notDeepEqual(mid[i],start[i]);
    await $('#qStep').evaluate(e=>{e.value=0;e.oninput()});
    await snap('separated');
    await $('#qPlay').click();
    await page.waitForFunction(()=>+document.querySelector('#qStep').value>0);
    await $('#qHome').click();
    assert.deepEqual(await state(),start);
    await $('#qGravity summary').click();
    await $('#qCase').selectOption('free');
    await $('#qDrop').click();
    await page.waitForFunction(()=>document.querySelector('#qResult').textContent.includes('deck / housing'));
    await snap('fall');
    await $('#qCase').selectOption('secured');
    await $('#qTime').evaluate(e=>{e.value=120;e.oninput()});
    assert.doesNotMatch(await $('#qResult').innerText(),/deck \/ housing/);
    await snap('secured');
    await $('#qReturn').click();
    assert.deepEqual(await state(),start);
    await choose('JAW_R · J6');
    await $('[data-af=service]').click();
    await $('[data-af=built]').click();
    assert.deepEqual(await state(),start);
    assert.deepEqual(errors,[]);
    console.log('All 93 leads visible. Connector motion, review, gravity and restore passed.');
  }finally{await browser.close()}
})().catch(e=>{console.error(e);process.exitCode=1});
