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
    const el=id=>p.locator('#aw'+id),read=id=>el(id).innerText();
    const view=k=>p.locator('[data-aw="'+k+'"]').click();
    const snap=async name=>{
      await p.waitForTimeout(260);
      await p.locator('#afStage').screenshot({path:'.cache/'+name+'.png'});
    };
    const move=i=>el('Time').evaluate((s,t)=>{s.value=t;s.dispatchEvent(new Event('input'))},i);
    await p.goto('http://127.0.0.1:'+(process.env.TITAN_PORT||8790)+'/#motor-drivers');
    await el('Panel').waitFor();
    await snap('driversAW');
    await p.screenshot({path:'.cache/aw-page.png',fullPage:true});
    assert.match(await read('Result'),/Polling miss.*40 .*edge/);
    const links=require('node:fs').readFileSync('results/aw-pins.csv','utf8').trim().split(/\r?\n/).slice(1);
    for(const s of ['L','R']){
      await p.locator('[data-side="'+s+'"]').click();
      for(const line of links){
        const [side,ref,i,pin,x,y,net]=line.split(',');
        if(side!==s)continue;
        await el('Pin').selectOption(pin);
        const desc=await read('Route');
        assert.ok(desc.includes(ref+'.'+i+' ')&&desc.includes(net)&&desc.includes(pin),desc);
      }
      await el('Pin').selectOption('SLP');
      for(const k of ['layers','below','seated']){
        await view(k);
        const count=await p.locator('#afView canvas').evaluate(c=>{
          const d=document.createElement('canvas');
          d.width=c.width;d.height=c.height;
          const ctx=d.getContext('2d');
          document.querySelector('#awPin').dispatchEvent(new Event('change'));
          ctx.drawImage(c,0,0);
          const a=ctx.getImageData(0,0,d.width,d.height).data;
          let n=0;
          for(let j=0;j<a.length;j+=4)if(a[j]<145&&a[j+1]>235&&a[j+2]>185)n++;
          return n;
        });
        assert.ok(count>40,k+' '+s+' only '+count+' lit pixels');
        if(s==='L')await snap('aw-'+k);
      }
    }
    for(const state of ['false','true']){
      await el('Labels').click();
      assert.equal(await el('Labels').getAttribute('aria-pressed'),state);
    }
    const data=JSON.parse(require('node:fs').readFileSync('results/aw-scope.json','utf8'));
    for(const c of data.cases){
      await el('Case').selectOption(c.id);
      for(const i of [0,70,230,296]){
        await move(i);
        const [s,old,cut,reason]=c.traces[i];
        const delay=t=>t===null?(c.width?'miss':'on'):'+'+(t-s)+' µs';
        assert.equal((await read('Result')).replace(/\s+/g,' '),'Polling '+delay(old)+' · Revised '+delay(cut)+(reason?' ('+reason+')':''));
      }
    }
    await el('Case').selectOption('trip');
    const box=await el('Plot').boundingBox();
    await p.mouse.click(box.x+70,box.y+9);
    assert.ok(Number(await el('Time').inputValue())<=3);
    await p.locator('[data-af="mount"]').click();
    assert.ok(await el('Scope').isHidden());
    for(const name of ['RL','RR','FL','FR']){
      await p.selectOption('#ahStation',name);
      await p.click('#ahDriver');
      assert.equal(await el('Pin').inputValue(),(name[0]==='F'?'A':'B')+'OUT1');
      assert.ok((await read('Route')).includes(name+'.A'));
      await el('Motor').click();
      assert.equal(await p.inputValue('#ahStation'),name);
    }
    await p.locator('[data-af="drivers"]').click();
    await move(70);
    await p.setViewportSize({width:390,height:844});
    await snap('aw-mobile');
    assert.ok(await p.evaluate(()=>document.documentElement.scrollWidth<=innerWidth));
    assert.deepEqual(errors,[]);
    console.log('Checked both drivers, 32 pins, three views, seven fault cases, four motor cross-links and mobile.');
  }finally{await browser.close()}
})().catch(e=>{console.error(e);process.exitCode=1});
