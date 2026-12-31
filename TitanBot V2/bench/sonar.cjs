// Guarded sonar · local simulation only. Exercise both receivers in replay.
const {chromium}=require('playwright');
const assert=require('node:assert/strict');
require('node:fs').mkdirSync('.cache',{recursive:true});
(async()=>{
  const browser=await chromium.launch({executablePath:process.env.CHROME_PATH||undefined,
    headless:true,args:['--enable-unsafe-swiftshader']});
  try{
    const p=await browser.newPage({viewport:{width:1440,height:990}});
    const errors=[];
    p.on('pageerror',e=>errors.push(e.message));
    p.on('response',r=>{if(r.status()>=400)errors.push(r.status()+' '+r.url())});
    const site='http://127.0.0.1:'+(process.env.TITAN_PORT||8790);
    const shot=async name=>{
      await p.waitForTimeout(250);
      await p.screenshot({path:'.cache/ag-ar-'+name+'.png',fullPage:true});
    };
    const el=id=>p.locator('#'+id);
    const text=id=>el(id).innerText();
    const view=key=>p.locator('[data-af="'+key+'"]').click();
    const wait=predicate=>p.waitForFunction(predicate,null,{timeout:18000});
    await p.goto(site+'/#sonar');
    await el('arPanel').waitFor();
    await shot('scope');
    assert.equal(await el('arResult1').count(),0);
    const stop=require('node:fs').readFileSync('results/ar-stop.csv','utf8').trim().split(/\r?\n/);
    const gap=stop[0].split(',').indexOf('min_gap_mm');
    const duplicate=stop.find(row=>row.startsWith('duplicate,0,0,')).split(',');
    assert.equal(await el('arCase').inputValue(),'duplicate');
    assert.equal(await text('arResult0'),`Trip at 1.76 s · ${Math.floor(Number(duplicate[gap]))} mm min.`);
    const modes=await el('arCase').locator('option').evaluateAll(opts=>opts.map(o=>o.value));
    assert.equal(modes.length,9);
    for(const m of modes){
      await el('arCase').selectOption(m);
      assert.match(await text('arResult0'),/^Trip at/);
      await el('arField').selectOption('speed');
      await el('arAt').press('End');
      await wait(()=>document.getElementById('arRead0').textContent!=='');
    }
    await el('arCase').selectOption('missing');
    await el('arAt').press('Home');
    await wait(()=>document.getElementById('arClock').textContent==='0.60 s');
    await el('arPlot').click({position:{x:125,y:175}});
    await wait(()=>document.getElementById('arClock').textContent!=='0.60 s');
    await view('scope');
    assert(await el('arPanel').isHidden());
    await view('sonar');
    await p.setViewportSize({width:393,height:852});
    await shot('mobile');
    assert(await p.evaluate(()=>document.documentElement.scrollWidth<=innerWidth));
    await p.setViewportSize({width:1440,height:990});
    await el('arTry').click();
    assert.equal(await el('arLive').inputValue(),'missing');
    const ready=()=>wait(()=>!document.getElementById('afArm').disabled);
    for(const key of ['missing','frozen']){
      await ready();
      assert(await el('arRun').isDisabled());
      await el('afArm').click();
      await wait(()=>!document.getElementById('arRun').disabled);
      await el('arLive').selectOption(key);
      await el('arRun').click();
      await wait(()=>document.getElementById('afStatus').textContent.includes('Stopped by sonar'));
      assert(await el('afArm').isDisabled());
      assert.match(await text('arValue'),/blocked/);
      await shot(key);
      await el('afReset').click();
    }
    await ready();
    await view('mount');
    await el('ahSight').click();
    await el('ahGauge').waitFor();
    await el('ahPlaySlot').click();
    assert.equal(await text('ahFootGap'),'Foot -0.010 mm');
    await shot('shift');
    await el('ahReseat').click();
    assert.equal(await text('ahRoofGap'),'Roof 0.090 mm');
    await el('ahSecond').click();
    await shot('alignment');
    await view('built');
    assert.deepEqual(errors,[]);
    console.log('Nine Compact cases, cursor, phone, two live stops, reset, interlocks and motor bores passed.');
  }finally{await browser.close()}
})().catch(e=>{console.error(e);process.exitCode=1});
