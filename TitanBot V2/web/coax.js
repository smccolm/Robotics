import {insulated} from '/lead.js';
import * as T from 'three';

const $=id=>document.getElementById(id);
const cameras={
  path:[[-80,-77,240],[-75,0,55],145],
  socket:[[-44,-23,99],[-26,6,62],20],
  tool:[[-42,11,106],[-25.75,6,61],14]
};

export function antennaView(chassis,leads,roof,data,draw,focus){
  const buttons=[...document.querySelectorAll('[data-aq]')];
  const length=$('aqLength'),lift=$('aqLift'),diameter=$('aqDiameter');
  const panel=$('aqPanel'),read=$('aqRead'),note=$('aqNote');
  const [base,wire]=leads.find(([,w])=>w.name==='RF');
  const moving=roof.children.filter(p=>['AQ_plug','AQ_crimp','AQ_ferrule','Base/UFL_mast_1',
    'Base/RF_nut_1','Base/RF_washer_1'].includes(p.name));
  const jacket=new T.Mesh(new T.BufferGeometry(),base.material);
  const gauge=new T.Mesh(new T.CylinderGeometry(.5,.5,26,64),
    new T.MeshStandardMaterial({transparent:true,opacity:.45,depthWrite:false}));
  gauge.rotation.x=Math.PI/2;
  gauge.position.set(data.socket[0],data.socket[1],data.gauge_base+13);
  jacket.visible=gauge.visible=false;
  chassis.add(jacket,gauge);
  let mode='path',current=null;
  function route(row){
    if(row===current)return;
    const pts=row.points.map(p=>new T.Vector3(...p)),path=new T.CurvePath();
    for(let i=1;i<pts.length;i++)path.add(new T.LineCurve3(pts[i-1],pts[i]));
    jacket.geometry.dispose();
    jacket.geometry=insulated(path,450,wire.r);
    current=row;
  }
  function refresh(){
    const tool=mode==='tool',mm=+length.value;
    const row=data.paths.find(r=>r.mm===mm);
    lift.disabled=!data.lifts.some(r=>r.mm===mm);
    if(lift.disabled)lift.value=0;
    const z=+lift.value;
    const measured=z?data.lifts.find(r=>r.mm===mm&&r.z===z):row;
    $('aqTool').hidden=!tool;
    $('aqCable').hidden=tool;
    $('aqSize').textContent=mm.toFixed(2)+' mm';
    $('aqHeight').textContent=z.toFixed(2)+' mm';
    gauge.visible=tool;
    jacket.visible=!tool;
    for(const p of moving){p.visible=!tool;p.position.z=z}
    read.classList.remove('warning');
    if(tool){
      const d=+diameter.value,trial=data.access.find(r=>r.diameter===d);
      const hit=trial.clash_mm3>0,tight=trial.gap_mm<.1;
      $('aqWidth').textContent=d.toFixed(1)+' mm';
      gauge.scale.set(d,1,d);
      gauge.material.color.set(hit?0xff5444:tight?0xffb84a:0x38ecc4);
      read.classList.toggle('warning',tight);
      read.textContent=hit?'Shield collision · '+trial.clash_mm3.toFixed(3)+' mm³':
        'Shield gap · '+trial.gap_mm.toFixed(2)+' mm';
      note.textContent='The cylinder checks straight access with the plug removed. '+(hit?
        'Its edge intersects the shield.':tight?'Very little room for centering error.':
        'Check the real extractor profile and grip before assembly.');
      $('afHint').textContent='Vertical gauge  ·  Plug removed';
    }else{
      route(row);
      jacket.position.z=z;
      read.textContent=measured.gap.toFixed(2)+' mm to '+measured.limit;
      note.textContent=(z?'Rigid lift after unplugging the fan and Bluetooth leads. Support the cable and cover together. ':
        'Minimum jacket gap in the installed model. The tightest bend has an 11.2 mm radius. ')+
        (lift.disabled?'Set 145, 150 or 155 mm to inspect lift.':'The lift study assumes a straight withdrawal.');
      $('afHint').textContent=mode==='socket'?'B10  /  U.FL socket':'B12  /  RG178  ·  Top plate hidden';
    }
    draw();
  }
  function select(key){
    mode=key;
    for(const b of buttons)b.setAttribute('aria-pressed',String(b.dataset.aq===mode));
    refresh();
    frame(key);
  }
  function frame(key){
    const [where,aim,span]=cameras[key];
    const dz=key==='socket'?+lift.value/2:0;
    focus([where[0],where[1],where[2]+dz],[aim[0],aim[1],aim[2]+dz],span+dz*2);
  }
  for(const button of buttons)button.onclick=()=>select(button.dataset.aq);
  diameter.oninput=refresh;
  length.oninput=lift.oninput=()=>{
    refresh();
    if(mode==='socket')frame(mode);
  };
  function open(){
    panel.hidden=false;
    for(const mesh of roof.children)mesh.visible=false;
    for(const [mesh] of leads)mesh.visible=false;
    length.value=150;lift.value=0;diameter.value=4.5;
    select('path');
  }
  function close(){
    panel.hidden=true;
    jacket.visible=gauge.visible=false;
    for(const p of moving)p.position.z=0;
    for(const mesh of roof.children)mesh.visible=true;
  }
  return {open,close};
}
