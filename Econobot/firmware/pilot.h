static const char pilot[] PROGMEM=R"HTML(<!doctype html>
<meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Econobot · Pilot</title><style>
body{margin:18px auto;background:#0d141d;color:white;font:16px system-ui;max-width:480px;padding:0 12px}
header,footer{display:flex;align-items:center;justify-content:space-between}
img{display:block;aspect-ratio:4/3;width:100%;object-fit:contain;background:#030609;border-radius:14px;margin:14px 0}
main{display:grid;grid-template-columns:repeat(3,1fr);gap:9px}
button{background:#243747;color:white;border:1px solid #415465;border-radius:12px;padding:16px 2px;touch-action:none;user-select:none;font-size:16px}
button:active{color:black;background:#74eed2}strong{color:#74eed2}#stop{width:100%;background:#872f3b;margin:12px 0}small{color:#b9c7d9}
</style><header><b>ECONOBOT &nbsp; / &nbsp; E2</b><strong id="state">Connecting</strong></header>
<img id="frame" alt="Waiting for camera"><main></main><button id="stop">Stop · Space</button>
<footer><small>Hold to move · Release to stop</small><small id="age">No picture</small></footer>
<script>
let move='X',stamp=-9999,pending=false,loading=false,held='',lastURL=''
const el=id=>document.getElementById(id)
async function drive(){
 if(pending)return
 if(document.hidden || performance.now()-stamp>550)move='X'
 pending=true
 try{
  const r=await fetch('/drive',{method:'POST',body:new URLSearchParams({key:'__KEY__',move}),signal:AbortSignal.timeout(180)})
  el('state').textContent=r.ok?await r.text():'Rejected'
  if(el('state').textContent!=='Ready')move='X'
 }catch{move='X';el('state').textContent='Link lost'}
 finally{pending=false}
}
async function picture(){
 if(loading || document.hidden)return
 loading=true
 try{
  const r=await fetch('/frame',{cache:'no-store',signal:AbortSignal.timeout(500)})
  if(!r.ok)return
  const url=URL.createObjectURL(await r.blob())
  el('frame').src=url;await el('frame').decode()
  if(lastURL)URL.revokeObjectURL(lastURL)
  lastURL=url;stamp=performance.now()
 }catch{}finally{loading=false}
}
function stop(){held='';move='X';drive()}
function start(c){if(performance.now()-stamp<450 && el('state').textContent==='Ready'){held=move=c;drive()}}
for(const [c,name] of Object.entries({Q:'↶ Q',W:'↑ W',E:'E ↷',A:'← A',S:'↓ S',D:'D →'})){
 const b=document.createElement('button');b.textContent=name;document.querySelector('main').append(b)
 b.onpointerdown=e=>{b.setPointerCapture(e.pointerId);start(c)}
 b.onpointerup=b.onpointercancel=b.onlostpointercapture=stop
}
el('stop').onpointerdown=stop
window.onkeydown=e=>{if(e.repeat)return;const c=e.key.toUpperCase();if(c===' ')stop();else if(/^[QWEASD]$/.test(c))start(c)}
window.onkeyup=e=>{if(e.key.toUpperCase()===held)stop()}
window.onblur=window.onpagehide=document.onvisibilitychange=stop
setInterval(drive,90);setInterval(picture,125)
setInterval(()=>el('age').textContent=performance.now()-stamp<550?'Live · QVGA':'Video stale',100)
</script>)HTML";
