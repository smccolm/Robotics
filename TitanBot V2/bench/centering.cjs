// Run against a local lab with Playwright. The actual exported STL must render.
const {chromium}=require('playwright');
const assert=require('node:assert/strict');
require('node:fs').mkdirSync('.cache',{recursive:true});

(async()=>{
  const browser=await chromium.launch({executablePath:process.env.CHROME_PATH||undefined,
    headless:true,args:['--enable-unsafe-swiftshader']});
  try{
    const p=await browser.newPage({viewport:{width:1440,height:990}});
    const errors=[],loaded=[];
    p.on('pageerror',e=>errors.push(e.message));
    p.on('response',r=>{
      if(r.status()>=400)errors.push(r.status()+' '+r.url());
      if(r.url().endsWith('/AH06.stl'))loaded.push(r.status());
    });
    const el=id=>p.locator('#ah'+id),click=id=>el(id).click(),read=id=>el(id).innerText();
    const move=t=>el('Time').evaluate((s,t)=>{
      s.value=t;s.dispatchEvent(new Event('input'));
    },t);
    // Capture the active WebGL view, including its overlays, for the guide.
    const plate=async name=>{
      await p.evaluate(()=>scrollTo(0,0));
      const b=await p.locator('#afStage').boundingBox();
      const center=name==='centerAH';
      await p.screenshot({path:'.cache/'+name+'.png',fullPage:true,
        clip:{x:b.x+3,y:b.y+b.height/2-240-(center?0:53),width:b.width-6,height:center?b.height/2+236:585}});
    };
    const snap=async n=>{
      await p.waitForTimeout(180);
      await p.screenshot({path:'.cache/ag-fork-'+n+'.png',fullPage:true});
    };
    await p.goto('http://127.0.0.1:'+(process.env.TITAN_PORT||8790)+'/#motor-center');
    await el('Section').waitFor();
    await p.waitForFunction(()=>document.querySelector('#ahGrade').innerText.includes('One removable fork'));
    await click('Play');
    await p.waitForFunction(()=>document.querySelector('#ahStep').innerText==='Lower the fork');
    await click('Play');
    for(const tag of ['FL','FR','RL','RR']){
      await el('Station').selectOption(tag);
      await move(42);
      assert.equal(await read('Drift'),'0.000 mm off');
      assert.equal(await read('Step'),'Check both screws');
      const pixels=await p.locator('#afView > canvas').evaluate(canvas=>{
        const c=document.createElement('canvas'),ctx=c.getContext('2d');
        c.width=canvas.width;c.height=canvas.height;
        document.querySelector('#ahTime').dispatchEvent(new Event('input'));
        ctx.drawImage(canvas,0,0);
        const data=ctx.getImageData(0,0,c.width,c.height).data;
        let count=0;
        for(let i=0;i<data.length;i+=4){
          const r=data[i],g=data[i+1],b=data[i+2];
          if(g>95&&g>1.7*r&&b>1.4*r&&b>.6*g)count++;
        }
        return count;
      });
      assert.ok(pixels>1000,tag+' missing STL '+pixels);
      await snap(tag);
      if(tag==='FR'){await move(82);await plate('centerAH')}
      await move(0);
      assert.equal(await read('Drift'),'0.200 mm off');
      await move(33.5);
      assert.equal(await read('Drift'),'0.100 mm off');
      await click('Jammed');
      await move(84);
      assert.equal(await read('Drift'),'0.200 mm off');
      assert.match(await read('Step'),/Stop/);
      if(tag==='FR')await snap('stuck');
      await click('Loose');
      await move(82);
      assert.match(await read('Step'),/Lift/);
      await move(100);
      await click('Limit');
      assert.equal(await read('FootGap'),'Foot 0.090 mm');
      assert.equal(await read('RoofGap'),'Roof 0.090 mm');
      assert.equal(await el('Shift').inputValue(),'10');
      await click('PlaySlot');
      assert.equal(await read('FootGap'),'Foot -0.010 mm');
      await click('Fork');
    }
    assert.deepEqual(loaded,[200]);
    await p.goto('http://127.0.0.1:'+(process.env.TITAN_PORT||8790)+'/#motor-holes');
    await p.reload();
    await p.waitForFunction(()=>document.querySelector('#ahStep').innerText.includes('full-width'));
    await p.waitForTimeout(400);
    for(const tag of ['FL','FR','RL','RR']){
      await el('Station').selectOption(tag);
      assert.match(await read('Help'),/2.8 mm tab/);
      assert.ok(await el('Section').isHidden());
      await snap('holes'+tag);
      if(tag==='FL')await plate('holesAH');
    }
    await click('Fork');
    await p.waitForFunction(()=>document.querySelector('#ahGrade').innerText.includes('One removable fork'));
    assert.deepEqual(loaded,[200,200]);
    await p.setViewportSize({width:393,height:852});
    await snap('mobile');
    assert.ok(await p.evaluate(()=>document.documentElement.scrollWidth<=innerWidth));
    await click('Park');
    assert.ok(await el('Section').isHidden());
    assert.match(await read('Step'),/Keep both holes/);
    assert.deepEqual(errors,[]);
    console.log('All stations, stop, comparison, withdrawal, mobile and STL passed');
  }finally{await browser.close()}
})().catch(e=>{console.error(e);process.exitCode=1});
