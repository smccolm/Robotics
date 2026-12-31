// Loopback only. Start lab.py first.
const {chromium}=require('playwright');
const assert=require('node:assert/strict');
const fs=require('node:fs');
fs.mkdirSync('.cache',{recursive:true});

(async()=>{
  const browser=await chromium.launch({executablePath:process.env.CHROME_PATH||undefined,
    headless:true,args:['--enable-unsafe-swiftshader']});
  try{
    const p=await browser.newPage({viewport:{width:1440,height:990}});
    const errors=[];
    p.on('pageerror',e=>errors.push(e.message));
    p.on('response',r=>{if(r.status()>=400)errors.push(r.status()+' '+r.url())});
    const site='http://127.0.0.1:'+(process.env.TITAN_PORT||8790);
    await p.goto(site+'/');
    await p.locator('[data-tab="rf"]').click();
    await p.getByRole('button',{name:'Camera traffic'}).click();
    await p.locator('#apControls').waitFor();
    const text=id=>p.locator('#'+id).innerText();
    const shot=async name=>{
      await p.waitForTimeout(250);
      await p.screenshot({path:'.cache/ag-ap-'+name+'.png',fullPage:true});
    };
    assert.match(await text('stats'),/314 \/ 400/);
    assert.match(await text('stats'),/400 \/ 400/);
    await shot('radio');
    await p.locator('#plot').press('ArrowUp');
    assert.match(await text('stats'),/399 \/ 400/);
    await p.locator('#apCases').selectOption('5');
    assert.match(await text('stats'),/395 \/ 400/);
    await p.locator('#apCases').selectOption('compare');
    assert.match(await text('stats'),/322 \/ 400/);
    assert.equal(await p.locator('#export').getAttribute('href'),'/ap-compare.csv');
    await p.locator('#apCases').selectOption('stress');
    await p.locator('#apRow').selectOption('4');
    assert.match(await text('stats'),/294 \/ 400/);
    assert.equal(await p.locator('#export').getAttribute('href'),'/ap-holdout.csv');
    await shot('stress');
    await p.setViewportSize({width:393,height:852});
    await shot('mobile');
    assert(await p.evaluate(()=>document.documentElement.scrollWidth<=innerWidth));
    await p.getByRole('button',{name:'Stopping',exact:true}).click();
    assert(await p.locator('#apControls').isHidden());
    assert(await p.locator('#alControls').isVisible());
    assert.deepEqual(errors,[]);
    console.log('Verified camera profiles, paired schedules, timing stress and keyboard selection.');
  }finally{await browser.close()}
})().catch(e=>{console.error(e);process.exitCode=1});
