// Check AS connector inspection and assembly tips in the local lab.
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
      await p.screenshot({path:'.cache/ag-as-'+name+'.png',fullPage:true});
    };
    const el=id=>p.locator('#'+id);
    const text=id=>el(id).innerText();
    const view=key=>p.locator('[data-af="'+key+'"]').click();
    const wait=predicate=>p.waitForFunction(predicate,null,{timeout:18000});
    await p.goto(site+'/#connectors');
    await el('asPanel').waitFor();
    const mode=k=>p.locator('[data-as="'+k+'"]').click();
    const data=JSON.parse(require('node:fs').readFileSync('results/as-fit.json','utf8'));
    assert.equal(await el('asPort').inputValue(),'RR');
    await shot('plug');
    let count=0;
    for(const [ref,row] of Object.entries(data.ports)){
      await el('asPort').selectOption(ref);
      assert.equal(await text('asSide'),(row.side===1?'Upper':'Lower')+' face · '+row.pins.length+' ways');
      assert.ok((await text('asNear')).includes(row.gap.toFixed(3)));
      for(const [ix,r] of row.pins.entries()){
        await el('asPin').selectOption(String(ix));
        assert.equal(await el('asPin').locator('option:checked').textContent(),(ix+1)+' · '+r.net);
        assert.equal((await text('asWire')).replace(/ +/g,' '),ref+'.'+(ix+1)+' → '+r.end+' / '+r.awg+' AWG');
        if(['FL','FR','RL','RR'].includes(ref)){
          const upper=(ref[1]==='L')===(ix===0);
          assert.ok((await text('asTab')).includes((upper?'upper':'lower')+' motor tab'));
        }else assert.ok(await el('asTab').isHidden());
        count++;
      }
    }
    assert.equal(count,29);
    await el('asPort').selectOption('ENCR');
    await mode('contacts');
    await el('asPin').selectOption('2');
    await shot('contacts');
    await el('asPlay').click();
    await wait(()=>document.getElementById('asPosition').textContent==='5.50 mm');
    assert.equal(await text('asProgress'),'0.55 mm clear of rim');
    await shot('lift');
    await el('asPlay').click();
    await wait(()=>document.getElementById('asPosition').textContent==='0.00 mm');
    await el('asTravel').press('ArrowRight');
    assert.equal(await text('asPosition'),'0.01 mm');
    await el('asTravel').press('Home');
    assert.equal(await text('asProgress'),'Seated');
    await el('asPort').selectOption('CAM');
    await mode('pockets');
    assert.equal(await el('asPort').inputValue(),'RR');
    assert.ok(await el('asLimit').isHidden());
    assert.ok(await el('asPlay').isHidden());
    await shot('pocket');
    await el('asPort').selectOption('RL');
    assert.ok((await text('asGuide')).includes('0.588'));
    await el('asPort').selectOption('FAN');
    assert.ok(await el('asLimit').isVisible());
    assert.match(await text('asNear'),/Monitor board/);
    await view('mount');
    await el('ahSight').click();
    await el('ahPlaySlot').click();
    assert.equal(await text('ahFootGap'),'Foot -0.010 mm');
    await el('ahReseat').click();
    assert.equal(await text('ahRoofGap'),'Roof 0.090 mm');
    assert.ok(await el('asPanel').isHidden());
    for(const ref of ['FL','FR','RR','RL']){
      await el('ahStation').selectOption(ref);
      await el('ahPlug').click();
      assert.equal(await el('asPort').inputValue(),ref);
      assert.match(await text('asWire'),new RegExp('^'+ref+'[.]1 → '+ref+'[.]A'));
      if(ref==='FL')assert.match(await text('asWrong'),/FR and CAM/);
      await el('asMount').click();
      assert.equal(await el('ahStation').inputValue(),ref);
      assert.ok(await el('ahPlaySlot').isVisible());
    }
    await view('plugs');
    await el('asPort').selectOption('FR');
    await el('asMount').click();
    assert.equal(await el('ahStation').inputValue(),'FR');
    await view('plugs');
    await p.setViewportSize({width:393,height:852});
    await el('asPort').selectOption('FL');
    await mode('housing');
    await shot('phone');
    assert.ok(await p.evaluate(()=>document.documentElement.scrollWidth<=window.innerWidth));
    await view('built');
    assert.deepEqual(errors,[]);
    console.log('10 ports, 29 contacts, release, seating, pocket inspection, gearbox alignment and phone controls passed.');
  }finally{await browser.close()}
})().catch(e=>{console.error(e);process.exitCode=1});
