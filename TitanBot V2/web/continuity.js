// Connect the physical lead selector to the PCB pin and fault studies.
const $=id=>document.getElementById('bc'+id);
export function continuity(data,proof,inspect){
  const match=data.step===proof.step&&data.source===proof.source;
  let lead='';
  const states=new Map(data.kelvin.map(row=>[row[0],row]));
  const fault=$('Case');
  for(const k of states.keys())fault.add(new Option(k==='nominal'?'Both connected':k,k));
  function render(){
    const k=fault.value,open=k.endsWith('open');
    const row=data.currents.find(r=>r[0]===k&&r[1]==='Even'&&r[2]===5.22);
    const meter=states.get(k);
    for(const [i,id] of ['Logic','Power'].entries()){
      const value=row[i+4],pin=i?'AA2.2':'AA1.1';
      const button=$(id);
      button.setAttribute('aria-pressed',String(lead===pin));
      button.querySelector('strong').textContent=value.toFixed(3)+' A';
      button.querySelector('small').textContent=meter[i+6].toFixed(3)+' mΩ';
      button.style.setProperty('--share',(value*100/row[3]).toFixed(3)+'%');
      button.classList.toggle('broken',open&&k.startsWith(pin));
    }
    $('Advice').textContent=(open?'The other lead still connects both boards. ':k==='nominal'?
        'The logic return shares servo current. ':'A resistive joint redirects current through the logic return. ')+
        'Lowest modeled servo voltage is '+row[6].toFixed(3)+' V.';
  }
  fault.onchange=render;
  for(const [id,pin] of [['Power','AA2.2'],['Logic','AA1.1']]){
    $(id).onclick=()=>inspect(pin);
  }
  return name=>{
    lead=name;
    const item=data.leads[name],paired=item?.open_masked;
    $('Return').hidden=!match||!paired;
    $('Peers').hidden=true;
    $('Path').replaceChildren();
    if(!match||!item){
      $('Note').textContent='Pin table does not match the installed model.';
      return;
    }
    for(const p of item.paths){
      const line=document.createElement('div');
      line.textContent=p.a+' ↔ '+p.b;
      $('Path').append(line);
    }
    const pack=name==='W001'||name==='W002';
    $('Note').classList.toggle('warn',paired||pack);
    $('Note').textContent=pack?'Factory battery lead. Never use a resistance meter across the pack. Check the isolated mating harness separately.':
      paired?'A continuity beep can hide an open here. Check each return separately before joining both grounds.':
      name==='RF'?'Disconnect both ends. Check centre and shield separately and verify isolation between them.':
      'Check the isolated lead before attachment. Verify both pin numbers and check adjacent pins for shorts.';
    if(!pack&&item.hidden_peers.length){
      $('Peers').hidden=false;
      $('Peers').querySelector('summary').textContent='Swaps hidden by copper · '+item.hidden_peers.length;
      $('Peers').querySelector('p').textContent=item.hidden_peers.join(' · ')+'. Confirm identities before joining shared nets.';
    }
    if(paired)render();
  };
}
