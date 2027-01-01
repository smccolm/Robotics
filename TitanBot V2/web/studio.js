// The rendered and interactive views use the same installed geometry.
const $=id=>document.getElementById('az'+id);
const frames=[
  ['compactAF','Full build','Compact V2 · 4195','The complete chassis with the camera, jaws, controls and all four wheel assemblies fitted.','built'],
  ['wheelCompact','Wheel','Front left wheel','Nine smooth steel pins sit behind the removable turbine plate. Three recessed M2 screws secure the P60 assembly.','wheel'],
  ['wheelDome','Drive side','Drive flange and pickup','A printed socket drives the hex register. The printed drive houses one Radial Magnets 9042. See the pickup cutaway for its seat.','dome'],
  ['wheelRoot','Hubcap','Turbine plate','Nine stops capture the pins. The black plate has satin vanes and a polished center.','root'],
  ['wiringAF','Deck','Deck wiring','The roof and its leads are lifted away. Follow the motor pairs below the deck and the three servo runs at the front.','entry'],
  ['pcbAF','PCB','AF01 control deck','The etched copper, plated bores and mask openings come from the installed four-layer deck. Separate the layers to follow an internal connection.','pcb'],
  ['controllerB10','Controller','ESP32-S3-DevKitC-1U','B10 · N16R8. The external antenna lead is unplugged here to expose the socket. Component placement follows Espressif’s v1.1 drawing.','controller'],
  ['motorAZ','4195','4195 motor and encoder','The inboard PH plug carries motor power and quadrature feedback. The vented casing follows a related TT drawing. Verify the purchased lot.','mount'],
  ['feedback','Feedback','Rotor and hub','The axle card compares the 4195 motor encoder with a TMAG5273A1 reading a diametric magnet in the wheel drive.','feedback'],
  ['service','Service','Local probe plugs','Each power module lifts with one four-way JST ZH plug. AF01 carries both probe signals back to the ADC.','plugs'],
  ['cradleAH','Cradle','Pickup mount','A printed extension locates the Hall pickup on the stationary motor cradle.','mount'],
  ['servoAZ','Servo board','Servo distribution','Two power posts enter J3 from the deck. The output switch feeds the three servo plugs on J4, J5 and J6.','W043'],
  ['hostBD','J1 socket','Servo controller socket','Five header pins connect J1 directly to the deck. J2 and J7 carry bias power and permit return. Disconnect the servo plugs before lifting the board vertically.','j1'],
  ['probeBE','Heat probes','Driver temperature probes','Two separate probes on the right motor driver. Follow each wire back to the deck.','Q0A'],
  ['tapAK','Jaw lead','Right jaw bypass','Murata 226 M2C · 22 µF, 25 V. The black CH2 seal protects the two power joints. The light blue signal wire bypasses the seal.','W049'],
  ['jointAK','Inside seal','Bypass joints','The red supply and black return run through two 2.6 mm insulation windows. The capacitor leads bridge these conductors. Seal removed for inspection.','W050'],
  ['terminalsAM','Camera leads','Camera feed','Power and return at the back of the moving camera head. Inspect the loop in the Camera tab.','CAM1'],
  ['cameraAM','Camera','Pan assembly','The front view shows the camera guides, tilted lens and pan servo.','CAM2'],
  ['socketAQ','RF socket','Controller socket','The push-on coax connector seats on the controller module. Inspect the feed with the upper tray hidden.','RF'],
  ['coaxAQ','Antenna','Antenna feed','The coax follows the deck from the controller to the rear bulkhead. The roof and neighbouring leads are hidden.','RF'],
  ['hatchY11','Battery hatch','Side-mounted battery hatch','The four screws along the sides release the 85 × 77 mm hatch. Leave the two screws at each end in place to retain the printed frame.','battery'],
  ['controlsAF','Controls','Rear controls','The two recessed levers sit behind a single printed guard. The pack leads enter the deck from below.','BAT1'],
  ['powerBA','Servo input','J3 socket','Two posts carry power and return directly from AA2 into J3. The terminal internals are an engineering estimate.','entry']
];
const url=key=>'/studio/'+key+'.png';

export function studio(inspect,boards){
  const selector=$('Board');
  const pcbIndex=frames.findIndex(row=>row[4]==='pcb');
  selector.add(new Option('PCB close-ups…',''));
  selector.add(new Option('AF01 · Control deck','AF01'));
  for(const [id,board] of Object.entries(boards))selector.add(new Option(id+' · '+board.label,id));
  const photo=$('Photo'),canvas=$('Canvas'),list=$('List');
  let index=0,zoom=1,x=0,y=0,drag;
  const clamp=(a,b)=>Math.min(b,Math.max(-b,a));
  function draw(){
    const w=canvas.clientWidth,h=canvas.clientHeight,size=Math.min(w,h*1.5);
    x=clamp(x,Math.max(0,(size*zoom-w)/2));
    y=clamp(y,Math.max(0,(size*zoom/1.5-h)/2));
    photo.style.transform='translate('+x+'px,'+y+'px) scale('+zoom+')';
    $('Fit').textContent=zoom===1?'Fit':Math.round(zoom*100)+'%';
    $('Out').disabled=zoom===1;
    $('In').disabled=zoom===6;
  }
  function scale(next,dx=0,dy=0){
    next=Math.max(1,Math.min(6,next));
    x=dx+(x-dx)*next/zoom;y=dy+(y-dy)*next/zoom;
    zoom=next;draw();
  }
  function pick(i,card){
    index=(i+frames.length)%frames.length;
    const pcb=index===pcbIndex;
    const info=pcb&&Object.hasOwn(boards,card)&&boards[card];
    const [key,label,title,desc,lead]=info?['card'+card,info.label,card+' · '+info.label,
      info.source+'. '+(info.custom?info.notes:'Exterior reconstruction. Internal artwork is unverified.'),'pcb']:frames[index];
    selector.value=pcb?(info?card:'AF01'):'';
    const series=pcb&&(info||card==='AF01');
    $('Index').textContent=series?'PCB '+selector.selectedIndex+' / '+(selector.length-1):
      String(index+1).padStart(2,'0')+' / '+frames.length;
    if(series||location.hash.startsWith('#compact-studio?board='))
      history.replaceState(null,'',series?'#compact-studio?board='+card:'#compact-studio');
    $('Inspect').textContent=lead==='battery'?'Inspect battery bay \u2192':lead==='pcb'?'Inspect PCB layers →':lead==='controller'?'Inspect controller in 3D →':lead==='dome'?'Inspect drive side →':lead==='root'?'Inspect hubcap →':lead==='wheel'?'Inspect wheel assembly →':['mount','feedback','built','plugs','j1','entry'].includes(lead)?'Inspect in 3D →':'Trace '+lead+' in 3D →';
    document.getElementById('afTitle').textContent=title;
    document.getElementById('afDesc').textContent=desc;
    photo.alt=title+'. '+desc;
    if(photo.getAttribute('src')!==url(key)){
      $('Loading').textContent='Loading '+label.toLowerCase()+'…';
      photo.src=url(key);$('Open').href=photo.src;
    }
    [...list.children].forEach((b,j)=>b.setAttribute('aria-pressed',String(j===index)));
    scale(1);
  }
  selector.onchange=()=>{
    const code=selector.value;
    pick(code?pcbIndex:0,code);
  };
  photo.onload=()=>{$('Loading').textContent='';draw()};
  photo.onerror=()=>{$('Loading').textContent='Render unavailable'};
  $('Inspect').onclick=()=>{const key=frames[index][4];if(key==='battery')location.hash='view-battery';else if(key==='pcb')location.hash=selector.value==='AF01'?'view-deck':'view-deck?board='+selector.value;else if(key==='dome')location.hash='wheel-dome';else if(key==='root')location.hash='wheel-face';else if(key==='wheel')location.hash='wheel-assembled';else inspect(key)};
  function advance(delta){
    if(index===pcbIndex&&location.hash.startsWith('#compact-studio?board=')){
      const count=selector.length-1;
      pick(index,selector.options[1+(selector.selectedIndex-1+delta+count)%count].value);
    }else pick(index+delta);
  }
  $('Prev').onclick=()=>advance(-1);
  $('Next').onclick=()=>advance(1);
  $('In').onclick=()=>scale(zoom*1.5);
  $('Out').onclick=()=>scale(zoom/1.5);
  $('Fit').onclick=()=>scale(1);
  canvas.onkeydown=e=>{
    const act={ArrowLeft:'Prev',ArrowRight:'Next','+':'In','=':'In','-':'Out',Home:'Fit'}[e.key];
    if(act){e.preventDefault();$(act).click()}
  };
  function zoomHere(e,next){
    const b=canvas.getBoundingClientRect();
    scale(next,e.clientX-b.x-b.width/2,e.clientY-b.y-b.height/2);
  }
  canvas.addEventListener('wheel',e=>{
    e.preventDefault();zoomHere(e,zoom*Math.exp(-e.deltaY*.0016));
  },{passive:false});
  canvas.ondblclick=e=>zoomHere(e,zoom===1?2.5:1);
  canvas.onpointerdown=e=>{
    canvas.setPointerCapture(e.pointerId);
    drag=[e.clientX-x,e.clientY-y];
  };
  canvas.onpointermove=e=>{if(drag){x=e.clientX-drag[0];y=e.clientY-drag[1];draw()}};
  canvas.onlostpointercapture=()=>{drag=null};
  new ResizeObserver(draw).observe(canvas);
  const bar=document.getElementById('afBar');
  new ResizeObserver(()=>document.getElementById('afStage').style.setProperty('--tab-end',bar.offsetTop+bar.offsetHeight+10+'px')).observe(bar);
  return active=>{
    $('Stage').hidden=$('Panel').hidden=!active;
    if(!active)return;
    if(!list.children.length)frames.forEach(([key,name],i)=>{
      const b=document.createElement('button'),img=new Image();
      img.src=url(key);img.alt='';img.decoding='async';
      b.append(img,name);b.onclick=()=>pick(i);
      list.append(b);
    });
    const board=new URLSearchParams(location.hash.split('?')[1]).get('board');
    if(board)return pick(pcbIndex,board);
    pick(location.hash==='#dome-still'?frames.findIndex(r=>r[0]==='wheelDome'):location.hash==='#root-still'?frames.findIndex(r=>r[0]==='wheelRoot'):location.hash==='#wheel-still'?frames.findIndex(r=>r[0]==='wheelCompact'):index);
  };
}
