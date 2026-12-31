import {insulated} from '/lead.js';
import * as T from 'three';

const $=id=>document.getElementById(id);
const rad=Math.PI/180;

// All rigid meshes start in the STEP coordinate system. Move each one into
// a single rotating frame. The cable plugs stay fixed on the control deck.
export function panView(scene,renderer,roof,parts,leads,model,draw,inspect){
  const pivot=new T.Group();
  pivot.position.fromArray(model.pivot);
  roof.add(pivot);
  const fasteners=['Base/MG90D_spline_3','Base/M2x4_1'];
  for(const p of parts){
    if(!p.name.startsWith('AM_')&&!fasteners.includes(p.name))continue;
    p.position.sub(pivot.position);
    pivot.add(p);
  }
  const cables=['CAM1','CAM2'].map(n=>leads.find(([,w])=>w.name===n));
  if(!cables.every(Boolean)||!fasteners.every(n=>pivot.getObjectByName(n)))throw Error('Incomplete camera assembly');
  // Same axes as ak_fit.py. Keep each spline, horn, screw, pad and
  // finger together. Only the 50 g contact model reports joint angles.
  const jaws=[1,-1].map(side=>{
    const hinge=new T.Group();
    hinge.position.set(116,side*22,0);
    for(const p of parts){
      if(!p.name.startsWith('Jaws/')&&!/^Base\/MG90D_spline_[12]$/.test(p.name))continue;
      p.geometry.computeBoundingBox();
      if(Math.sign(p.geometry.boundingBox.min.y)!==side)continue;
      if(!hinge.parent)p.parent.add(hinge);
      p.position.sub(hinge.position);
      hinge.add(p);
    }
    if(hinge.children.length!==6)throw Error('Incomplete jaw assembly');
    return hinge;
  });
  function actuate(us,joints){
    const pair=joints??[us*.09*rad,us*.09*rad];
    jaws[0].rotation.z=-pair[0];jaws[1].rotation.z=pair[1];
    $('amActual').textContent=(joints?'Contact model':'PWM estimate')+' · L '+(pair[0]/rad).toFixed(1)+'°  R '+(pair[1]/rad).toFixed(1)+'°';
  }
  const eye=new T.PerspectiveCamera(45,4/3,.05,5000);
  const focus=$('amFocus');
  // Optional depth-based defocus preview. For a thin lens the circle
  // diameter in sensor widths is D*v*abs(1/u - 1/z)/sensorWidth.
  const cameraPlane=new T.OrthographicCamera(-1,1,1,-1,0,1);
  const sensor=new T.WebGLRenderTarget(320,240);
  sensor.depthTexture=new T.DepthTexture(320,240);
  const pass=new T.Scene();
  const params={
    picture:{value:sensor.texture},depthMap:{value:sensor.depthTexture},
    coefficient:{value:0},reciprocal:{value:0},clip:{value:new T.Vector2(eye.near,eye.far)}
  };
  const blur=new T.ShaderMaterial({
    uniforms:params,depthTest:false,depthWrite:false,
    vertexShader:`
      varying vec2 at;
      void main(){at=uv;gl_Position=vec4(position.xy,0.0,1.0);}`,
    fragmentShader:`
      varying vec2 at;
      uniform sampler2D picture,depthMap;
      uniform float coefficient,reciprocal;
      uniform vec2 clip;
      void main(){
        float depth=texture2D(depthMap,at).r;
        float invZ=mix(1.0/clip.x,1.0/clip.y,depth);
        float radius=coefficient*abs(reciprocal-invZ);
        vec3 sum=texture2D(picture,at).rgb;
        for(int i=0;i<32;i++){
          float a=float(i)*2.39996323;
          vec2 delta=vec2(cos(a),sin(a)*1.33333333)*radius*sqrt((float(i)+0.5)/32.0);
          sum+=texture2D(picture,at+delta).rgb;
        }
        gl_FragColor=vec4(sum/33.0,1.0);
        #include <colorspace_fragment>
      }`
  });
  pass.add(new T.Mesh(new T.PlaneGeometry(2,2),blur));
  let useBlur=false,actual=0;
  function field(hfov){
    const width=3.52,f=width/(2*Math.tan(hfov*rad/2));
    useBlur=screen==='camera'&&focus.value!=='clear';
    const inv=useBlur&&focus.value!=='infinity'?1/Number(focus.value):0;
    const v=f/(1-f*inv);
    params.reciprocal.value=inv;
    params.coefficient.value=.5*f/2.4*v/width;
    actual=2*Math.atan(.5*width/v)/rad;
    eye.fov=2*Math.atan(.375*width/v)/rad;
    eye.updateProjectionMatrix();
  }
  eye.up.set(0,0,1);eye.position.fromArray(model.eye).sub(pivot.position);
  eye.lookAt(eye.position.clone().add(new T.Vector3().fromArray(model.forward)));
  pivot.add(eye);
  const canvas=$('amImage'),ctx=canvas.getContext('2d');
  const range=$('amAngle'),panel=$('amPanel'),video=$('amLens');
  let screen='',angle=NaN,raf=0,reverse=false;

  function set(degrees){
    const a=T.MathUtils.clamp(degrees,-36,36);
    if(Math.abs(angle-a)<.001)return;
    angle=a;pivot.rotation.z=a*rad;
    const f=Math.floor(a)+36,j=Math.min(f+1,72),ratio=a-Math.floor(a);
    for(const [i,[mesh,wire]] of cables.entries()){
      const first=model.frames[f].paths[i],second=model.frames[j].paths[i];
      const points=first.map((p,k)=>new T.Vector3().fromArray(p).lerp(new T.Vector3().fromArray(second[k]),ratio));
      const old=mesh.geometry;
      mesh.geometry=insulated(new T.CatmullRomCurve3(points),192,wire.r);
      old.dispose();
    }
    $('amReading').textContent=a.toFixed(1)+'°';
    $('amReported').textContent=a.toFixed(1)+'°';
  }
  function capture(){
    if(video.hidden)return;
    // Render to a small viewport using the same scene, chassis pose and
    // obstacle positions as the main view. The full view is redrawn next.
    const box=renderer.getViewport(new T.Vector4());
    const ratio=renderer.getPixelRatio(),src=renderer.domElement;
    const w=Math.min(canvas.width,src.width,Math.floor(src.height*4/3));
    const h=Math.floor(w*.75);
    if(!h)return;
    // Keep the simulated sensor's exposure independent of the inspection
    // lights. The JPEG and telemetry budgets use the lab lighting calibration.
    const bg=scene.background,env=scene.environment,mapping=renderer.toneMapping;
    scene.environment=null;renderer.toneMapping=T.NoToneMapping;
    scene.background=new T.Color(0x425a69);
    if(useBlur){
      sensor.setSize(w,h);
      renderer.setRenderTarget(sensor);
      renderer.render(scene,eye);
      renderer.setRenderTarget(null);
    }
    renderer.setScissorTest(true);
    renderer.setScissor(0,0,w/ratio,h/ratio);
    renderer.setViewport(0,0,w/ratio,h/ratio);
    if(useBlur)renderer.render(pass,cameraPlane);else renderer.render(scene,eye);
    ctx.drawImage(src,0,src.height-h,w,h,0,0,canvas.width,canvas.height);
    renderer.setScissorTest(false);
    renderer.setViewport(box);scene.background=bg;scene.environment=env;renderer.toneMapping=mapping;
  }
  function pause(){
    cancelAnimationFrame(raf);raf=0;$('amSweep').textContent='Sweep';
  }
  const grip=$('amGrip'),fov=$('amFov');
  function apply(){
    set(Number(range.value));
    actuate(Math.trunc(162*Number(grip.value)/100)-32);
    $('amGripValue').textContent=grip.value+'%';
    field(Number(fov.value));
    $('amFraming').textContent=actual.toFixed(1)+'° effective field. '+(Math.abs(angle)>.01?
      'Center the camera to check both pads.':actual<54?'This field can crop a pad or navigation marker.':
      useBlur?'Estimated defocus. Verify focus on the actual board.':'Simulated view. Drive includes a 50 g pickup.');
    draw();
  }
  grip.oninput=apply;focus.onchange=fov.onchange=apply;
  range.oninput=()=>{pause();apply()};
  $('amCenter').onclick=()=>{pause();range.value=0;apply()};
  $('amReverse').onclick=()=>{
    reverse=!reverse;inspect(reverse);
    $('amReverse').textContent=reverse?'Lens side':'See terminals';
  };
  $('amSweep').onclick=()=>{
    if(raf){pause();return}
    $('amSweep').textContent='Pause';
    const t0=performance.now()-Math.asin(Number(range.value)/36)*1400;
    function next(now){
      range.value=36*Math.sin((now-t0)/1400);apply();
      raf=requestAnimationFrame(next);
    }
    raf=requestAnimationFrame(next);
  };
  window.addEventListener('leave-compact',()=>{pause();if(!link.hidden)showLink(false)});
  // Exercise the same viewer embedded in B14, inside a same-origin
  // frame with network requests disabled. Pull from the simulated lens.
  const preview=$('aoPreview'),link=$('aoLink');
  const sample=document.createElement('canvas');
  sample.width=320;sample.height=240;
  const encoder=sample.getContext('2d');
  window.b14Simulation=async (preset,signal)=>{
    if(link.hidden||screen!=='camera'||video.hidden)throw Error('Lens inactive');
    const stamp=Math.floor(performance.now()*1000);
    encoder.drawImage(canvas,0,0,320,240);
    const jpeg=await new Promise(resolve=>sample.toBlob(resolve,'image/jpeg',.32));
    if(!jpeg||signal.aborted)throw Error('No image');
    const age=Math.ceil(performance.now()*1000-stamp);
    if(preset===3)throw Error('Signal lost');
    await new Promise((resolve,reject)=>{
      const timer=setTimeout(resolve,[20,160,350][preset]);
      signal.addEventListener('abort',()=>{clearTimeout(timer);reject(Error('Timed out'))},{once:true});
    });
    return new Response(jpeg,{headers:{'Content-Type':'image/jpeg','Content-Length':String(jpeg.size),
      'X-B14-Boot':'00000001','X-Capture-Us':String(stamp),'X-Age-Us':String(age)}});
  };
  function showLink(on){
    link.hidden=!on;
    if(on)link.src='/b14.html';else link.removeAttribute('src');
    preview.textContent=on?'Close video':'Video link';
    preview.setAttribute('aria-pressed',String(on));
    $('amReverse').disabled=on;
  }
  preview.onclick=()=>showLink(link.hidden);
  const expand=$('amExpand');
  function enlarge(on){
    video.classList.toggle('expanded',on);
    expand.setAttribute('aria-pressed',String(on));
    expand.setAttribute('aria-label',on?'Reduce simulated lens view':'Enlarge simulated lens view');
    expand.textContent=on?'−':'⤢';
    canvas.width=on?640:320;canvas.height=on?480:240;
  }
  expand.onclick=()=>{enlarge(!video.classList.contains('expanded'));draw()};
  function open(id){
    if(!link.hidden)showLink(false);
    enlarge(false);
    pause();screen=id;reverse=false;
    $('amReverse').textContent='See terminals';
    panel.hidden=screen!=='camera';video.hidden=panel.hidden&&screen!=='drive';
    focus.value='clear';range.value=grip.value=0;fov.value=String(model.hfov);set(0);
    field(model.hfov);
    if(screen==='camera')apply();else actuate(screen==='drive'?-32:0);
    $('amMode').textContent=screen==='drive'?'PWM estimate':'Bench sweep';
  }
  return {open,set,capture,actuate};
}
