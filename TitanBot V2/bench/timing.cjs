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
    assert.deepEqual(errors,[]);
    console.log('Three builds, 15 timing scenarios, seven receiver tests, pin transitions at two offsets, deep link, switching and narrow view passed.');
  }finally{await browser.close()}
})().catch(e=>{console.error(e);process.exitCode=1});
