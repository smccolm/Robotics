// Exercise the embedded B14 viewer and exact response format on loopback.
// Never contact a board, control an actuator or read camera credentials.
const {chromium}=require('playwright');
const {createServer}=require('node:http');
const fs=require('node:fs');
const assert=require('node:assert/strict');
const url='http://127.0.0.1:'+Number(process.env.TITAN_PORT||8790);
const html=fs.readFileSync('web/b14.html');
fs.mkdirSync('.cache',{recursive:true});

(async()=>{
  const browser=await chromium.launch({headless:true,executablePath:process.env.CHROME_PATH||undefined,
    args:['--enable-unsafe-swiftshader','--disable-background-timer-throttling']});
  let server;
  try{
    const p=await browser.newPage({viewport:{width:1450,height:1000}});
    const errors=[],traffic=[];
    p.on('pageerror',e=>errors.push(String(e)));
    p.on('console',e=>{if(e.type()==='error')console.log(e.text().slice(0,160))});
    p.on('request',r=>traffic.push(r.url()));
    await p.goto(url+'/#pan');
    await p.waitForFunction(()=>document.querySelector('#amPanel')?.hidden===false);
    await p.click('#aoPreview');
    const link=p.frameLocator('#aoLink');
    const state=async expected=>{
      await link.locator('#state',{hasText:expected}).waitFor({timeout:4000});
    };
    const shot=name=>p.screenshot({path:'.cache/ag-ao-'+name+'.png'});
    await state('Simulation');
    const picture=()=>link.locator('#image').evaluate(c=>c.toDataURL('image/jpeg',.84));
    const first=await picture();
    const jpeg=Buffer.from(await p.evaluate(async ()=>{
      const r=await window.b14Simulation(0,new AbortController().signal);
      return Array.from(new Uint8Array(await r.arrayBuffer()));
    }));
    assert(jpeg.length<4609);
    await p.locator('#amGrip').evaluate(el=>{el.value=92;el.dispatchEvent(new Event('input'))});
    await p.waitForTimeout(550);
    assert.notEqual(first,await picture());
    await shot('link');
    await link.locator('#path').selectOption('1');await state('Simulation');
    await link.locator('#path').selectOption('2');await state('No picture');
    assert(await link.locator('#image').isHidden());
    await shot('delay');
    await link.locator('#path').selectOption('3');await state('No picture');
    await link.locator('#path').selectOption('0');await state('Simulation');
    await link.locator('#pause').click();await state('Paused');
    assert(await link.locator('#image').isHidden());
    await link.locator('#pause').click();await state('Simulation');
    await link.locator('#flip').click();
    assert.equal(await link.locator('#flip').getAttribute('aria-pressed'),'true');
    assert(traffic.every(u=>!u.includes('/frame.jpg')));
    await p.click('#aoPreview');
    const samples=[];
    for(const grip of [0,50,100]){
      for(let pan=-36;pan<=36;pan+=6){
        const bytes=await p.evaluate(async ([pan,grip])=>{
          for(const [key,val] of [['amAngle',pan],['amGrip',grip]]){
            const el=document.getElementById(key);el.value=val;el.dispatchEvent(new Event('input'));
          }
          const src=document.getElementById('amImage');
          const small=document.createElement('canvas');
          small.width=160;small.height=120;small.getContext('2d').drawImage(src,0,0,160,120);
          const jpeg=async (c,q)=>(await new Promise(ok=>c.toBlob(ok,'image/jpeg',q))).size;
          return Promise.all([jpeg(src,.84),jpeg(src,.5),jpeg(src,.32),jpeg(src,.20),jpeg(small,.75)]);
        },[pan,grip]);
        samples.push([grip,pan,...bytes]);
      }
    }
    console.log('39 synthetic JPEGs, min/max bytes',Math.min(...samples.map(r=>r[2])),Math.max(...samples.map(r=>r[2])));
    for(let i=3;i<=6;i++)console.log(i,Math.min(...samples.map(r=>r[i])),Math.max(...samples.map(r=>r[i])));
    if(process.argv.includes('--record'))fs.writeFileSync('results/ao-frames.csv',
      'closure_pct,pan_deg,bytes,q50,q32,q20,small\n'+samples.map(r=>r.join(',')).join('\n')+'\n');
    await p.close();

    // Send real HTTP responses through the physical viewer code path.
    let stamp=1000000,mode='fresh',calls=0,boot='0acef310';
    server=createServer((req,res)=>{
      if(req.url==='/'){res.writeHead(200,{'Content-Type':'text/html; charset=utf-8'});res.end(html);return}
      if(req.url!=='/frame.jpg'){res.writeHead(404);res.end();return}
      calls++;
      if(mode==='unavailable'){res.writeHead(503);res.end();return}
      if(mode!=='repeat')stamp+=125000;
      const data=mode==='broken'?Buffer.from([0xff,0xd8,0xff,0xd9]):mode==='oversize'?Buffer.alloc(4609):jpeg;
      const headers={'Content-Type':'image/jpeg','Content-Length':String(data.length),
        'X-B14-Boot':boot,'X-Capture-Us':String(stamp),'X-Age-Us':mode==='old'?'151000':'25000'};
      if(mode==='missing')delete headers['X-Age-Us'];
      const reply=()=>{res.writeHead(200,headers);res.end(data)};
      if(mode==='lag')setTimeout(reply,355);else reply();
    });
    await new Promise(ok=>server.listen(0,'127.0.0.1',ok));
    const v=await browser.newPage({viewport:{width:390,height:844}});
    v.on('pageerror',e=>errors.push(String(e)));
    await v.goto('http://127.0.0.1:'+server.address().port+'/');
    const live=()=>v.waitForFunction(()=>document.getElementById('state').textContent==='Live',null,{timeout:3500});
    await live();await v.waitForTimeout(320);
    assert(await v.locator('#path').isHidden());
    assert(await v.evaluate(()=>document.documentElement.scrollWidth<=innerWidth));
    for(const fault of ['repeat','old','lag','broken','oversize','missing','unavailable']){
      mode=fault;
      await v.locator('#image').waitFor({state:'hidden',timeout:800});
      assert(await v.locator('#notice').isVisible());
      assert(await v.evaluate(()=>!document.querySelector('#image').getContext('2d').getImageData(0,0,320,240).data.some(Boolean)));
      console.log('Blanked',fault);
      if(fault==='repeat'){boot='0acef311';stamp=0}
      mode='fresh';await live();
    }
    await v.locator('#pause').click();await v.waitForTimeout(250);
    const stopped=calls;await v.waitForTimeout(300);assert.equal(calls,stopped);
    await v.locator('#pause').click();await live();
    assert.deepEqual(errors,[]);
    console.log('Viewer recovered, requests',calls);
  }finally{
    if(server){server.close();server.closeAllConnections()}
    await browser.close();
  }
})().catch(e=>{console.error(e);process.exitCode=1});
