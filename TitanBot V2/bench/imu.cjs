// Headless browser check against the running local simulation.
const {chromium}=require('playwright');
const assert=require('node:assert/strict');
require('node:fs').mkdirSync('.cache',{recursive:true});

(async()=>{
  const browser=await chromium.launch({executablePath:process.env.CHROME_PATH||undefined,
    headless:true,args:['--enable-unsafe-swiftshader']});
  try{
    const p=await browser.newPage({viewport:{width:1440,height:976}});
    const errors=[];
    p.on('console',m=>{if(m.type()==='error')errors.push(m.text().slice(0,300))});
    p.on('pageerror',e=>{errors.push(e.message);console.error(e.message)});
    p.on('response',r=>{if(r.status()>=400)errors.push(r.status()+' '+r.url())});
    const el=id=>p.locator('#av'+id),read=id=>el(id).innerText();
    const view=k=>p.locator('[data-av="'+k+'"]').click();
    const snap=async name=>{
      await p.waitForTimeout(260);
      await p.locator('#afStage').screenshot({path:'.cache/'+name+'.png'});
    };
    const move=i=>el('Time').evaluate((s,t)=>{s.value=t;s.dispatchEvent(new Event('input'))},i);
    await p.goto('http://127.0.0.1:'+(process.env.TITAN_PORT||8790)+'/#motion-sensors');
    await el('Panel').waitFor();
    await move(25);
    assert.equal(await read('G'),'Z 90.0 °/s');
    assert.equal(await read('X'),'X 21.2 µT');
    assert.equal(await read('Y'),'Y -21.2 µT');
    assert.equal(await read('Stamp'),'510 ms');
    await snap('sensorAV');
    await p.screenshot({path:'.cache/av-page.png',fullPage:true});
    const colored=()=>p.locator('#afView canvas').evaluate(c=>{
      const d=document.createElement('canvas');
      d.width=c.width;d.height=c.height;
      const ctx=d.getContext('2d');
      document.querySelector('#avPins button[aria-pressed="true"]').click();
      ctx.drawImage(c,0,0);
      const data=ctx.getImageData(0,0,d.width,d.height).data;
      let count=0,x=0;
      for(let j=0;j<data.length;j+=4){
        if(data[j]<120&&data[j+1]>235&&data[j+2]>185){x+=(j/4)%d.width;count++}
      }
      return [count,Math.round(x/count)];
    });
    for(const k of ['seated','pads','layers','below']){
      await view(k);
      const centers=new Set();
      for(const [i,key] of ['SCL','SDA','GND','VIN'].entries()){
        await el('Pins').getByText(key,{exact:true}).click();
        assert.match(await read('Route'),new RegExp('X53[.]'+(i+1)+'.*'+key));
        const [count,x]=await colored();
        assert.ok(count>40,k+' '+key+' only '+count+' selected pixels');
        centers.add(x);
      }
      assert.equal(centers.size,4);
      await snap('av-'+k);
    }
    await view('seated');
    for(const id of ['wrong','reset','partial','overrun','stale','field','clip','turn']){
      await el('Case').selectOption(id);
      await move(25);
      assert.equal((await read('G')).includes('—'),['reset','stale'].includes(id));
      assert.equal((await read('X')).includes('—'),!['reset','turn','field'].includes(id));
      if(id==='field')assert.match(await read('X'),/81.2/);
      if(id==='partial'){await move(28);assert.ok(!(await read('Y')).includes('—'))}
    }
    const box=await el('Plot').boundingBox();
    await p.mouse.click(box.x+6,box.y+5);
    assert.equal(await read('Stamp'),'10 ms');
    assert.equal(await read('G'),'Z —');
    await p.locator('[data-af="built"]').click();
    assert.ok(await el('Scope').isHidden());
    await p.locator('[data-af="imu"]').click();
    await move(25);
    await p.setViewportSize({width:390,height:844});
    await snap('av-mobile');
    assert.ok(await p.evaluate(()=>document.documentElement.scrollWidth<=innerWidth));
    assert.deepEqual(errors,[]);
    console.log('Verified four X53 paths, four views, eight simulated scenarios, cursor and narrow layout.');
  }finally{await browser.close()}
})().catch(e=>{console.error(e);process.exitCode=1});
