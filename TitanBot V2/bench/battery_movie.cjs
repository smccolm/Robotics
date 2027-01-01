// Silent 1080p inspection reel. Run after starting the verified 4195 studio.
const {chromium}=require('playwright');
const {spawn}=require('node:child_process');
const {once}=require('node:events');
const fs=require('node:fs');
(async()=>{
 const browser=await chromium.launch({headless:true,executablePath:process.env.CHROME_PATH||undefined,args:['--enable-unsafe-swiftshader']});
 let enc;
 try{
  const page=await browser.newPage({viewport:{width:1380,height:940},reducedMotion:'reduce'});
  await page.goto('http://127.0.0.1:'+(process.env.TITAN_PORT||8790)+'/#view-battery');
  await page.waitForFunction(()=>document.querySelector('#batMode').options.length===7);
  await page.evaluate(async()=>{
    const T=await import('/three.js');
    const before=T.Scene.prototype.onBeforeRender;
    T.Scene.prototype.onBeforeRender=function(renderer,...args){
      if(renderer.domElement.parentElement?.id==='afView')window.original=this;
      before.call(this,renderer,...args);
    };
    document.querySelector('#batTools [value=bay]').click();
  });
  await page.waitForFunction(()=>!!window.original);
  await page.evaluate(async()=>{
    const T=await import('/three.js');
    const {batteryMotion,shots}=await import('/battery.js');
    const get=async path=>(await fetch('/'+path)).json();
    const job=await get('battery-service.json'),wires=await get('af-wires.json');
    const table=new Float32Array(await (await fetch('/compact/service.bin')).arrayBuffer());
    const canvas=document.createElement('canvas');canvas.width=1920;canvas.height=1080;
    const c=canvas.getContext('2d'),scene=new T.Scene(),source=window.original;
    const renderer=new T.WebGLRenderer({antialias:true,alpha:true,preserveDrawingBuffer:true});
    renderer.setSize(1920,900);
    scene.environment=source.environment;scene.environmentIntensity=.58;
    const camera=new T.OrthographicCamera(-100,100,50,-50,.1,2000);
    camera.up.set(0,0,1);
    for(const ob of source.children)if(ob.isLight)scene.add(ob.clone());
    renderer.shadowMap.enabled=true;
    renderer.shadowMap.type=T.PCFShadowMap;
    const key=scene.children.find(o=>o.isDirectionalLight);
    key.position.set(-135,-210,380);key.castShadow=true;
    key.target.position.set(0,-47,0);scene.add(key.target);
    Object.assign(key.shadow.camera,{left:-162,right:162,top:165,bottom:-165,near:40,far:690});
    key.shadow.camera.updateProjectionMatrix();key.shadow.normalBias=.075;key.shadow.mapSize.set(2048,2048);
    const parts=[],wheels=[];
    source.updateMatrixWorld(true);
    source.traverse(o=>{
      if(o.userData.wheel){
        const m=o.clone();o.matrixWorld.decompose(m.position,m.quaternion,m.scale);
        wheels.push(m);scene.add(m);
      }
    });
    if(!wheels.length)throw Error('Missing wheel instances');
    source.traverseVisible(o=>{
      if(/^(Bay\/|PackLeads\/|AZ_BAT|Harness\/BAT)/.test(o.name)){
        const m=o.clone();parts.push(m);scene.add(m);
      }
    });
    parts.push(source.getObjectByName("PackLeads/XF_pilot_1").clone());
    const pair=wires.filter(w=>w.group==='BAT').map(w=>[scene.getObjectByName('Harness/'+w.name),w]);
    const service=batteryMotion(parts,pair,job,table);
    const bench=batteryMotion(parts,pair,job,table,true);
    const introduction=bench.total+1.5,duration=introduction+2*service.total+6;
    const original=parts.filter(m=>m.visible);
    const draw=(s,x,y,size,ink,weight=500)=>{
      c.fillStyle=ink;c.font=weight+' '+size+'px Segoe UI';c.fillText(s,x,y)
    };
    window.duration=duration;
    window.film=t=>{
      const build=t<introduction,motion=build?bench:service;
      const back=t>(duration+introduction)/2;
      for(const m of original)m.visible=!build||bench.members.has(m.name);
      if(!build)bench.pose(bench.total);
      const at=T.MathUtils.clamp(build?t-.6:(back?duration-t:t-introduction)-1,0,motion.total);
      const {title,shot:operation,stage}=motion.pose(at,back);
      const reveal=!build&&Math.abs(t-(duration+introduction)/2)<=1.35;
      const shot=reveal?'bottom':operation;
      for(const m of wheels)m.visible=['slide','lower'].includes(shot);
      key.position.z=shots[shot][2][2]<0?-380:380;
      const [target,width,eye]=shots[shot],h=width*.36;
      camera.up.set(0,0,build?-1:1);
      camera.position.set(...eye);camera.lookAt(...target);
      Object.assign(camera,{left:-h*1920/900,right:h*1920/900,top:h,bottom:-h});
      camera.updateProjectionMatrix();
      const bg=c.createRadialGradient(968,386,85,972,510,1120);
      bg.addColorStop(0,'#4b6174');bg.addColorStop(1,'#101e2c');
      c.fillStyle=bg;c.fillRect(0,0,1920,1080);
      renderer.render(scene,camera);c.drawImage(renderer.domElement,0,0);
      const mint='#85f2d6';
      c.fillStyle='#0e1a24';c.fillRect(0,900,1920,180);
      c.fillStyle='#0e1a24de';c.fillRect(0,0,1920,80);
      draw('TITANBOT    /    COMPACT V2     +     Y22',54,58,24,mint,600);
      draw('3S1P    ·    MJ1    /    10.8 V',1576,58,24,'#e2eaf1');
      draw(build?'INVERTED GATE BUILD':back?'REMOVAL':'INSTALLATION',58,954,25,mint,700);
      draw(reveal?'85 \u00d7 77 mm hatch secured at four side screws':build?title:at===motion.total?'Secured and connected':at===0&&back?'Isolated and removed':title,58,1026,46,'#f3f6f9',600);
      draw('0'+(back?motion.steps.length-stage:stage+1)+'  /  0'+motion.steps.length,1658,976,36,'#f3f6f9',600);
      draw(build?'Frame supported': 'Chassis raised    ·    MAIN off',1515,1030,26,'#b8cbdb');
      c.fillStyle=mint;c.fillRect(0,897,1920*at/motion.total,6);
      return canvas.toDataURL('image/jpeg',.96).split(',')[1];
    };
  });
  const duration=await page.evaluate(()=>window.duration);
  if(process.env.PROOF){
    for(const t of [0,2,4,7,9,12,16,19,22,25,28,31,34,37,39,41,43,44,48,57,64])fs.writeFileSync('.cache/pack-'+t+'.jpg',Buffer.from(await page.evaluate(t=>film(t),t),'base64'));
    return;
  }
  const fps=24;
  enc=spawn('ffmpeg',['-loglevel','error','-y','-f','image2pipe','-framerate',String(fps),'-vcodec','mjpeg','-i','-','-an',
    '-c:v','libx264','-preset','fast','-crf','16','-pix_fmt','yuv420p','-movflags','+faststart','compact4195/Y22.mp4'],
    {stdio:['pipe','inherit','inherit'],windowsHide:true});
  const done=once(enc,'exit');
  for(let i=0;i<Math.ceil(duration*fps);i++){
    const frame=await page.evaluate(t=>film(t),i/fps);
    if(!enc.stdin.write(Buffer.from(frame,'base64')))await once(enc.stdin,'drain');
    if(i%48===0)console.log(i+' / '+Math.ceil(duration*fps));
  }
  enc.stdin.end();
  if((await done)[0])throw Error('ffmpeg failed');
 }finally{enc?.stdin.end();await browser.close()}
})().catch(e=>{console.error(e);process.exitCode=1});
