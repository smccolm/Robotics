const {chromium}=require('playwright');
const assert=require('node:assert/strict');
const fs=require('node:fs');
const read=k=>JSON.parse(fs.readFileSync('results/compact-'+k+'.json','utf8'));
const display=read('display'),pcb=read('pcb');
const harness=JSON.parse(fs.readFileSync('results/af-wires.json','utf8')).map(w=>'Harness/'+w.name);
harness.push('PackLeads/W001','PackLeads/W002');
harness.sort();
fs.mkdirSync('.cache',{recursive:true});

(async()=>{
  const browser=await chromium.launch({headless:true,executablePath:process.env.CHROME_PATH||undefined,
    args:['--enable-unsafe-swiftshader']});
  try{
    const page=await browser.newPage({viewport:{width:1490,height:945}});
    const errors=[];
    page.on('pageerror',e=>errors.push(e.message));
    page.on('console',e=>{if(e.type()==='error')errors.push(e.text().slice(0,240))});
    page.on('response',r=>{if(r.status()>=400)errors.push(r.url())});
    const el=s=>page.locator(s);
    const tab=name=>el('[data-af="'+name+'"]').click();
    const snap=name=>page.screenshot({path:'.cache/installed-'+name+'.png'});
    const move=(id,n)=>el('#'+id).evaluate((e,n)=>{e.value=n;e.dispatchEvent(new Event('input'))},n);
    const url='http://127.0.0.1:'+(process.env.TITAN_PORT||8790)+'/';
    await page.goto(url+'#compact-studio');
    await el('#azList button').filter({hasText:'PCB'}).click();
    assert.match(await el('#azPhoto').getAttribute('src'),/pcbAF/);
    await el('#azInspect').click();
    await el('#pcbPanel[data-ready=true]').waitFor();

    // Capture the actual renderer. Test shared BufferGeometry identity, not
    // just file names, selected buttons or requests for the right binary.
    await page.evaluate(async()=>{
      const T=await import('/three.js'),before=T.Scene.prototype.onBeforeRender;
      T.Scene.prototype.onBeforeRender=function(r,s,c,...args){
        if(r.domElement.parentElement?.id==='afView')window.sceneUnderTest={r,s};
        before.call(this,r,s,c,...args);
      };
    });
    await move('pcbSpread',1000);
    await el('#afNet').selectOption('V33');
    await tab('built');
    const inspect=()=>page.evaluate(({display,pcb})=>{
      const {r,s}=window.sceneUnderTest;
      const drawings=s.getObjectByName('AF01 stack').children.filter(o=>o.isGroup);
      const decks=[],wheels=[],leads=[];
      s.traverseVisible(o=>{
        if(o.name==='AF01')decks.push(o);
        if(o.name.startsWith('Harness/')||/^PackLeads\/W00[12]$/.test(o.name))leads.push(o.name);
        if(o.userData.wheel)wheels.push(o);
      });
      const board=decks[0];
      if(decks.length!==1||board.userData.pcb!==display.pcb)throw Error('Wrong board in '+document.getElementById('afTitle').textContent);
      if(board.children.length!==pcb.layers.length)throw Error('Incomplete PCB');
      const identity=window.installedBoard??=board;
      for(const [i,layer] of pcb.layers.entries()){
        const obj=board.children[i],source=drawings[i];
        if(!obj.visible||obj.name!==layer.name||obj.children.length!==layer.parts.length||
           Math.abs(obj.position.z-display.deckZ-layer.z)>1e-6)throw Error('Wrong layer '+layer.name);
        for(const [j,m] of obj.children.entries()){
          if(!m.visible||m.geometry!==source.children[j].geometry)
            throw Error('Different mesh for '+layer.name+' '+m.name);
          if(layer.type==='Copper'&&m.material.emissive.getHex()!==0)throw Error('Inspector highlight leaked');
        }
      }
      for(const m of wheels)if(display.instances[m.name]?.[0]!==m.userData.wheel)throw Error(m.name);
      return {same:board===identity,leads:leads.sort(),pose:board.matrixWorld.toArray(),wheels:wheels.length,
        density:r.getPixelRatio(),shadows:r.shadowMap.enabled};
    },{display,pcb:{layers:pcb.layers}});
    const check=async()=>{
      const status=await inspect();
      assert(status.same);
      assert.deepEqual(status.leads,harness);
      assert.equal(status.wheels,244);
      return status;
    };
    const assembly=await check();
    assert(assembly.shadows&&assembly.density>=2);
    for(const name of ['top','bottom','full']){
      await el('#builtViews [value="'+name+'"]').click();
      assert.deepEqual(await check(),assembly);
      await snap(name);
    }
    // Jump straight from an isolated layer with a net selected.
    await tab('deck');
    await el('[data-layer="In2.Cu"]').click();
    await el('#afNet').selectOption('V33');
    await page.evaluate(()=>location.hash='drive-demo');
    await el('#demoPanel').waitFor();
    await move('demoAt',0);
    assert.equal(await el('#afNet').inputValue(),'');
    const start=await check();
    await move('demoAt',110);
    assert.notDeepEqual((await check()).pose,start.pose);
    await el('[data-demo="follow"]').click();
    await check();
    await snap('follow');
    await page.evaluate(()=>location.hash='view-built');
    await el('#builtViews').waitFor();
    assert.deepEqual(await check(),assembly);
    for(const name of ['service','cooler','entry','drivers','imu','under']){
      await tab(name);
      // Servo input starts before the board enters the assembly.
      if(name==='entry')await move('baStep',1000);
      await inspect();
    }
    assert.deepEqual(errors,[]);
    console.log('All 11 layers share inspector geometry. All 244 wheel placements and 72 leads remain on the moving chassis.');
  }finally{await browser.close()}
})().catch(e=>{console.error(e);process.exitCode=1});
