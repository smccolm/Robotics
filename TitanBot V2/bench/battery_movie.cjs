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
    const parts=[];
    source.traverseVisible(o=>{
      if(/^(Bay\/|Base\/(Quick_keeper|End_stop|Detent_pin|Retaining_clip)|PackLeads\/|AZ_BAT|Harness\/BAT)/.test(o.name)){
        const m=o.clone();parts.push(m);scene.add(m);
      }
    });
    parts.push(source.getObjectByName("PackLeads/XF_pilot_1").clone());
    const pair=wires.filter(w=>w.group==='BAT').map(w=>[scene.getObjectByName('Harness/'+w.name),w]);
    const motion=batteryMotion(parts,pair,job,table);
    const duration=2*motion.total+4;
    const draw=(s,x,y,size,ink,weight=500)=>{
      c.fillStyle=ink;c.font=weight+' '+size+'px Segoe UI';c.fillText(s,x,y)
    };
    window.duration=duration;
    window.film=t=>{
      const back=t>duration/2;
      const at=T.MathUtils.clamp((back?duration-t:t)-1,0,motion.total);
      const {title,shot,stage}=motion.pose(at,back);
      const [target,width,eye]=shots[shot],h=width*.36;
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
      draw(back?'REMOVAL':'INSTALLATION',58,954,25,mint,700);
      draw(at===motion.total?'Secured and connected':at===0&&back?'Isolated and removed':title,58,1026,46,'#f3f6f9',600);
      draw('0'+(back?9-stage:stage+1)+'  /  09',1658,976,36,'#f3f6f9',600);
      draw('Chassis raised    ·    MAIN off',1515,1030,26,'#b8cbdb');
      c.fillStyle=mint;c.fillRect(0,897,1920*at/motion.total,6);
      return canvas.toDataURL('image/jpeg',.96).split(',')[1];
    };
  });
  const duration=await page.evaluate(()=>window.duration);
  if(process.env.PROOF){
    for(const t of [0,5,8,11,13,18,20,24])fs.writeFileSync('.cache/pack-'+t+'.jpg',Buffer.from(await page.evaluate(t=>film(t),t),'base64'));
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
