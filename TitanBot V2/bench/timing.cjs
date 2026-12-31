const {chromium}=require('playwright');
const assert=require('node:assert/strict');
const fs=require('node:fs');
fs.mkdirSync('.cache',{recursive:true});
(async()=>{
  const browser=await chromium.launch({headless:true,executablePath:process.env.CHROME_PATH||undefined,
    args:['--enable-unsafe-swiftshader']});
  try{
    const p=await browser.newPage({viewport:{width:1440,height:976}});
    const errors=[];
    p.on('pageerror',e=>errors.push(e.message));
    p.on('console',e=>{if(e.type()==='error')errors.push(e.text().slice(0,220))});
    p.on('response',r=>{if(r.status()>=400)errors.push(r.url())});
    const el=id=>p.locator('#ax'+id);
    const click=k=>p.locator('[data-af="'+k+'"]').click();
    const snap=async name=>{
      await p.waitForTimeout(140);
      await p.locator('#afStage').screenshot({path:'.cache/'+name+'.png'});
    };
    const move=(id,t)=>el(id).evaluate((s,t)=>{s.value=t;s.dispatchEvent(new Event('input'))},t);
    const files=['software','compact'].map(k=>JSON.parse(fs.readFileSync('results/ax-'+k+'.json')));
    await p.goto('http://127.0.0.1:'+(process.env.TITAN_PORT||8790)+'/#control-timing');
    await el('Panel').waitFor();
    await p.waitForFunction(()=>document.getElementById('axCase').value==='after');
    assert.match(await el('Before').innerText(),/Still enabled/);
    assert.match(await el('After').innerText(),/Cut at 9.340 ms/);
    await snap('pulseAY');
    await el('Variant').selectOption('0');
    await el('Case').selectOption('silent');
    assert.match(await el('Before').innerText(),/Cut at 24.820 ms/);
    await el('Variant').selectOption('1');
    assert.match(await el('Before').innerText(),/Cut at 9.820 ms/);
    await p.screenshot({path:'.cache/ax-screen.png',fullPage:true});
    for(const name of Object.keys(files[1].examples)){
      await el('Case').selectOption(name);
      for(const phase of [0,19]){
        await move('Phase',phase);
        assert.equal(await el('Offset').innerText(),phase*50+' µs');
        for(const [i,id] of ['Before','After'].entries()){
          const r=files[i].examples[name][phase];
          const cuts=r.events.filter(([,k])=>k==='EN'||k==='OE').map(e=>e[0]);
          for(const t of new Set([...cuts,...cuts.map(c=>Math.max(0,c-1)),r.end_us])){
            await move('Time',t);
            const current=k=>r.events.filter(([at,key])=>at<=t&&key===k).at(-1)[2];
            assert.match(await el(id).innerText(),new RegExp('EN '+current('EN')+' .*OE '+current('OE')));
          }
        }
      }
    }
    await el('Case').selectOption('first');
    await snap('ax-first');
    await el('Case').selectOption('masked');
    assert.match(await el('After').innerText(),/Cut at/);
    await el('Analog').click();
    await el('Gate').waitFor();
    const volts=JSON.parse(fs.readFileSync('results/ay-scope.json'));
    for(const [key,v] of Object.entries(volts)){
      await el('Gate').selectOption(key);
      for(const [id,threshold] of [['Before','sleep_ns'],['After','oe_ns']]){
        const value=await el(id).innerText(),cut=v[threshold];
        assert.ok(value.includes(cut==null?'Limit missed':cut.toFixed(1)+' ns'));
      }
      await move('Time',v.ns.length-1);
      assert.equal(await el('Stamp').innerText(),v.ns.at(-1)+' ns');
    }
    await el('Gate').selectOption('heavy');
    await move('Time',108);
    await snap('gateAY');
    await el('Digital').click();
    await el('Back').click();
    assert.ok(await el('Chart').isHidden());
    await p.click('#awTiming');
    assert.ok(await el('Chart').isVisible());
    await el('Case').selectOption('readback');
    await move('Phase',0);await move('Time',11600);
    await p.setViewportSize({width:390,height:844});
    await snap('ax-mobile');
    const box=await el('Plot').boundingBox();
    await p.mouse.click(box.x+2,box.y+80);
    assert.equal(await el('Time').inputValue(),'0');
    assert.ok(await p.evaluate(()=>document.documentElement.scrollWidth<=innerWidth));
    await el('Analog').click();
    await el('Gate').selectOption('shift');
    await snap('ay-mobile');
    assert.match(await el('Before').innerText(),/Limit missed/);
    assert.ok(await p.evaluate(()=>document.documentElement.scrollWidth<=innerWidth));
    await click('built');
    assert.ok(await el('Panel').isHidden());
    await p.setViewportSize({width:1440,height:976});
    await p.goto('http://127.0.0.1:'+(process.env.TITAN_PORT||8790)+'/#clock-loss');
    const bb=id=>p.locator('#bb'+id);
    await bb('Choices').waitFor();
    assert.match(await el('Before').innerText(),/0.579 ms late/);
    assert.match(await el('After').innerText(),/0.230 ms early/);
    assert.equal(await el('Study').getAttribute('href'),'/Reset.md');
    assert.equal(await el('Data').getAttribute('href'),'/bb-watchdog.csv');
    await snap('bb-clock');
    const datasets=['initial','watchdog'].map(name=>{
      const [keys,...rows]=fs.readFileSync('results/bb-'+name+'.csv','utf8').trim().split(/\r?\n/);
      const cols=keys.split(',');
      return rows.map(line=>Object.fromEntries(line.split(',').map((v,i)=>[cols[i],i?Number(v):v])));
    });
    await bb('Rate').selectOption('136000');
    await bb('Delay').selectOption('40');
    for(const name of await bb('Case').locator('option').evaluateAll(options=>options.map(o=>o.value))){
      await bb('Case').selectOption(name);
      for(const t of [0,990]){
        await bb('Phase').evaluate((s,n)=>{s.value=n;s.dispatchEvent(new Event('input'))},t);
        assert.equal(await bb('Offset').innerText(),t+' µs');
        for(const [i,id] of ['Before','After'].entries()){
          const row=datasets[i].find(r=>!r.lag_us&&r.case===name&&r.phase_us===t&&r.rc_hz===136000&&r.pad_delay_us===40);
          const panel=await el(id).innerText();
          for(const [label,key,none] of [['Reset','reset_us','No reset'],['Off','release_us','No release']]){
            const value=row[key];
            assert.ok(panel.includes(value<0?none:label+' '+(value/1000).toFixed(3)+' ms'),name+' '+panel);
          }
        }
      }
    }
    await bb('Case').selectOption('pads');
    await bb('Volts').click();
    assert.equal(await el('Gate').inputValue(),'reset_held');
    assert.equal(await el('Data').getAttribute('href'),'/bb-receivers.csv');
    for(const [name,v] of Object.entries(JSON.parse(fs.readFileSync('results/bb-scope.json')))){
      await el('Gate').selectOption('reset_'+name);
      for(const [id,key] of [['Before','sleep_ns'],['After','oe_ns']]){
        const msg=v[key]==null?'Limit missed':v[key].toFixed(1)+' ns';
        assert.ok((await el(id).innerText()).includes(msg));
      }
    }
    await el('Gate').selectOption('reset_release');await move('Time',46);
    await snap('bb-release');
    await el('Clock').click();
    await p.setViewportSize({width:390,height:844});
    await bb('Case').selectOption('expiry');
    await snap('bb-mobile');
    assert.ok(await p.evaluate(()=>document.querySelector('#axHeading').getBoundingClientRect().top>
      document.querySelector('#afBar').getBoundingClientRect().bottom));
    assert.ok(await p.evaluate(()=>document.documentElement.scrollWidth<=innerWidth));
    await bb('Volts').click();
    assert.equal(await el('Gate').inputValue(),'reset_release');
    await el('Digital').click();
    assert.equal(await el('Study').getAttribute('href'),'/Pulse.md');
    assert.ok(await bb('Choices').isHidden());
    assert.deepEqual(errors,[]);
    console.log('Three builds, two RTC configurations, 15 timing scenarios, ten clock failures, 15 receiver tests, pin transitions at two offsets, deep link, switching and narrow view passed.');
  }finally{await browser.close()}
})().catch(e=>{console.error(e);process.exitCode=1});
