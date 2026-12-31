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
  // A nominal 62 degree horizontal rectilinear lens, 4:3 output.
  const eye=new T.PerspectiveCamera(2*Math.atan(.75*Math.tan(31*rad))/rad,4/3,.05,5000);
  eye.up.set(0,0,1);eye.position.fromArray(model.eye).sub(pivot.position);
  eye.lookAt(eye.position.clone().add(new T.Vector3(1,0,0)));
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
      mesh.geometry=new T.TubeGeometry(new T.CatmullRomCurve3(points),192,wire.r,10,false);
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
    const bg=scene.background;
    scene.background=new T.Color(0x425a69);
    renderer.setScissorTest(true);
    renderer.setScissor(0,0,w/ratio,h/ratio);
    renderer.setViewport(0,0,w/ratio,h/ratio);
    renderer.render(scene,eye);
    ctx.drawImage(src,0,src.height-h,w,h,0,0,canvas.width,canvas.height);
    renderer.setScissorTest(false);
    renderer.setViewport(box);scene.background=bg;
  }
  function pause(){
    cancelAnimationFrame(raf);raf=0;$('amSweep').textContent='Sweep';
  }
  function apply(){
    set(Number(range.value));draw();
  }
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
  window.addEventListener('leave-compact',pause);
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
    enlarge(false);
    pause();screen=id;reverse=false;
    $('amReverse').textContent='See terminals';
    panel.hidden=screen!=='camera';video.hidden=panel.hidden&&screen!=='drive';
    range.value=0;set(0);
    $('amMode').textContent=screen==='drive'?'PWM estimate':'Bench sweep';
  }
  return {open,set,capture};
}
