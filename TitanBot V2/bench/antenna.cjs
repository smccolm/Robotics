// Loopback-only browser smoke and interaction checks for Compact V2.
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
      await p.waitForTimeout(200);
      await p.screenshot({path:'.cache/ag-aq-'+name+'.png',fullPage:true});
    };
    await p.goto(site+'/#antenna');
    await p.locator('#aqPanel').waitFor();
    const text=id=>p.locator('#'+id).innerText();
    const click=key=>p.locator('[data-aq="'+key+'"]').click();
    const view=key=>p.locator('[data-af="'+key+'"]').click();
    const key=(id,k)=>p.locator('#aq'+id).press(k);
    assert.equal(await text('aqRead'),'1.09 mm to AF07');
    await shot('route');
    await key('Length','ArrowRight');
    assert.equal(await text('aqSize'),'150.25 mm');
    assert(await p.locator('#aqLift').isDisabled());
    await key('Length','End');
    await click('socket');
    await key('Lift','End');
    assert.equal(await text('aqRead'),'6.75 mm to AF02');
    assert.equal(await text('aqHeight'),'12.00 mm');
    await click('socket');
    await shot('lift');
    await key('Lift','Home');
    await key('Length','Home');
    await click('socket');
    await shot('socket');
    await click('tool');
    assert.match(await text('aqRead'),/0.29 mm/);
    await key('Diameter','ArrowRight');
    assert.match(await text('aqRead'),/0.04 mm/);
    await key('Diameter','ArrowRight');
    assert.match(await text('aqRead'),/collision/);
    await shot('tool');
    await view('built');
    assert(await p.locator('#aqPanel').isHidden());
    await p.locator('#afNet').selectOption('RF');
    assert.equal(await text('aqSize'),'150.00 mm');
    await p.setViewportSize({width:393,height:852});
    await shot('mobile');
    assert(await p.evaluate(()=>document.documentElement.scrollWidth<=innerWidth));
    await view('mount');
    await p.locator('#ahSight').click();
    await p.locator('#ahGauge').waitFor();
    await view('feed');
    await view('drive');
    await p.locator('#afDrive').waitFor();
    await view('built');
    assert.deepEqual(errors,[]);
    console.log('Antenna route, lift, gauges, RF trace, mobile, motor sight and drive passed.');
  }finally{await browser.close()}
})().catch(e=>{console.error(e);process.exitCode=1});
