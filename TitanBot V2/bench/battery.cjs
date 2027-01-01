const {chromium}=require('playwright');
const assert=require('node:assert/strict');
(async()=>{
  const b=await chromium.launch({headless:true,executablePath:process.env.CHROME_PATH||undefined,args:['--enable-unsafe-swiftshader']});
  try {
    const p=await b.newPage({viewport:{width:1440,height:930}});
    const errors=[];
    p.on('pageerror',e=>{errors.push(e.message);console.log(e.message)});
    p.on('response',r=>{if(r.status()>=400)errors.push(r.url())});
    const shot=async key=>{await p.waitForTimeout(250);await p.screenshot({path:'.cache/bat-'+key+'.png'})};
    const $=s=>p.locator(s);
    // Motion controls must work before the unrelated power data arrives.
    let releasePower;
    const pending=new Promise(resolve=>{releasePower=resolve});
    await p.route('**/battery.json',async route=>{await pending;await route.continue()});
    const advancing=forward=>p.waitForFunction(forward=>{
      const value=Number(document.querySelector('#batSlide').value);
      return (forward?value>0&&value<500:value<1000&&value>500)&&
        document.querySelector(forward?'#batInstall':'#batRemove').textContent==='Pause';
    },forward,{timeout:5000});
    try{
      await p.goto('http://127.0.0.1:'+(process.env.TITAN_PORT||8790)+'/#view-battery',{waitUntil:'domcontentloaded'});
      await $('#batInstall').click();
      await advancing(true);
    }finally{releasePower()}
    await p.waitForFunction(()=>document.querySelector('#batMode').options.length===7);
    await advancing(true);
    await $('#batInstall').click();
    // Reproduce a refresh timestamp just before the button event. Subsequent
    // frames use the browser clock and must advance without a second click.
    const firstFrame=async forward=>{
      await p.evaluate(forward=>{
        const request=window.requestAnimationFrame,stamp=performance.now()-1;
        window.requestAnimationFrame=fn=>request(()=>fn(stamp));
        try{document.querySelector(forward?'#batInstall':'#batRemove').click()}
        finally{window.requestAnimationFrame=request}
      },forward);
      await advancing(forward);
      await $(forward?'#batInstall':'#batRemove').click();
    };
    for(const forward of [true,false]){
      await $('#batHome').click();
      await firstFrame(forward);
    }
    await $('#batHome').click();
    await $('#batPeak').click();
    assert.match(await $('#batWatts').innerText(),/10.42 W/);
    assert((await $('#batPhase').innerText()).length);
    const play=async()=>{await $('#batPlay').click();const i=await $('#batSeek').inputValue();
      await p.waitForFunction(i=>document.querySelector('#batSeek').value!==i,i);await $('#batPlay').click()};
    await play();
    for(const key of ['pack','bay','plug','bottom','gate']){
      await $('#batTools [value="'+key+'"]').click();await shot(key);
    }
    assert.equal(await $('#batStep option').count(),5);
    await firstFrame(true);
    assert.match(await $('#batMount').innerText(),/85 . 77 . 3 mm hatch/);
    assert.match(await $('#batStep').innerText(),/49 mm crown pads/);
    for(const i of [0,1,2,3,4]){
      await $('#batStep').selectOption(String(i));await shot('gate'+i);
    }
    await $('#batHome').click();
    assert.equal(await $('#batStep option').count(),9);
    assert.match(await $('#batClear').innerText(),/pack .* mm .* hatch .* mm .* gates/);
    await $('#batRemove').click();
    await p.waitForFunction(()=>Number(document.querySelector('#batSlide').value)<990);
    await $('#batRemove').click();
    for(const i of [0,1,2,3,4,5,6,7,8]){
      await $('#batWheels').setChecked(i===1||i===2);
      await $('#batStep').selectOption(String(i));await shot('stage'+i);
    }
    await $('#batInstall').click();
    await p.waitForFunction(()=>document.querySelector('#batSlide').value==='1000');
    await $('#batHome').click();
    await $('#batMode').selectOption('mixed');await $('#batPeak').click();
    assert.match(await $('#batWatts').innerText(),/16.44 W/);
    await shot('mixed');
    await $('#batMode').selectOption('peak');await $('#batPeak').click();
    assert.match(await $('#batWatts').innerText(),/48.00 W/);
    await $('#batDrop summary').click();
    const slider=async v=>$('#batSweep').evaluate((e,v)=>{e.value=v;e.dispatchEvent(new Event('input'))},v);
    await slider(11600);
    assert.match(await $('#batCases').innerText(),/Low V/);
    await slider(10800);
    assert.equal(await $('#batCases .stop').count(),4);
    await slider(12600);
    assert.equal(await $('#batCases .ok').count(),4);
    await shot('peak');
    await p.setViewportSize({width:390,height:844});
    await shot('narrow');
    assert(await p.evaluate(()=>document.documentElement.scrollWidth<=innerWidth+1));
    await p.setViewportSize({width:1440,height:930});
    await $('[data-af=built]').click();
    await $('#batOverlay').waitFor({state:'hidden'});
    await $('[data-tab=demo]').click();
    await p.waitForFunction(()=>document.getElementById('afHint').textContent.includes('W at battery'));
    await $('[data-tab=compact]').click();
    await $('[data-af=battery]').click();
    await $('#batPanel').waitFor();
    await $('#batTools [value=pack]').click();
    await $('[data-af=drive]').click();
    await p.waitForFunction(()=>document.getElementById('afFacts').innerText.includes(' W'));
    assert.deepEqual(errors,[]);
    console.log('Battery model, scene transitions, power traces, peak, sag, drive demo and live watts passed');
  }finally{await b.close()}
})().catch(e=>{console.error(e);process.exitCode=1});
