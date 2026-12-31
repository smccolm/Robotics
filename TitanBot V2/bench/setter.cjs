// Optional physical assembly viewer check with lab.py on localhost.
const {chromium}=require('playwright');
const assert=require('node:assert/strict');
const fs=require('node:fs');
fs.mkdirSync('.cache',{recursive:true});

(async()=>{
  const browser=await chromium.launch({executablePath:process.env.CHROME_PATH||undefined,
    headless:true,args:['--enable-unsafe-swiftshader']});
  try{
    const p=await browser.newPage({viewport:{width:1440,height:990}});
    const errors=[],tools=new Set();
    p.on('pageerror',e=>errors.push(e.message));
    p.on('response',r=>{
      if(/AH05-G[26]\.stl$/.test(r.url())&&r.ok())tools.add(r.url());
    });
    await p.goto('http://127.0.0.1:'+(process.env.TITAN_PORT||8790)+'/#motor-fit');
    const click=id=>p.locator('#ah'+id).click();
    const screen=async n=>{
      await p.waitForTimeout(230);
      await p.screenshot({path:'.cache/ag-setter-'+n+'.png'});
    };
    await p.waitForFunction(()=>document.querySelector('#afFacts b')||document.querySelector('#afHint').textContent.includes('Unable'));
    console.log(await p.locator('#afHint').textContent(),errors);
    await click('Catch');
    assert.match(await p.locator('#ahVerdict').innerText(),/Stop/);
    const checkLights=async()=>{
      await click('Second');
      assert.match(await p.locator('#ahVerdict').innerText(),/Stop · Foot at motor bore/);
      assert.equal(await p.locator('#ahRoofGap').innerText(),'Roof 0.103 mm');
      assert.equal(await p.locator('#ahFootGap').innerText(),'Foot -0.042 mm');
      await screen('second'+(await p.locator('#ahStation').inputValue()));
      // The cradle is inverted. The roof hole is lower and should remain
      // green when only the foot hole binds. Count rendered light on each half.
      const spots=await p.locator('#afView > canvas').evaluate(el=>{
        const c=document.createElement('canvas');
        c.width=el.width;c.height=el.height;
        const ctx=c.getContext('2d');
        document.querySelector('#ahPitch').dispatchEvent(new Event('input'));
        ctx.drawImage(el,0,0);
        const image=ctx.getImageData(0,0,c.width,c.height).data;
        const counts=[0,0];
        for(let i=0;i<image.length;i+=4){
          const r=image[i],g=image[i+1],b=image[i+2];
          if(i<image.length/2&&r>240&&g<130&&b<110)counts[0]++;
          if(i>image.length/2&&r<155&&g>235&&b>215)counts[1]++;
        }
        return counts;
      });
      assert(spots.every(n=>n>100),spots.join(','));
      await click('PlaySlot');
      assert.equal(await p.locator('#ahRoofGap').innerText(),'Roof -0.010 mm');
      assert.match(await p.locator('#ahVerdict').innerText(),/Stop · Both at motor bore/);
      await click('Reseat');
      assert.equal(await p.locator('#ahShift').inputValue(),'0');
      assert.equal(await p.locator('#ahSlip').inputValue(),'6');
      assert.equal(await p.locator('#ahFootGap').innerText(),'Foot 0.090 mm');
      assert.match(await p.locator('#ahVerdict').innerText(),/Clear/);
      await click('Miss');
      assert.match(await p.locator('#ahVerdict').innerText(),/Stop · Both at far wall/);
      assert.equal(await p.locator('#ahFootGap').innerText(),'Foot -0.024 mm');
      await screen('miss'+(await p.locator('#ahStation').inputValue()));
      await p.locator('#ahSlip').press('ArrowLeft');
      assert.equal(await p.locator('#ahSlipVal').innerText(),'0.07 mm');
      await click('Clear');
      assert.equal(await p.locator('#ahSlip').inputValue(),'0');
      assert.equal(await p.locator('#ahPitch').inputValue(),'0');
      assert.match(await p.locator('#ahVerdict').innerText(),/Clear/);
    };
    const cues={FL:['left','far'],FR:['right','near'],RL:['right','far'],RR:['left','near']};
    await p.evaluate(()=>location.hash='loose-cradle');
    await p.locator('#ahTongue').waitFor();
    for(const tag of Object.keys(cues)){
      await p.locator('#ahStation').selectOption(tag);
      await p.waitForFunction(()=>document.querySelector('#ahStep').textContent==='Match the bare print');
      await screen('sort'+tag);
      assert.equal(await p.locator('#ahTongue').inputValue(),'');
      assert.equal(await p.locator('#ahSlot').inputValue(),'');
      assert.match(await p.locator('#ahMatch').innerText(),/both features/);
      for(const [part,[tongue,slot]] of Object.entries(cues)){
        await p.locator('#ahTongue').selectOption(tongue);
        await p.locator('#ahSlot').selectOption(slot);
        const message=await p.locator('#ahMatch').innerText();
        assert(message.startsWith(tag===part?tag+' shape matches':'Stop · This shape fits '+part),message);
        assert.equal(await p.locator('#ahStation').inputValue(),tag);
      }
    }
    await screen('sort');
    await p.setViewportSize({width:393,height:852});
    await screen('sortMobile');
    assert(await p.evaluate(()=>document.documentElement.scrollWidth<=innerWidth));
    await p.setViewportSize({width:1440,height:990});
    await p.evaluate(()=>location.hash='loose-cradle');
    await p.locator('#ahTongue').waitFor();
    for(const tag of ['FL','FR','RL','RR']){
      await p.locator('#ahStation').selectOption(tag);
      assert.equal(await p.locator('#ahLowReading').inputValue(),'');
      const facing=await p.locator('#ahFacing').innerText();
      assert(facing.includes('Shaft on your '+(['FL','RR'].includes(tag)?'left':'right')));
      assert(facing.includes(tag.endsWith('L')?'far side by the nuts':'near side by the heads'));
      await click('Sight');await checkLights();
      for(const side of ['Low','High']){
        await click(side);
        const grade=tag==='FL'||tag==='RR'?2:6;
        await p.waitForFunction(g=>document.querySelector('#ahGrade').textContent.startsWith('G'+g),grade);
        assert.match(await p.locator('#ahStep').innerText(),side==='Low'?/Pilot low/:/Pilot high/);
        await screen(tag+side);
        const pixels=await p.locator('#afView > canvas').evaluate(el=>{
          const c=document.createElement('canvas');
          c.width=el.width;c.height=el.height;
          const context=c.getContext('2d');
          return new Promise(resolve=>{
            document.querySelector('#ahTime').dispatchEvent(new Event('input'));
            context.drawImage(el,0,0);
            const img=context.getImageData(0,0,c.width,c.height).data;
            let count=0;
            for(let i=0;i<img.length;i+=4){
              const [r,g,b]=img.subarray(i,i+3);
              if(g>95&&g>1.7*r&&b>1.4*r&&b>.6*g)count++;
            }
            resolve(count);
          });
        });
        console.log(tag,side,pixels);
        assert(pixels>300);
        const h=(side==='Low'?9.575:27.175)-(grade===2?0:.1);
        assert((await p.locator('#ahGrade').innerText()).includes(h.toFixed(3)));
      }
      await p.locator('#ahGauge summary').click();
      const g2=tag==='FL'||tag==='RR';
      await p.fill('#ahLowReading',g2?'9.575':'9.475');
      await p.fill('#ahHighReading',g2?'27.175':'27.075');
      await p.fill('#ahUncertainty','0.01');
      assert.match(await p.locator('#ahAdvice').innerText(),/in range/);
      await p.fill('#ahLowReading',g2?'9.475':'9.575');
      assert.match(await p.locator('#ahAdvice').innerText(),/Check the grade/);
      await p.locator('#ahGauge summary').click();
    }
    assert.equal(tools.size,2);
    await p.setViewportSize({width:393,height:852});
    await click('Sight');await click('Second');await screen('narrow');
    assert.match(await p.locator('#ahVerdict').innerText(),/Stop · Foot/);
    assert(await p.evaluate(()=>document.documentElement.scrollWidth<=innerWidth));
    await click('Low');await screen('mobile');
    assert(await p.evaluate(()=>document.documentElement.scrollWidth<=innerWidth));
    assert.deepEqual(errors,[]);
  }finally{await browser.close()}
})().catch(e=>{console.error(e);process.exitCode=1});
