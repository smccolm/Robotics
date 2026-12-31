import * as T from 'three';

const $=id=>document.getElementById('bd'+id);
function heat(csv){
  // The heat ledger has numeric fields only. Keep this open-return study
  // independent of the selectable operating point on the continuity panel.
  const [head,...lines]=csv.trim().split(/\r?\n/).map(line=>line.split(','));
  const cases=lines.map(line=>Object.fromEntries(head.map((key,i)=>[key,+line[i]])));
  $('Load').textContent='Separate fault simulation at '+cases[0].load_A.toFixed(3)+' A. All servo return current plus 50 mA through AA1.1.';
  function update(){
    const rows=cases.filter(r=>r.ambient_C===+$('Start').value&&r.end_K_W===+$('Sink').value&&r.pad_mOhm===+$('Pad').value);
    $('Peaks').replaceChildren();
    for(const r of rows){
      const peak=r['peak_'+$('Duration').value+'_C'];
      const bar=document.createElement('div'),value=document.createElement('strong');
      bar.append(r.AWG+' AWG · '+(r.AWG===26?'prior':'fitted'),value);
      value.textContent=peak>105?'Over 105 °C':peak.toFixed(1)+' °C';
      bar.style.setProperty('--peak',Math.min(100,peak/1.05)+'%');
      bar.classList.toggle('blocked',peak>105);
      $('Peaks').append(bar);
    }
  }
  for(const select of $('Heat').querySelectorAll('select'))select.onchange=update;
  update();
}

export function hostView(data,csv,proof,scene,choose){
  heat(csv);
  const current=data.step===proof.step&&data.source===proof.source;
  const gauge=new T.Mesh(new T.CylinderGeometry(.5,.5,24,48),
    new T.MeshBasicMaterial({transparent:true,opacity:.48,depthWrite:false}));
  gauge.rotation.x=Math.PI/2;
  scene.add(gauge);
  const hide=()=>{gauge.visible=false};
  hide();
  let name='';
  for(let i=1;i<=5;i++){
    const key=document.createElement('button');
    key.textContent='J1.'+i;
    key.onclick=()=>choose('AA1.'+i,true);
    $('Pins').append(key);
  }
  $('Show').onclick=()=>choose(name.startsWith('AA1.')?name:'AA1.1',$('Fit').hidden);
  for(const key of ['Phase','Diameter'])$(key).onchange=()=>choose(name,true);
  function select(tag,active){
    name=tag;
    hide();
    $('Panel').hidden=!name.startsWith('AA1.')&&name!=='AA2.2';
    $('Fit').hidden=!active;
    $('Show').setAttribute('aria-pressed',String(active));
    $('Show').textContent=active?'Back to single lead':'Inspect all five leads';
    if(!active)return;
    const phase=$('Phase').value,d=+$('Diameter').value;
    const row=data.tools.find(([k,s,r])=>name===k&&phase===s&&d===r);
    if(!current||!row){
      $('Verdict').textContent='Access data do not match the fitted model.';
      $('Instruction').textContent='';
      return;
    }
    const [,,,clear,blocks,x,y,z,sign]=row;
    [...$('Pins').children].forEach((b,i)=>b.setAttribute('aria-pressed',String(name==='AA1.'+(i+1))));
    $('Verdict').classList.toggle('blocked',!clear);
    $('Verdict').textContent=clear?'Clear at nominal dimensions':'Blocked by '+blocks.replaceAll('Leads/','').replaceAll('|',' · ');
    $('Instruction').textContent=sign<0?'Solder the underside with the deck off the motor cradles.':
      'Solder J1 before fitting the pan harness. W044 crosses above J1.5.';
    gauge.visible=true;
    gauge.material.depthTest=Boolean(clear);
    gauge.scale.set(d,1,d);
    gauge.position.set(x,y,z+12*sign);
    gauge.material.color.set(clear?0x5fffd6:0xff6538);
    return {phase,sign,blocks:blocks.split('|')};
  }
  return {select,hide};
}
