// Optional browser replay with the local simulated lab running at port 8790.
const fs=require('node:fs');
const pw=require('playwright');
fs.mkdirSync('.cache',{recursive:true});
const assert=require('node:assert');
(async()=>{
 const b=await pw.chromium.launch({executablePath:process.env.CHROME_PATH||undefined,headless:true,args:['--enable-unsafe-swiftshader','--disable-background-timer-throttling']});
 try{
 const p=await b.newPage({viewport:{width:1430,height:966}});
 const errors=[],t=[];
 p.on("pageerror",e=>{console.log('ERROR',e.message);errors.push(e.message)});
 p.on("console",m=>{if(m.type()==="error")console.log(m.text().slice(0,200))});
 p.on("websocket",ws=>{if(ws.url().includes('af-sim'))ws.on("framereceived",f=>t.push(JSON.parse(f.payload)))});
 await p.goto('http://127.0.0.1:8790/#pan');
 const click=s=>p.locator(s).click({timeout:30000});
 await p.waitForFunction(()=>document.querySelector('#afFacts b'));
 const set=async (selector,v)=>p.locator(selector).evaluate((el,v)=>{el.value=v;el.dispatchEvent(new Event('input'))},v);
 const screen=async n=>{await p.waitForTimeout(400);await p.screenshot({path:'.cache/ag-am-'+n+'.png'})};
 const lens=async()=>p.locator('#amImage').evaluate(el=>el.toDataURL());
 await p.locator('#amPanel').waitFor({state:'visible'});
 await screen('front');
 await click('#amExpand');await screen('large');
 assert.equal(await p.locator('#amImage').getAttribute('width'),'640');
 await click('#amExpand');
 const projections=fs.readFileSync('results/am-view.csv','utf8').trim().split(/\r?\n/).slice(1).map(row=>row.split(',').map(Number));
 // The centers are calculated from the arena dimensions by pan_vision.py.
 // Compare the colored digits against that projection, including handedness.
 const frames=new Set();
 for(const a of [-36,-18,0,18,36]){
    await set('#amAngle',a);await p.waitForTimeout(130);
    const image=await lens();
    console.log(a,image.length,await p.locator('#amReported').innerText());
    assert(image.length>3000);
    assert.equal(parseFloat(await p.locator('#amReported').innerText()),a);
    if(a===0||a===36){
      const id=a===0?1:4;
      const result=projections.find(([hfov,pan,target])=>hfov===62&&pan===a&&target===id);
      assert.equal(result[3],1);
      const n=await p.locator('#amImage').evaluate((el,[u,v,target])=>{
        const px=el.getContext('2d').getImageData(Math.round(u*el.width)-7,Math.round(v*el.height)-5,15,11).data;
        let count=0;
        for(let i=0;i<px.length;i+=4){
          const [r,g,b]=px.subarray(i,i+3);
          if(target===1?r>125&&r>1.4*b:b>145&&b>1.45*r)count++;
        }
        return count;
      },[result[4],result[5],id]);
      console.log('Target',id,'matching pixels',n);
      assert(n>=3);
    }
    frames.add(image);
 }
 assert.equal(frames.size,5);
 await click('#amReverse');await screen('rear');
 await click('#amCenter');await click('#amSweep');
 await p.waitForFunction(()=>Math.abs(+document.querySelector('#amAngle').value)>6);
 await click('#amSweep');await click('#amCenter');
 await click('[data-af=drive]');
 await p.waitForFunction(()=>!document.querySelector('#afArm').disabled);
 console.log('Started',t.at(-1).compact,t.at(-1).jaw_phase,t.at(-1).pan_position);
 if(t.at(-1).jaw_phase===1)await click('#afArm');
 await p.waitForFunction(()=>document.querySelector('#afArm').textContent==='Arm');
 await click('#afArm');
 await p.waitForFunction(()=>!document.querySelector('#amCommand').disabled);
 for(const a of [31,-29,0]){
   if(a===0)await click('#amZero');else await set('#amCommand',a);
   await p.waitForTimeout(1250);
   const s=t.at(-1),measured=parseFloat(await p.locator('#amReported').innerText());
   console.log('pan',a,s.pan_position,measured,s.trip,s.gate.power,s.owner);
   await screen('drive'+a);
   assert(s.owner&&s.gate.power);
   assert(Math.abs(36*s.pan_position-a)<1 && Math.abs(measured-a)<1);
 }
 await p.keyboard.down('w');await p.waitForTimeout(1250);await p.keyboard.up('w');
 assert(t.some(s=>s.xyh[0]>.01));
 await p.keyboard.press("Escape");await p.waitForTimeout(600);
 assert(!t.at(-1).owner);
 await click('#afReset');
 await click('[data-af=mount]');assert(await p.locator('#amLens').isHidden());
 await click('[data-af=camera]');await p.setViewportSize({width:410,height:860});
 await screen('mobile');await click('#amExpand');await screen('mobile-large');
 assert.deepEqual(errors,[]);console.log('ok');
 }finally{await b.close()}
})().catch(e=>{console.error(e);process.exitCode=1})
