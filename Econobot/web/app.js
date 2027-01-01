import {create} from './view.js'
const $=id=>document.getElementById(id),d=await (await fetch('/api')).json(),b=d.budget
const fix=(x,n=2)=>Number(x).toFixed(n),cash=x=>'C$'+fix(x),units=x=>fix(x,1)+' g'
const names=['Studio','Inspect','Service','Drive','Harness','Build ledger','Electronics']
const stills=['hero','wheel','deck','loom','bay','controller','logic','sense','servo','pack','mount'],labels=['Full build','Wheel station','Control deck','Cable routes','Underside','5329','Pico WH','Camera','Servo bank','Pack','Mount']
const rows=arr=>'<dl>'+arr.map(([n,v])=>'<dt><b>'+v+'</b>'+n+'</dt>').join('')+'</dl>'
const heading=(caption,title,text)=>'<div class="kicker">'+caption+'</div><h2>'+title+'</h2><p>'+text+'</p>'
const btn=(id,label,c='')=>'<button class="'+c+'" id="'+id+'">'+label+'</button>'
const file=(path,label)=>'<a class="btn" href="'+path+'" download>'+label+' ↓</a>'
const panel=$('panel'),tools=$('toolbar'),foot=$('foot'),bar=$('hud')
function tabs(el,items,set,index=0){
 el.innerHTML=items.map((v,i)=>'<button class="'+(i===index?'active':'')+'">'+v+'</button>').join('')
 Array.from(el.children).forEach((e,i)=>e.onclick=()=>{for(let b of el.children)b.classList.toggle('active',b===e);set(i)})
}
let viewer,pending,mode=-1,token=0,disconnect=()=>{}
async function load(){
 if(!pending)pending=create($('view'),d)
 return await pending
}
$('headtotal').textContent=cash(b.landed)+'  ·  '+units(b.grams)
$('version').textContent='E2 / '+d.rev
const menu=['studio','inspect','service','drive','harness','ledger','electronics']
tabs($('nav'),names,i=>location.hash=menu[i])
function enter(){const i=menu.indexOf(location.hash.slice(1));show(i<0?0:i).catch(e=>{$('status').textContent=e.message;console.error(e)})}
window.addEventListener('hashchange',enter);enter()
async function show(i){
 mode=i;const n=++token
 disconnect();disconnect=()=>{}
 Array.from($('nav').children).forEach((a,k)=>a.classList.toggle('active',i===k))
 $('picture').hidden=i!==0;$('view').hidden=i===0||i===5
 $('stage').hidden=panel.hidden=i===5;$('ledger').hidden=i!==5
 tools.innerHTML=bar.innerHTML=panel.innerHTML=foot.innerHTML=''
 $('status').textContent='Shared model · '+d.parts.length+' render elements'
 if(i===0)return studio()
 if(i===5)return ledger()
 $('status').textContent='Preparing installed geometry…'
 viewer=await load()
 if(n!==token)return
 $('status').textContent='Geometry checked · '+d.rev
 viewer.enter(['','Build','Service','Drive','Loom','','Electronics'][i])
 foot.innerHTML='<small>Drag to orbit · Wheel to zoom · Right-drag to pan</small>'+btn('fit','Fit view')
 $('fit').onclick=viewer.reset
 ;[null,inspect,service,drive,harness,null,electronics][i]()
}
function studio(){
 const copy=[
  'Four replaceable encoder motors, a removable Li-ion pack and Wi-Fi video on one resin cradle.',
  'Both wheel hands use Nexus 14209 STEP geometry. The 18076 brass coupling seats on the 3 mm shaft. A printed thrust ring sits under the M4 head.',
  'Pico WH in the 5329 carrier. Four motor outputs share a switched battery bus. Component placements follow the board drawing.',
  'Each station disconnects at its rear SH connector. The four motor pairs return to screw terminals. Signals plug into the underside.',
  'Two long rails carry the bank. A pivot gate closes the service end. The power plug remains stationary.',
  'Carrier inspection with the Pico and wiring removed. The screw between the two 3 by 4 servo banks has its own access gap.',
  'WH layout reconstructed on the vendor W outline. Inspect the radio shield, clock, flash, debug socket and regulator.',
  'TimerCamera-X. The OV3660 faces forwards. A wired command link lets the Pico run with its radio off.',
  'The servo rail feeds the camera through a reverse-feed diode. The S4 / S5 screw remains accessible.',
  'Slide the Anker 5K out through the wheel gap. The 5 V plug stays strapped into its saddle.',
  'Deeper motor bridge with recessed M3 fasteners, a continuous nose wall and replaceable gearmotor.'
 ]
 const picture=$('picture'),img=$('photo')
 let zoom=1,x=0,y=0,anchor
 function move(){img.style.transform='translate('+x+'px,'+y+'px) scale('+zoom+')'}
 function fit(){zoom=1;x=y=0;move()}
 function scale(v){zoom=Math.max(.8,Math.min(7,zoom*v));move()}
 picture.onwheel=e=>{e.preventDefault();scale(Math.exp(-e.deltaY*.001))}
 picture.onpointerdown=e=>{anchor=[e.clientX-x,e.clientY-y];picture.setPointerCapture(e.pointerId)}
 picture.onpointermove=e=>{if(anchor){x=e.clientX-anchor[0];y=e.clientY-anchor[1];move()}}
 picture.onpointerup=picture.onpointercancel=()=>anchor=null
 function open(k){
   fit()
   img.src='/build/'+stills[k]+'.png'
   panel.innerHTML=heading('01 / 11    ·    Cycles gallery'.replace('01',String(k+1).padStart(2,'0')),k?labels[k]:'Econobot E2',copy[k])+
     '<div class="thumbs">'+stills.map((id,i)=>'<button class="'+(i===k?'active':'')+'"><img src="/build/'+id+'.png" alt=""><span>'+labels[i]+'</span></button>').join('')+'</div>'+
     rows([['Envelope',fix(d.clearance.length,0)+' × '+fix(d.clearance.width,1)+' × '+fix(d.clearance.height,1)+' mm'],['Installed estimate',units(b.grams)],['Budget margin',cash(1000-b.landed)]])+
     '<a href="#inspect" class="btn">Inspect in 3D →</a><small>Vendor CAD with reconstructed purchased parts. The board artwork and component markings are approximate.</small>'
   panel.querySelectorAll('button').forEach((e,i)=>e.onclick=()=>open(i))
   foot.innerHTML='<small>Scroll to zoom · Drag to pan</small><div class="flex">'+btn('minus','−')+btn('fit','Fit')+btn('plus','+')+'<a id="original" target="_blank" href="'+img.src+'">2400 × 1600 ↗</a></div>'
   $('fit').onclick=fit;$('minus').onclick=()=>scale(.8);$('plus').onclick=()=>scale(1.25)
   tabs(tools,labels,open,k)
 }
 open(0)
}
function inspect(){
 const presets=['Build','Wheel','Board','Battery','Front','Sense','Mount','Pack']
 panel.innerHTML=heading('Installed geometry','Assembly inspector','Orbit and section the same model used by the gallery and motion simulation.')+
 rows([['Wheelbase',2*d.config.axle+' mm'],['Track',2*d.config.track+' mm'],['Tread diameter','48 mm'],['Printed pieces','10 · four designs'],['Controller boards','2 + camera']])+
 '<label><input type="checkbox" id="cut"> Section along the axle</label><div class="row">Offset <output id="offset"></output></div><input aria-label="Section offset" type="range" min="-93" max="93" step=".1" value="74" id="plane">'+
 '<h3>Print files</h3><small>Choose a shape. Dimensions are in mm. Check cured fit before printing the set.</small>'+
 '<select id="custom" aria-label="Custom component">'+b.items.filter(p=>p.used_g).map(p=>'<option value="'+p.id+'">'+p.id+' · '+p.name+' × '+p.qty+'</option>').join('')+'</select><div id="files" class="links"></div>'+
 '<small>The section clips the mesh. Open surfaces at the cut are intentional.</small>'
 function section(){$('offset').textContent=$('plane').value+' mm';viewer.slice($('cut').checked?+$('plane').value:null)}
 $('cut').onchange=section;$('plane').oninput=()=>{$('cut').checked=true;section()};section()
 $('custom').onchange=()=>{const id=$('custom').value;$('files').innerHTML=file('/cad/'+id+'.step','STEP')+file('/cad/'+id+'.stl','STL')}
 $('custom').onchange()
 tabs(tools,['Full build','Front left','Controller','Underbody','Front','Camera','Mount','Pack'],i=>{viewer.fit(presets[i])})
}
function service(){
 const run=token;let kind=0,v=0,playing=0,then=performance.now()
 function select(i){
  kind=i;v=0;playing=0
  viewer.enter('Service');viewer.fit(i?'Hatch':'Service')
  panel.innerHTML=heading('Service motion',i?'Battery swap':'Wheel change',
    i?'Turn the motor switch off. Swing the gate out by its tip, slide the pack straight back off the fixed USB-C plug and withdraw it between the wheels. Charge off the robot.':
    'Support the chassis. Unscrew all four M4 retainers, clear the thrust rings, then slide the wheels off the hexes. Couplings stay on the shafts.')+
    '<h3 id="operation"></h3><input id="amount" aria-label="Separation" type="range" min="0" max="1000" value="0"><div class="row">'+btn('remove','Remove','primary')+btn('install','Install')+btn('pause','Pause')+'</div>'+
    rows(i?[['Pack to tread on slide',fix(d.verification.service.packToWheel)+' mm'],['Gate to tread · lower bound',fix(d.verification.service.gateToWheel)+' mm'],['Rail allowance / side',fix(d.verification.service.railSideGap)+' mm'],['Port','5 V · 3 A']]:
[['Retainer','M4 × 0.7'],['Shoulder','10 mm AF'],['Fastener turns','9.4 nominal'],['Wheel to chassis side',fix(d.verification.wheelToChassisSide.FL)+' mm']])+
    '<small>1,001 checked positions on the service path. Supports omitted. Hand access, friction and torque need bench checks. The dock stays wired. Port alignment and the required insertion force need a physical fit check.</small>'
  $('amount').oninput=()=>{playing=0;v=+$('amount').value/1000;paint()}
  $('remove').onclick=()=>{if(v===1)v=0;playing=1}
  $('install').onclick=()=>{if(v===0)v=1;playing=-1}
  $('pause').onclick=()=>playing=0
  paint()
 }
 function paint(){
  viewer.motion(v,kind?'Door':'Wheel')
  $('operation').textContent=v===0?'Seated':v===1?'Separated':kind?(v<.27?'Swing gate':v<.48?'USB-C engagement':'Slide between wheels'):(v<.31?'Turn retainers':v<.55?'Clear fasteners':'Slide along axles')
  $('amount').value=Math.round(v*1000)
 }
 function animate(now){
   if(mode!==2||token!==run)return
   if(playing){v=Math.max(0,Math.min(1,v+playing*Math.min(60,now-then)/9500));paint();if(v===0||v===1)playing=0}
   then=now;requestAnimationFrame(animate)
 }
 tabs(tools,['Wheel sets','Battery swap'],select);select(0);requestAnimationFrame(animate)
}
function electronics(){
 const c=d.circuits
 const scenes=['Electronics','Carrier','Logic','Header','Pins','Motor','Sense','Fuse']
 const titles=['Control deck','Kitronik 5329','Pico WH','Breakout sockets','S4 / S5 mounting gap','Encoder connector','Camera link','Battery fuse']
 const story=[
 'The switched pack feeds four bridges and the servo rail. Use the Pico WH with the radio disabled. Kitronik advises against wireless use on this supply.',
 'Carrier and mounting screws isolated. The I²C command bus shares GP8 and GP9. The breakout uses physical Pico pin numbers.',
 'Isolated WH assembly. The STEP perimeter, LED, USB and switch are from Raspberry Pi. Other visible packages follow the populated board reference.',
 'Look into the socket tunnels and inspect the solder side. Four A/B pairs and four power pairs use eight shells. GP4 and GP5 share the UART shell.',
 'Two four-channel servo banks leave the centre clear. A driver approaches along the screw axis.',
 'The six-way rear plug carries two motor wires, 3.3 V, return and A/B. The vendor CAD encloses the sensor pair.',
 'M5Stack U082-X runs the camera and local Wi-Fi. The 3.3 V UART to the Pico carries drive requests and status. Open Drive for a simulated view or the camera hotspot for hardware.',
 'Deck hidden for inspection. The 2 A fuse sits in the positive lead. The carrier opens to the outside. See Installed to follow both leads to VIN.'
 ]
 function select(i){
    viewer.trace('all',i<6,scenes[i]);viewer.fit(scenes[i])
    const stats=[
        [['Component records',c.componentEntries],['Checked terminals',c.contacts],['Controller I²C','0x6C']],
        [['Bridge channels','4'],['IC + package records',d.components.filter(v=>v.board==='5329').length]],
        [['Mounted packages',d.components.filter(v=>v.board==='Pico WH').length],['Signal rows','2 × 20']],
        [['Crimped contacts','20'],['Unused cavity','0']],
        [['Radial clearance',fix(c.boardScrews[1].headRadialReserve)+' mm'],['Driver clearance',fix(c.boardScrews[1].toolRadialReserve)+' mm']],
        [['A/B edges per turn',fix(d.config.ratio*d.config.edges)],['Logic supply','3.3 V']],
        [['Imager','OV3660'],['Sensor height','112 mm'],['UART','19,200 baud']],
        [['Fuse',c.fuseA+' A'],['Duty-limited stall estimate',fix(c.limitedA)+' A'],['Unrestricted estimate',fix(c.unlimitedA)+' A']]
    ]
    panel.innerHTML=heading('E2 / electrical review',titles[i],story[i])+rows(stats[i])+
      (i<6?'':'<label><input id="skin" type="checkbox"> Show insulation</label>')+
      '<h3>Interface checks</h3><select id="net" aria-label="Interface">'+c.interfaces.map(([n],k)=>'<option value="'+k+'">'+n+'</option>').join('')+'</select><p id="tree"></p><p id="risk" class="note"></p>'+
      '<div class="links">'+file('/build/components.csv','Parts map')+file('/build/circuits.json','Audit')+'</div>'+
      '<small>Package placement and board artwork include reconstructions. Internal bought-board nets, hidden parts and hardware behavior remain unverified.</small>'
    if($('skin'))$('skin').onchange=()=>viewer.trace('all',$('skin').checked,scenes[i])
    $('net').onchange=()=>{
      const [,desc,risk]=c.interfaces[+$('net').value];$('tree').textContent=desc;$('risk').textContent=risk
    }
    $('net').value=[0,2,1,3,4,6,4,0][i]
    $('net').onchange()
 }
 tabs(tools,['Installed','Carrier','Pico WH','Underside','Screw','Encoder','Camera','Fuse'],select)
 select(0)
}
function harness(){
 const c=d.clearance
 panel.innerHTML=heading('Installed routes','Harness','Trace a branch to its termination. The lengths follow nominal paths. Include service allowance and any inline devices when cutting.')+
 '<select id="wire" aria-label="Circuit"><option value="allLeads">All conductors</option><option value="all">Installed</option>'+
 d.leads.map(w=>'<option value="'+w.id+'">'+w.id+' · '+w.source+' → '+w.dest+'</option>').join('')+'</select><div id="wireinfo"></div>'+
 '<div class="flex">'+btn('locate','Frame circuit')+btn('nextnet','Next →')+'</div>'+
 '<label><input id="skin" type="checkbox" checked> Insulate fuse and camera splices</label>'+
 rows([['Tread gap',fix(c.leadToTread)+' mm'],['Nearest solid',fix(c.leadToSolid,3)+' mm'],['Sampled jacket gap',fix(d.wires.minGap,3)+' mm'],['Smallest bend',fix(Math.min(...d.leads.map(w=>w.bend)))+' mm'],['Frame samples',c.frameChecks.toLocaleString()],['Checked terminals',d.circuits.contacts]])+
 '<small>Static samples. Contact inside the matching terminal is intentional. Additional checks use the chassis and fasteners even at these locations.</small>'+
 file('/build/harness.csv','Connection schedule')
 const el=$('wire')
 el.onchange=$('skin').onchange=()=>{
   const id=el.value,w=d.circuits.wires[id];viewer.trace(id,$('skin').checked)
   $('locate').disabled=!w
   $('wireinfo').innerHTML=w?'<h3>'+w.source+' → '+w.destination+'</h3><small>'+w.function+'</small>'+rows([['Length',w.mm+' mm'],['Bend radius',w.minRadius+' mm']]):'<small>24 drive conductors · 2 supply paths · 3 sense paths</small>'
 }
 $('locate').onclick=()=>viewer.frameWire(el.value)
 $('nextnet').onclick=()=>{el.selectedIndex=el.selectedIndex<2||el.selectedIndex===el.length-1?2:el.selectedIndex+1;el.onchange();viewer.frameWire(el.value)}
 el.onchange()
 tabs(tools,['Side','Controller','Underbody','Motor outlet','Camera','Fuse'],i=>viewer.fit(['Loom','Board','Battery','Motor','Sense','Fuse'][i]))
}
function drive(){
 let socket=new WebSocket('ws://'+location.host+'/drive'),keys=new Set(),trace=[],state='course'
 function send(command,reset=false,drive=[0,0,0]){
   state=command
   if(socket.readyState===1)socket.send(JSON.stringify({state,reset,drive}))
 }
 tabs(tools,['Course','Follow','Camera POV'],i=>viewer.follow(i))
 panel.innerHTML=heading('Live simulation','Drive lab','Follow a 30 s course or hold W A S D to translate and Q E to rotate. Space stops motion.')+
 '<div class="flex">'+btn('run','Course','primary')+btn('stop','Stop')+btn('pause','Pause')+'</div>'+
 '<div id="keys" class="grid">'+['Q ↶','W ↑','E ↷','A ←','S ↓','D →'].map(x=>btn('k'+x[0],x)).join('')+'</div>'+
 '<div class="row"><span id="phase">Starting</span><output id="speed"></output></div><div class="row"><span class="out" id="watts">—</span><span id="bus"></span></div>'+
 '<canvas id="scope" width="640" height="176" aria-label="Recent battery power"></canvas><small id="scale"></small>'+
 '<table><thead><tr><th>Wheel</th><th>rpm</th><th>Δ ticks</th><th>mA</th><th>PWM</th></tr></thead><tbody id="live"></tbody></table><div id="meter"></div>'+
 '<small>Planar traction model with simulated pose feedback. One tick window is 20 ms. Simulated video only.</small><a class="btn" rel="noopener" target="_blank" href="http://192.168.4.1/">Open camera remote &nearr;</a><small>Join the E2 camera hotspot first. Hardware uses a separate hold-to-drive control.</small>'
 function manual(){
    const axis=(x,y)=>Number(keys.has(x))-Number(keys.has(y))
    send(keys.size?'manual':'stop',false,[.19*axis('w','s'),.19*axis('a','d'),1.55*axis('q','e')])
 }
 const valid=k=>'wasdqe'.includes(k)&&k.length===1
 function press(k,on){
   if(!valid(k)||keys.has(k)===on)return
   if(on)keys.add(k);else keys.delete(k)
   $('k'+k.toUpperCase()).classList.toggle('selected',on);manual()
 }
 function clear(){for(const k of [...keys])press(k,false)}
 const down=e=>{
   if(e.ctrlKey||e.altKey||e.metaKey)return
   if(e.code==='Space'){e.preventDefault();clear();send('stop')}
   else press(e.key.toLowerCase(),true)
 },up=e=>press(e.key.toLowerCase(),false)
 for(const key of 'wasdqe'){
   const el=$('k'+key.toUpperCase())
   el.onpointerdown=e=>{el.setPointerCapture(e.pointerId);press(key,true)}
   el.onpointerup=el.onpointercancel=el.onlostpointercapture=()=>press(key,false)
   el.oncontextmenu=e=>e.preventDefault()
 }
 window.addEventListener('keydown',down);window.addEventListener('keyup',up);window.addEventListener('blur',clear)
 const ping=setInterval(()=>{if(keys.size)manual()},100)
 let previous='course'
 $('stop').onclick=()=>{clear();send('stop')}
 $('run').onclick=()=>{clear();trace=[];send('course',true)}
 $('pause').onclick=()=>{if(state==='pause')send(previous);else{clear();previous=state;send('pause')}}
 socket.onopen=()=>send(state,true)
 socket.onclose=()=>{if(mode===3)$('phase').textContent='Disconnected · reopen Drive'}
 const ctx=$('scope').getContext('2d')
 socket.onmessage=e=>{
   const s=JSON.parse(e.data)
   if(s.rev!==d.rev){socket.close();return}
   viewer.update(s)
   $('pause').textContent=s.state==='pause'?'Resume':'Pause'
   $('phase').textContent=s.fault||((s.state==='pause'?'Paused · ':s.phase+' · ')+fix(s.t,1)+' s')
   $('speed').textContent=fix(Math.hypot(s.v[0],s.v[1])*100,1)+' cm/s'
   $('watts').textContent=fix(s.power)+' W'
   $('bus').textContent=fix(s.volts)+' V · '+fix(s.amps,3)+' A'
   $('live').innerHTML=d.stations.map(([id],i)=>'<tr><td>'+id+'</td><td>'+fix(s.rpm[i],0)+'</td><td>'+s.ticks[i]+'</td><td>'+fix(s.current[i]*1000,0)+'</td><td>'+fix(s.duty[i]*100,0)+'%</td></tr>').join('')
   $('meter').innerHTML=rows([['Modeled charge',fix(100*s.soc,1)+'%'],['Travel',fix(s.dist)+' m'],['Heading',Math.round((s.pose[2]*180/Math.PI%360+360)%360)%360+'°'],['Energy',fix(s.wh*1000)+' mWh']])
   if(s.state!=='pause'){trace.push(s.power);if(trace.length>200)trace.shift()}
   const top=Math.ceil(Math.max(2,...trace))
   $('scale').textContent='Pack power 0–'+top+' W · 8 s window · Peak '+fix(s.peak)+' W'
   ctx.clearRect(0,0,640,176);ctx.lineWidth=1;ctx.strokeStyle='#2b404e';ctx.beginPath()
   for(let y=1;y<4;y++){ctx.moveTo(0,44*y);ctx.lineTo(640,44*y)}ctx.stroke()
   ctx.lineWidth=3;ctx.strokeStyle='#63e5c7';ctx.beginPath()
   trace.forEach((w,i)=>ctx.lineTo(638-(trace.length-1-i)*3.18,172-w/top*168));ctx.stroke()
 }
 disconnect=()=>{
   clearInterval(ping);socket.onmessage=socket.onclose=null;socket.close()
   window.removeEventListener('keydown',down);window.removeEventListener('keyup',up);window.removeEventListener('blur',clear)
 }
}
function ledger(){
 const table=(labels,lines)=>'<div class="scroll"><table><thead><tr>'+labels.map(z=>'<th>'+z+'</th>').join('')+'</tr></thead><tbody>'+lines.map(line=>'<tr>'+line.map(x=>'<td>'+x+'</td>').join('')+'</tr>').join('')+'</tbody></table></div>'
 const groups=Object.values(b.groups)
 const num=(id,label,v)=>'<label>'+label+' <input id="'+id+'" type="number" min="0" step=".01" value="'+v+'"></label>'
 let sum=0,g=0
 $('ledger').innerHTML=heading('Single build  /  '+b.review,'E2 build ledger',b.destination+'. Canadian dollars. Single-unit rates even for repeated parts. Installed mass excludes bench tools, spares and charger.')+
 '<div class="cards">'+[['Allocated build',cash(b.landed)],['With full resin bottle',cash(b.bottle)],['Installed mass',units(b.grams)],['Freight provision',cash(b.shipping)]].map(([n,v])=>'<div>'+n+'<b>'+v+'</b></div>').join('')+'</div>'+
 '<p class="note">Hold for verification. These are stock observations and cost provisions. Obtain landed checkout quotes, verify the fitted hardware and bench-test the electrical interface before ordering a complete set.</p>'+
 '<h3>Subassemblies</h3>'+table(['Group','Items','Landed share','Installed','Running cost','Running mass'],groups.map(x=>[x.label,cash(x.cad),cash(x.landed),units(x.grams),cash(sum+=x.landed),units(g+=x.grams)]))+
 '<small>Allocate freight within each order by goods value. Allocate common provisions by total goods value. Calculations use unrounded costs.</small>'+
 '<h3>Checkout sensitivity</h3><p>Enter combined adjustments in CAD before tax. The baseline stays fixed. Include currency fees on additional freight in the adjustment.</p>'+
 '<div class="flex">'+num('fx','CAD per USD',b.fx)+'<label>Extra charges <input id="extra" type="number" step=".01" value="0"></label><label><input id="bottle" type="checkbox" style="width:auto"> Buy 1 L</label> <output class="out" id="what"></output></div>'+
 '<h3>Orders and availability</h3>'+table(['Shop','Goods','Shipping budget','Settlement'],Object.entries(b.shops).map(([id,[fr,c]])=>[id,cash(b.orders[id]),cash(fr),c]))+
 '<div class="flex">'+Object.entries({...b.reserves,'FX fee':b.conversion,GST:b.gstCAD,PST:b.pstCAD}).map(([k,v])=>'<span class="pill">'+k+' '+cash(v)+'</span>').join(' ')+'</div>'+
 '<h3>All parts</h3><p>Open a part to check its supplier. “Listed” means an in-stock signal without a verified quantity. Resin entries link to the material and include a 35% print allowance.</p>'+
 table(['Part / source','Seller','Qty','Observed','Unit','Goods','Landed share','Mass','Basis'],b.items.map(x=>['<a target="_blank" rel="noopener" href="'+x.url+'">'+x.name+' ↗</a>',x.shop,x.qty,x.used_g?fix(x.used_g,1)+' g':x.stock,x.currency+' '+fix(x.unit,3),cash(x.cad),cash(x.landed),units(x.mass),x.mass_basis]))+
 '<h3>Motion trials</h3><p>Runtime assumes 79% usable energy from 18 Wh, with camera traffic included. The loop uses simulated ground truth. No real-world endurance or localization test has been run.</p>'+
 table(['Trial','Seconds','Mean W','Peak W','Peak A','Low V','Metres','Est. min','Controller'],d.trials.map(x=>[x.name,fix(x.seconds),fix(x.meanW),fix(x.peakW),fix(x.peakA,3),fix(x.lowV),fix(x.metres),x.minutes?fix(x.minutes,0):'—',x.fault||'Running']))+
 '<div class="links">'+file('/build/orders.csv','Cost worksheet')+file('/build/trials.json','Trials')+file('/build/clearance.json','Clearances')+file('/build/verification.json','Verification')+'</div>'
 const usd=b.items.reduce((t,p)=>t+(p.currency==='USD'?p.qty*p.unit:0),0)
 function calc(){
    const x=($('bottle').checked?b.bottle:b.landed)+(+$('extra').value+(+$('fx').value-b.fx)*usd*(1+b.fxFee))*(1+b.gst+b.pst)
    $('what').textContent=cash(x)+' · '+cash(Math.abs(1000-x))+(x<1000?' left':' over')
    $('what').style.color=x<1000?'var(--green)':'var(--warm)'
 }
 for(const id of ['bottle','extra','fx'])$(id).oninput=calc
 calc()
}
