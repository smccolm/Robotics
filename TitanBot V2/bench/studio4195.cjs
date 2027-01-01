// Run from TitanBot V2 against lab.py. No hardware interface.
const {chromium}=require('playwright');
const assert=require('node:assert/strict');
const fs=require('node:fs');
(async()=>{
  const browser=await chromium.launch({headless:true,executablePath:process.env.CHROME_PATH||undefined,
    args:['--enable-unsafe-swiftshader']});
  try {
    const page=await browser.newPage({viewport:{width:1460,height:916}});
    const errors=[];
    function fail(e){console.error(e);errors.push(String(e))}
    page.on('pageerror',fail);
    page.on('console',e=>{if(e.type()==='error')fail(e.text().slice(0,240))});
    page.on('response',r=>{if(r.status()>=400)fail(r.url())});
    const $=s=>page.locator(s);
    const snap=async name=>{if(process.env.SHOTS)await page.screenshot({path:'.cache/q'+name+'.png'})};
    const slide=async(s,value)=>$(s).evaluate((el,n)=>{
      el.value=n;el.dispatchEvent(new Event('input',{bubbles:true}))
    },value);
    const tab=async key=>{
      await $('[data-af="'+key+'"]').click();
      await page.waitForSelector('[data-af="'+key+'"][aria-pressed="true"]',{state:'attached',timeout:15000});
      assert.deepEqual(errors,[]);
    };
    await page.goto(process.argv[2]||'http://127.0.0.1:8790/');
    await page.waitForFunction(()=>document.querySelector('#azPhoto').naturalWidth>0||document.querySelector('#afHint').innerText.includes('Unable'),null,{timeout:90000});
    assert.deepEqual(errors,[]);
    console.log('Gallery ready');
    await snap('Gallery');
    await tab('built');await snap('Assembly');
    await $('#qReverse').click();await page.waitForFunction(()=>+document.querySelector('#qStep').value<970);
    await $('#qHome').click();
    await slide('#qStep',370);await slide('#qStep',1000);
    await tab('feedback');await snap('Feedback');
    await tab('service');
    assert.equal(await $('#qLead option').count(),176);
    await $('#qPort').selectOption('FL-H');await $('#qLead').selectOption({index:1});
    await $('#qFocus').click();assert.match(await $('#qPath').innerText(),/FL.Hub/);await snap('Harness');
    await $('#qPort').selectOption('NT0');await $('#qLead').selectOption({index:1});
    assert.match(await $('#qPath').innerText(),/NT0\.1/);
    assert.match(await $('#qPath').innerText(),/Q01\.J2\.1/);
    await $('#qPort').selectOption('AA2');await $('#qLead').selectOption({index:1});
    assert.match(await $('#qPath').innerText(),/AA01\.J3\.1.*Socket post/);
    await tab('deck');
    const choices=await $('#pcbBoard option').evaluateAll(os=>os.map(o=>o.value));
    assert.equal(choices.length,18);
    for(const code of choices){
      await $('#pcbBoard').selectOption(code);await slide('#pcbSpread',650);
      assert.ok(await $('#pcbLayers button').count()>=2,code);
      if(code==='AX')await snap('Board');
    }
    console.log('All boards',choices.join(' '));
    await tab('studio');
    await $('#azBoard').selectOption('HA');
    await page.waitForFunction(()=>document.querySelector('#azPhoto').src.endsWith('cardHA.png')&&document.querySelector('#azPhoto').naturalWidth>0);
    await $('#azInspect').click();
    await page.waitForFunction(()=>document.querySelector('#pcbBoard').value==='HA');
    for(const k of ['controller','camera','mount','drivers','imu','plugs','reservoir','power','entry','cooler','feed','under','guard','tap','heat','timing','sonar','scope'])await tab(k);
    const socket=page.waitForEvent('websocket',ws=>ws.url().endsWith('/af-sim'));
    await tab('drive');
    await page.waitForFunction(()=>document.querySelector('#dualLive').textContent.includes('Hub'));
    await snap('Live');
    const reset=(await socket).waitForEvent('framereceived',frame=>JSON.parse(frame.payload).t<.35);
    await $('#afReset').click();
    await reset;
    await page.waitForFunction(()=>document.querySelector('#afArm').innerText==='Jaws checked');
    await $('#afArm').click({timeout:12000});
    await page.waitForFunction(()=>document.querySelector('#afArm').innerText==='Arm');
    await $('#afArm').click({timeout:12000});
    await page.waitForFunction(()=>document.querySelector('#afStatus').innerText.includes('Armed'));
    const initial=await $('#dualLive').textContent();
    await page.keyboard.down('w');
    await page.waitForFunction(value=>{
      const now=document.querySelector('#dualLive').textContent;
      const counts=now.match(/-?\d+/g)||[];
      return now!==value&&counts.length===8&&counts.every(n=>Number(n)>0);
    },initial,{timeout:9000});
    await page.keyboard.up('w');
    await $('#afStop').click();
    console.log('Live motion',await $('#dualLive').textContent());
    await $('[data-tab="demo"]').click();
    await $('#demoPivot').click();
    await page.waitForTimeout(900);
    assert.match(await $('#demoWheels').innerText(),/\d+ \/ -?\d+/);
    await snap('Drive');
    await $('[data-tab="wheel"]').click();
    await page.waitForFunction(()=>document.querySelector('#wheelTitle')?.innerText.length>0||document.querySelector('#wheelHint').innerText.includes('orbit'),null,{timeout:45000});
    for(const name of ['cutaway','exploded','mesh','animation']){
      await $('[data-wheel="'+name+'"]').click();await page.waitForTimeout(280);
      if(name==='cutaway')await slide('#wheelSlice',.5);
      if(name==='exploded')await slide('#wheelAt',503);
      if(name==='animation')for(const time of [0,3,81,83,86,89,92,95,97,99])await slide('#wheelAt',time*1000);
      await snap(name);
      assert.deepEqual(errors,[]);
    }
    await $('[data-tab="compact"]').click();await tab('built');
    assert.deepEqual(errors,[]);
    console.log('4195 studio passed');
  }finally{await browser.close()}
})().catch(e=>{console.error(e);process.exitCode=1});
