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
    p.on('pageerror',e=>errors.push(e.message));
    p.on('console',e=>{if(e.type()==='error')errors.push(e.text().slice(0,220))});
    p.on('response',r=>{if(r.status()>=400)errors.push(r.url())});
    const el=id=>p.locator('#'+id);
    const tab=k=>p.locator('[data-af="'+k+'"]').click();
    const snap=async name=>{
      await p.waitForTimeout(200);
      await el('compact').screenshot({path:'.cache/'+name+'.png'});
    };
    const url='http://127.0.0.1:'+(process.env.TITAN_PORT||8790)+'/';
    await p.goto(url+'#compact-studio');
    await el('azPanel').waitFor();
    const proof=JSON.parse(fs.readFileSync('results/az-check.json'));
    const spacing=JSON.parse(fs.readFileSync('results/ba-spacing.json'));
    const pins=JSON.parse(fs.readFileSync('results/bc-paths.json'));
    const proof2=JSON.parse(fs.readFileSync('results/ba-solids.json'));
    assert.equal(proof2.step,proof.step);
    const buttons=p.locator('#azList button');
    assert.equal(await buttons.count(),19);
    const names=new Set();
    for(let i=0;i<19;i++){
      await buttons.nth(i).click();
      const info=await el('azPhoto').evaluate(async im=>{await im.decode();return [im.src,im.naturalWidth,im.naturalHeight]});
      assert.deepEqual(info.slice(1),[2400,1600]);
      names.add(info[0]);
      if(i===0)await snap('az-studio');
    }
    assert.equal(names.size,19);
    await el('azNext').click();
    assert.match(await el('azIndex').textContent(),/^01/);
    await el('azCanvas').press('ArrowRight');
    await el('azIn').click();
    assert.equal(await el('azFit').textContent(),'150%');
    await el('azFit').click();
    await buttons.filter({hasText:'Controller'}).click();
    assert.match(await el('azPhoto').getAttribute('src'),/controllerB10/);
    await el('azInspect').click();
    await p.waitForSelector('[data-af="controller"][aria-pressed="true"]');
    assert.match(await el('afDesc').textContent(),/N16R8/);
    await snap('controller-orbit');
    await tab('tap');
    await el('akFace').click();
    assert.match(await el('akNote').textContent(),/Seal hidden/);
    await snap('servo-exits');
    await tab('studio');
    await buttons.filter({hasText:'Host leads'}).click();
    assert.match(await el('azPhoto').getAttribute('src'),/hostBD/);
    await el('azInspect').click();
    await el('bdFit').waitFor();
    assert.equal(await el('azLead').inputValue(),'AA1.1');
    assert.ok((await el('bdPhase').boundingBox()).width>=115);
    await snap('bd-host');
    const access=JSON.parse(fs.readFileSync('results/bd-access.json'));
    for(const phase of ['before plugs','after plugs','loose deck','on chassis']){
      await el('bdPhase').selectOption(phase);
      for(const d of [2,3,5.5]){
        await el('bdDiameter').selectOption(String(d));
        for(let i=1;i<=5;i++){
          await el('bdPins').locator('button').nth(i-1).click();
          const name='AA1.'+i;
          const row=access.tools.find(r=>r[0]===name&&r[1]===phase&&r[2]===d);
          assert.equal(await el('azLead').inputValue(),name);
          assert.equal((await el('bdVerdict').textContent()).startsWith('Clear'),Boolean(row[3]));
        }
        if(d===2)await snap('bd-'+phase.replace(' ','-'));
      }
    }
    await el('bdShow').click();
    assert.equal(await el('bdFit').isVisible(),false);
    assert.equal(await el('azLead').inputValue(),'AA1.5');
    await tab('studio');
    await buttons.filter({hasText:'Motor tabs'}).click();
    await el('azInspect').click();
    assert.equal(await el('azLead').inputValue(),'FL1');
    const end=side=>p.locator('[data-end="'+side+'"]');
    await end('B').click();
    await snap('az-motor');
    assert.equal(await el('azLead').locator('option').count(),73);
    for(const [tag,row] of Object.entries(proof.wires)){
      await el('azLead').selectOption(tag);
      const circuit=pins.leads[tag];
      assert.deepEqual(await el('bcPath').locator('div').allTextContents(),circuit.paths.map(r=>r.a+' ↔ '+r.b));
      assert.equal(await el('bcReturn').isVisible(),circuit.open_masked);
      assert.equal(await el('bcPeers').isVisible(),circuit.hidden_peers.length>0&&!tag.startsWith('W00'));
      assert((await el('baLeadCheck').textContent()).includes(' '+proof2.counts[tag]+' nearby'));
      await el('baNear').click();
      const gap=spacing.nearest[tag];
      assert.equal(await el('baMeasure').locator('.dimension').textContent(),gap.gap_mm.toFixed(4)+' mm');
      assert.equal(await el('afTitle').textContent(),tag+'  /  '+gap.other);
      assert((await el('azJoint').textContent()).includes(gap.gap_mm.toFixed(4)));
      if(['Q0A','AA2.1','FL1','W001'].includes(tag))await snap('ba-space-'+tag);
      for(const s of ['A','B']){
        await end(s).click();
        assert.equal(await el('afTitle').textContent(),tag+'  /  '+row.net);
        assert.equal(await end(s).locator('span').textContent(),row[s==='A'?'start':'end']);
        assert.equal(await el('azJoint').textContent(),row[s==='A'?'from_parts':'to_parts'].join(' → '));
      }
    }
    await el('bcJump').click();
    assert.equal(await el('azLead').inputValue(),'AA2.2');
    const height=await el('afStage').boundingBox();
    assert.ok(height.height<=960);
    for(const [key,...rest] of pins.kelvin){
      await el('bcCase').selectOption(key);
      const drive=pins.currents.find(r=>r[0]===key&&r[1]==='Even'&&r[2]===5.22);
      for(const [i,id] of ['bcLogic','bcPower'].entries()){
        await el(id).click();
        assert.equal(await el('azLead').inputValue(),i?'AA2.2':'AA1.1');
        assert.equal(await el(id).locator('strong').innerText(),drive[4+i].toFixed(3)+' A');
        assert.equal(await el(id).locator('small').innerText(),rest[5+i].toFixed(3)+' mΩ');
      }
      if(key==='AA2.2 open')await snap('bc-returns');
    }
    for(const path of ['bc-worksheet.csv','Harness.md','bc-current.csv','bc-kelvin.csv','bc-hidden.csv','bd-access.json','bd-heat.csv','bd-bores.csv','bd-lap.csv','bd-seat.csv','bd-tool.csv','bd-form.csv','compact/host-leads.csv','compact/BD02.stl','compact/BD02.step','compact/Host.md']){
      const response=await p.request.get(url+path);
      assert.equal(response.status(),200);
    }
    await el('azReturn').click();
    for(const net of ['VS','VOUT','PACK']){
      await el('afNet').selectOption(net);
      const text=await el('afPins').textContent();
      assert.equal(text.includes('PAN.VS'),net==='VOUT');
      assert.equal(text.includes('PCA.VS'),net==='VS');
      assert.equal(text.includes('XF.PACK'),net==='PACK');
    }
    await tab('built');await tab('studio');await tab('service');
    assert.equal(await el('azLead').inputValue(),'');
    await el('azLead').selectOption('W049');
    await snap('az-route');
    await tab('studio');
    for(const [width,height] of [[1280,720],[390,844]]){
      await p.setViewportSize({width,height});
      await el('azPrev').click();
      await snap('az-width-'+width);
      const sizes=await p.evaluate(()=>{
        const rect=id=>document.getElementById(id).getBoundingClientRect();
        return [rect('afBar').bottom,rect('azCanvas').top,rect('azCanvas').height,rect('azTools').right,rect('afStage').right];
      });
      assert(sizes[1]>=sizes[0]&&sizes[2]>200&&sizes[3]<=sizes[4],JSON.stringify(sizes));
    }
    await p.goto(url+'#servo-returns');
    await el('bcReturn').waitFor();
    assert.equal(await el('azLead').inputValue(),'AA2.2');
    await el('bcCase').selectOption('AA2.2 open');
    await el('bcLogic').click();
    await el('bcCheck').screenshot({path:'.cache/bc-mobile.png'});
    assert.ok(await p.evaluate(()=>document.documentElement.scrollWidth<=innerWidth));
    await p.goto(url+'#host-leads');
    await el('bdFit').waitFor();
    await el('bdHeat').locator('summary').click();
    const peaks=el('bdPeaks').locator('strong');
    assert.deepEqual(await peaks.allTextContents(),['72.8 °C','67.9 °C']);
    await el('bdSink').selectOption('400');
    await el('bdPad').selectOption('25');
    assert.equal(await peaks.nth(1).textContent(),'Over 105 °C');
    await el('bdHeat').screenshot({path:'.cache/bd-heat.png'});
    await el('bdDuration').selectOption('1s');
    assert.equal(await peaks.nth(1).textContent(),'84.2 °C');
    await el('bdStart').selectOption('25');
    assert.equal(await peaks.nth(1).textContent(),'44.1 °C');
    assert.ok(await p.evaluate(()=>document.documentElement.scrollWidth<=innerWidth));
    assert.deepEqual(errors,[]);
    console.log(names.size,'renders,',proof.endpoints,'terminal selections, 72 closest jacket views, 73 paths, five return conditions, 60 tool approaches, return heating, 3 viewport sizes');
  }finally{await browser.close()}
})().catch(e=>{console.error(e);process.exitCode=1});
