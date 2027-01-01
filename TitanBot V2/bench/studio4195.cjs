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
    const [report]=await Promise.all([
      page.waitForEvent('popup'), $('a[href="/baseline/report.html"]').click()
    ]);
    report.on('pageerror',fail);
    await report.waitForLoadState();
    const saved=['C$1,395.74','1337.9 g','1870.1 g','C$2,003.67'];
    assert.deepEqual(await report.locator('.metrics b').allTextContents(),saved);
    assert.equal(await report.locator('#boards tr').count(),8);
    assert.equal(await report.locator('#summary tr').count(),12);
    await report.selectOption('#order','weight');
    await report.locator('#summary tr:first-child a').click();
    assert.ok(await report.locator('#drive .line').isVisible());
    await report.fill('#probe','0');
    await report.fill('#motor','56');
    assert.equal(await report.textContent('#robot'),'C$1,143.74');
    assert.equal(await report.textContent('#est'),'1377.9 g');
    await report.click('#reset');
    assert.deepEqual(await report.locator('.metrics b').allTextContents(),saved);
    const pdf=await report.request.get(await report.locator('a[href$=".pdf"]').evaluate(a=>a.href));
    assert.equal(pdf.headers()['content-type'],'application/pdf');
    assert.ok((await pdf.body()).equals(fs.readFileSync('compact4195/baseline/output/pdf/Compact-4195-baseline.pdf')));
    await report.close();
    await page.bringToFront();
    await tab('built');await snap('Assembly');
    await $('#qReverse').click();await page.waitForFunction(()=>+document.querySelector('#qStep').value<970);
    await $('#qHome').click();
    await slide('#qStep',370);await slide('#qStep',1000);
    await tab('feedback');await snap('Feedback');
    assert.match(await $('#afDesc').innerText(),/TMAG5273A1/);
    assert.ok(await $('#hubPanel').isVisible());
    assert.equal(await $('#hubPanel a').first().getAttribute('href'),'#wheel-pickup');
    await $('#hubReveal').click();await snap('Hall');
    assert.equal(await $('#hubReveal').getAttribute('aria-pressed'),'true');
    await tab('mount');
    const row=await $('#qChapter').evaluate(el=>Array.from(el.options).find(o=>o.text.includes('FL.PH · pull inboard')).value);
    await $('#qChapter').selectOption(row);
    const pose=await $('#qStep').inputValue();
    for(const face of ['socket','cover','cradle']){
      const button=$('#motorPanel button[value="'+face+'"]');
      await button.click();
      assert.equal(await button.getAttribute('aria-pressed'),'true');
      assert.equal(await $('#qStep').inputValue(),pose);
      assert.equal(await $('#qChapter').inputValue(),row);
      assert.ok(page.url().endsWith('#view-mount?face='+face));
      await snap('Motor-'+face);
    }
    await $('#qHome').click();
    await tab('tap');
    assert.match(await $('#afFacts').innerText(),/RCER71E226MWK1H03B/);
    for(const face of ['mark','signal','joints','mark']){
      const button=$('#akPanel button[value="'+face+'"]');
      // Verify draw calls, not just manifest entries. The original missing
      // end was present in the chassis but filtered out of this camera.
      const visible=await button.evaluate(async el=>{
        const {Mesh,Scene}=await import('/three.js');
        const begin=Scene.prototype.onBeforeRender;
        const prev=Mesh.prototype.onBeforeRender, seen=new Set();
        // Orbit changes can request an earlier draw before filtering completes.
        Scene.prototype.onBeforeRender=function(...args){
          seen.clear();return begin.apply(this,args);
        };
        Mesh.prototype.onBeforeRender=function(...args){
          seen.add(this.name);return prev.apply(this,args);
        };
        try{el.click();return [...seen]}finally{
          Mesh.prototype.onBeforeRender=prev;Scene.prototype.onBeforeRender=begin;
        }
      });
      for(const part of ['Harness/W048','Base/MG90D_pigtail_1_PWM2','AK_JAW_R_C1','AK_JAW_R_lead_VS','AK_JAW_R_lead_GND'])
        assert.ok(visible.includes(part),face+' missing '+part);
      for(const part of ['AK_JAW_R_seal','AK_JAW_R_CH2_seal'])
        assert.equal(visible.includes(part),face!=='joints',part);
      if(face==='mark')assert.ok(visible.includes('AK_JAW_R_mark_226')&&visible.includes('AK_JAW_R_mark_M2C'));
      if(face==='joints')assert.ok(visible.includes('AK_JAW_R_joint_VS')&&visible.includes('AK_JAW_R_joint_GND'));
      assert.equal(await button.getAttribute('aria-pressed'),'true');
      assert.equal(await $('#akPanel button[aria-pressed=true]').count(),1);
      await snap('Tap-'+face);
    }
    await tab('service');
    assert.equal(await $('#qLead option').count(),176);
    await $('#qPort').selectOption('JAW_R');await $('#qLead').selectOption({index:1});
    assert.match(await $('#qPath').innerText(),/AA01\.J6\.1.*JAW_R\.PWM2/);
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
    await $('#azList').getByText('Battery hatch',{exact:true}).click();
    await page.waitForFunction(()=>document.querySelector('#azPhoto').src.endsWith('hatchY11.png')&&document.querySelector('#azPhoto').naturalWidth===2400);
    await $('#azInspect').click();
    await page.waitForFunction(()=>location.hash==='#view-battery'&&!document.querySelector('#batPanel').hidden);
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
    assert.match(await $('#demoGearAngle').innerText(),/^[FR][LR] +[+-]?\d+\.\d{2}°/);
    assert.equal(await $('#demoPlay').innerText(),'Pause');
    await $('#demoPlay').click();
    assert.equal(await $('#demoPlay').innerText(),'Play');
    await $('#demoPlay').click();
    await snap('Drive');
    await $('[data-tab="wheel"]').click();
    await page.waitForFunction(()=>document.querySelector('#wheelTitle')?.innerText.length>0||document.querySelector('#wheelHint').innerText.includes('orbit'),null,{timeout:45000});
    for(const name of ['cutaway','exploded','mesh','animation']){
      await $('[data-wheel="'+name+'"]').click();await page.waitForTimeout(280);
      if(name==='cutaway')await slide('#wheelSlice',.5);
      if(name==='exploded')await slide('#wheelAt',503);
      if(name==='animation')for(const time of [0,3,10,15,21,29,36,41,44,50,56,61])await slide('#wheelAt',time*1000);
      await snap(name);
      assert.deepEqual(errors,[]);
    }
    await $('[data-tab="compact"]').click();await tab('built');
    assert.deepEqual(errors,[]);
    console.log('4195 studio passed');
  }finally{await browser.close()}
})().catch(e=>{console.error(e);process.exitCode=1});
