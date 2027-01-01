// Browser regression for the live Compact 4195 drop model.
const {chromium}=require('playwright');
const assert=require('node:assert/strict');
(async()=>{
  const browser=await chromium.launch({headless:true,executablePath:process.env.CHROME_PATH||undefined,
    args:['--enable-unsafe-swiftshader']});
  try{
    const page=await browser.newPage({viewport:{width:1450,height:1060}});
    const errors=[];
    page.on('pageerror',e=>errors.push(e.message));
    page.on('console',e=>{if(e.type()==='error')errors.push(e.text().slice(0,150))});
    page.on('response',r=>{if(!r.ok())errors.push(r.url())});
    const $=id=>page.locator('#wheel'+id);
    const base=process.argv[2]||'http://127.0.0.1:8790/';
    await page.goto(base+'#wheel-drop');
    await $('Impact').waitFor({state:'visible'});
    const response=await page.request.get(base+'p60-fea.json');
    const data=await response.json();
    assert.deepEqual(errors,[]);
    if(process.env.SHOTS)await page.screenshot({path:'.cache/dropView.png'});
    assert.equal(data.variant,'P60');
    for(const side of ['outer','inner']){
      await page.locator('#wheelOptions button[value="'+side+'"]').click();
      for(const [angle,history] of Object.entries(data.history)){
        await $('Angle').selectOption(angle);
        await $('At').fill('0');
        assert.equal(await $('Time').innerText(),'0.000 ms');
        await $('Peak').click();
        assert.equal(await $('Time').innerText(),history.at(-1)[0].toFixed(3)+' ms');
        assert.ok((await $('Readings').innerText()).includes(history.at(-1)[2].toFixed(1)+' N'));
        assert.equal(await $('Phase').innerText(),'First contact · '+side+' post');
      }
      if(process.env.SHOTS)await page.screenshot({path:'.cache/first-'+side+'.png'});
    }
    await page.goto(base+'#wheel-stress');
    await $('Stress').waitFor();
    for(const [side,m] of Object.entries(data.models)){
      await $('Half').selectOption(side);
      for(const s of m.stats){
        await $('Force').selectOption(s.load);
        assert.ok((await $('Readings').innerText()).includes(s.peak_MPa.toFixed(2)+' MPa'));
        assert.equal(await $('StressCsv').getAttribute('href'),'/p60/p60-'+side+'.csv');
      }
    }
    assert.deepEqual(errors,[]);
    console.log('P60 post sectors and 9 impact phases passed.');
  }finally{await browser.close()}
})().catch(e=>{console.error(e);process.exitCode=1});
