const {chromium}=require('playwright');
const assert=require('node:assert/strict');
const fs=require('node:fs');
fs.mkdirSync('.cache',{recursive:true});
(async()=>{
  const browser=await chromium.launch({headless:true,executablePath:process.env.CHROME_PATH||undefined,
    args:['--enable-unsafe-swiftshader']});
  try{
    const p=await browser.newPage({viewport:{width:1440,height:960}});
    const errors=[];
    p.on('pageerror',e=>{errors.push(e.message);console.error(e.message)});
    p.on('console',e=>{if(e.type()==='error')errors.push(e.text().slice(0,220))});
    p.on('response',r=>{if(r.status()>=400)errors.push(r.url())});
    const el=id=>p.locator('#'+id);
    const select=k=>p.locator('[data-ba="'+k+'"]').click();
    const snap=async name=>{
      await p.waitForTimeout(175);
      await el('compact').screenshot({path:'.cache/ba-'+name+'.png'});
    };
    const url='http://127.0.0.1:'+(process.env.TITAN_PORT||8790)+'/';
    await p.goto(url+'#servo-input');
    await el('baPanel').waitFor();
    assert.match(await el('baStage').textContent(),/Tighten VS/);
    await snap('pair');
    await select('jaw');
    await snap('jaw');
    await el('baShell').click();
    assert.equal(await el('baShell').getAttribute('aria-pressed'),'true');
    await el('baShell').click();
    for(const [pose,stage] of [[0,'Feed'],[345,'VS'],[470,'Move to GND'],[595,'GND'],[870,'Seat'],[1000,'Solder']]){
      if(pose===470)await el('baStep').evaluate(node=>{
        node.value=470;node.dispatchEvent(new Event('input',{bubbles:true}));
      });
      else await p.locator('[data-pose="'+pose+'"]').click();
      assert((await el('baStage').textContent()).includes(stage));
    }
    await snap('seat');
    await el('baPlay').click();
    await p.waitForTimeout(600);
    await el('baPlay').click();
    assert(+await el('baStep').inputValue()>0&&+await el('baStep').inputValue()<500);
    await select('block');
    assert.match(await el('baValues').textContent(),/1.2288/);
    assert(!await el('baControls').isVisible());
    await snap('block');
    await select('form');
    assert.match(await el('baValues').textContent(),/1.10/);
    await snap('gauge');
    await el('baTrace').click();
    assert.equal(await el('azLead').inputValue(),'AA2.1');
    await p.locator('[data-end="B"]').click();
    assert.match(await el('azJoint').textContent(),/BA_bar_1/);
    await el('azEntry').click();
    await p.setViewportSize({width:390,height:844});
    await select('pair');
    await snap('mobile');
    assert(await p.evaluate(()=>{
      const box=k=>document.getElementById(k).getBoundingClientRect();
      return box('afBar').bottom<=box('afView').top&&box('afView').height>220;
    }));
    const urls=await p.locator('#baLinks a').evaluateAll(as=>as.map(a=>a.href));
    for(const u of urls)assert((await p.request.get(u)).ok(),u);
    assert.deepEqual(errors,[]);
    console.log('Checked pair, clamp, obstructed and gauge views, six stages, replay, wiring and',urls.length,'downloads');
  }finally{await browser.close()}
})().catch(e=>{console.error(e);process.exitCode=1});
