// Exercise the same layers through the inspector, Blender gallery and driving scenes.
const {chromium}=require('playwright');
const assert=require('node:assert/strict');
const fs=require('node:fs');
const read=name=>JSON.parse(fs.readFileSync('compact4195/studio/compact-'+name+'.json','utf8'));
const cards=read('cards'),designs={AF01:read('pcb'),...cards.boards};
const specs=Object.fromEntries(Object.entries(designs).map(([id,b])=>[id,b.layers.map(
  l=>({name:l.name,z:l.z,count:l.parts.length}))]));
const installed={AF01:'AF01',...Object.fromEntries(Object.entries(cards.mounts).map(([key,[id]])=>[key,id]))};
fs.mkdirSync('.cache',{recursive:true});
(async()=>{
  const browser=await chromium.launch({headless:true,executablePath:process.env.CHROME_PATH||undefined,
    args:['--enable-unsafe-swiftshader']});
  try{
    const page=await browser.newPage({viewport:{width:1460,height:940}});
    const errors=[],el=id=>page.locator('#'+id);
    page.on('pageerror',e=>errors.push(e.message));
    page.on('console',e=>{if(e.type()==='error')errors.push(e.text().slice(0,220))});
    page.on('response',r=>{if(r.status()>=400)errors.push(r.url())});
    await page.goto('http://127.0.0.1:'+(process.env.TITAN_PORT||8790)+'/#view-deck?board=AGL');
    await page.waitForSelector('#pcbPanel[data-ready=true]');
    assert.equal(await el('pcbBoard').inputValue(),'AGL');
    await page.evaluate(async()=>{
      const T=await import('/three.js'),before=T.Scene.prototype.onBeforeRender;
      T.Scene.prototype.onBeforeRender=function(r,s,c,...args){
        if(r.domElement.parentElement?.id==='afView')window.cardScene=s;
        before.call(this,r,s,c,...args);
      };
      window.cardRefs={};
    });
    const choose=id=>el('pcbBoard').selectOption(id);
    const snap=name=>page.screenshot({path:'.cache/pcb-'+name+'.png'});
    for(const [id,expected] of Object.entries(specs)){
      await choose(id);
      assert.equal(await el('pcbMonitor').isVisible(),id==='N01');
      if(id==='N01'){
        await el('pcbMonitor').locator('summary').click();
        assert.deepEqual(await el('pcbCases').locator('.selected td').allTextContents(),
          ['35 µm','6.455 mΩ','0.045 mΩ']);
        assert.match(await el('pcbLimits').textContent(),/35 µm.*6\.5 mΩ.*85 °C/);
        for(const side of ['F.Cu','B.Cu'])
          assert.match(await page.locator('[data-layer="'+side+'"]').textContent(),/0\.035 mm/);
        await snap('N01');
        await el('pcbMonitor').locator('summary').click();
      }
      if(['AA01','B56'].includes(id))await snap(id);
      await page.evaluate(({id,expected})=>{
        const root=window.cardScene.getObjectByName(id+' stack');
        const groups=root.children.filter(o=>o.isGroup);
        if(!root.visible||groups.length!==expected.length)throw Error('Incomplete stack '+id);
        window.cardRefs[id]=groups.map((g,i)=>{
          const ref=expected[i];
          if(!g.visible||g.name!==ref.name||g.position.z!==ref.z||g.children.length!==ref.count)
            throw Error(id+' '+ref.name+' missing or displaced');
          return g.children.map(m=>m.geometry);
        });
        const spread=document.getElementById('pcbSpread');
        const span=()=>groups[0].position.z-groups.at(-1).position.z;
        let prev=span();
        for(const v of [450,1000]){
          spread.value=v;
          spread.dispatchEvent(new Event('input'));
          if(span()<=prev||!groups.every((g,i)=>!i||g.position.z<groups[i-1].position.z))
            throw Error(id+' slider order');
          prev=span();
        }
      },{id,expected});
      if(id==='AGL')await snap('spread-AGL');
      if(id==='AGL'||id==='AA01'){
        await el('pcbNet').selectOption({index:1});
        assert(await el('pcbTrace').textContent());
      }
      await page.locator('[data-layer="F.Cu"]').click();
      assert(await el('pcbSpread').isDisabled());
    }
    for(const [tab,boards] of [['power',['AGL','AGS','B56','N01']],['entry',['AA01','AGS']]]){
      await page.locator('[data-af="'+tab+'"]').click();
      const links=page.locator('#pcbShortcuts a');
      assert.deepEqual(await links.allTextContents(),boards);
      await links.first().click();
      await el('pcbBoard').waitFor();
      assert.equal(await el('pcbBoard').inputValue(),boards[0]);
    }
    await choose('AGS');
    await el('pcbPlay').click();
    await page.waitForFunction(()=>+document.getElementById('pcbSpread').value>50);
    await el('pcbPhoto').click();
    await el('azBoard').waitFor();
    assert.equal(await el('azBoard').inputValue(),'AGS');
    for(const id of Object.keys(specs)){
      await el('azBoard').selectOption(id);
      const dims=await el('azPhoto').evaluate(async img=>{
        await img.decode();return [img.getAttribute('src'),img.naturalWidth,img.naturalHeight];
      });
      assert.deepEqual(dims,['/studio/'+(id==='AF01'?'pcbAF':'card'+id)+'.png',2400,1600]);
    }
    await el('azBoard').selectOption('AA01');
    await el('azNext').click();
    assert.notEqual(await el('azBoard').inputValue(),'AA01');
    await el('azPrev').click();
    await el('azInspect').click();
    await el('pcbBoard').waitFor();
    assert.equal(await el('pcbBoard').inputValue(),'AA01');
    await page.locator('[data-layer="In1.Cu"]').click();
    const check=async()=>{
      const live=await page.evaluate(({specs,z})=>{
        const seen={};
        window.cardScene.traverseVisible(obj=>{
          const id=obj.userData.card;
          if(!id)return;
          if(seen[obj.name])throw Error('Duplicate '+obj.name);
          seen[obj.name]=id;
          const base=id==='AF01'?obj:obj.children[0];
          const groups=base.children.filter(o=>o.isGroup);
          if(!base.visible||groups.length!==specs[id].length)throw Error('Incomplete '+obj.name);
          groups.forEach((g,i)=>{
            const l=specs[id][i];
            if(!g.visible||g.name!==l.name||Math.abs(g.position.z-l.z-(id==='AF01'?z:0))>1e-6||
              g.children.length!==l.count||g.children.some((m,j)=>!m.visible||m.geometry!==window.cardRefs[id][i][j]))
              throw Error(obj.name+' differs on '+l.name);
          });
        });
        return seen;
      },{specs,z:read('display').deckZ});
      assert.deepEqual(live,installed);
    };
    await page.locator('[data-af="built"]').click();
    await check();
    await page.evaluate(()=>location.hash='drive-demo');
    await el('demoPanel').waitFor();
    await el('demoAt').evaluate(e=>{e.value=110;e.dispatchEvent(new Event('input'))});
    await check();
    await page.evaluate(()=>location.hash='live-drive');
    await page.waitForSelector('[data-af="drive"][aria-pressed="true"]');
    await check();
    await page.setViewportSize({width:390,height:844});
    await page.evaluate(()=>location.hash='view-deck?board=AA01');
    await el('pcbBoard').waitFor();
    await choose('B56');
    assert(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth));
    assert((await el('pcbSpread').boundingBox()).width>115);
    await snap('B56-phone');
    assert.deepEqual(errors,[]);
    console.log('All '+Object.keys(specs).length+' PCB stacks and Studio portraits checked. All '+
      Object.keys(installed).length+' installations share inspector geometry in Assembly, Drive demo and Live drive.');
  }finally{await browser.close()}
})().catch(e=>{console.error(e);process.exitCode=1});
