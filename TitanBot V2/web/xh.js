// Local inspection frame for the exact installed XH meshes. Put the header
// mounting side up even when the original connector is under the deck.
import * as T from 'three';
const $=id=>document.getElementById(id);
const labels={FL:'Left front motor',FR:'Right front motor',RL:'Left rear motor',RR:'Right rear motor',
  ENCF:'Front encoders',ENCR:'Rear encoders',PING:'Front sonar',CAM:'Camera',FAN:'Blower',BLE:'Radio'};
const short={'Base/Monitor_PCB_1':'Monitor board','Permit/Permit_PCB_1':'Permit board',
  'Bay/Y12_Guide_1':'Battery guide','Bay/Y12_Guide_2':'Battery guide',AF07:'Regulator carrier'};
const metal=(color)=>new T.MeshStandardMaterial({color,roughness:.3,metalness:.45});
export function connectorView(scene,parts,leads,data,draw,frame){
  const pick=$('asPort'),travel=$('asTravel'),pin=$('asPin');
  const root=new T.Group(),insert=new T.Group();
  const items=new Map(parts.map(m=>[m.name,m])),modes=[...document.querySelectorAll('[data-as]')];
  const base=new T.Group();
  root.add(base,insert);root.visible=false;scene.add(root);
  let mode='housing',anim,owned=[],ref='RR',materialList=[];
  const ink=metal('#e7bd61'),steel=metal('#c0cfdf'),film=new T.MeshStandardMaterial({color:'#0b594e'});
  const frost=new T.MeshStandardMaterial({color:'#b4dbeb',transparent:true,opacity:.13,depthWrite:false});
  const copper=metal('#eba163'),muted=metal('#7f8c93');
  for(const [k,t] of Object.entries(labels))pick.add(new Option(k+' · '+t,k));
  pick.value=ref;
  function part(parent,geo,mat,x,y,z){
    const m=new T.Mesh(geo,mat);
    owned.push(geo);parent.add(m);m.position.set(x,y,z);return m;
  }
  function local(parent,name,pose,mat){
    const orig=items.get(name),m=new T.Mesh(orig.geometry,mat||orig.material);
    m.applyMatrix4(pose);parent.add(m);return m;
  }
  function cylinder(parent,r,h,mat,x,y,z){
    const m=part(parent,new T.CylinderGeometry(r,r,h,36),mat,x,y,z);
    m.rotation.x=Math.PI/2;
    return m;
  }
  function clear(){
    base.clear();insert.clear();
    for(const g of owned)g.dispose();
    for(const m of materialList){m.map?.dispose();m.dispose()}
    owned=[];materialList=[];
  }
  function cancel(){cancelAnimationFrame(anim);anim=null}
  function setPort(){
    cancel();
    ref=pick.value;
    if(mode==='pockets'&&!['RL','RR'].includes(ref))mode='housing';
    pin.replaceChildren(...data.ports[ref].pins.map((p,i)=>new Option((i+1)+' · '+p.net,String(i))));
    travel.value=0;build(true);
  }
  function build(reset=false){
    clear();
    const row=data.ports[ref],n=row.pins.length,ghost=mode==='contacts',seat=mode==='pockets';
    for(const b of modes)b.setAttribute('aria-pressed',String(b.dataset.as===mode));
    const motor=['FL','FR','RL','RR'].includes(ref);
    $('asMount').hidden=!motor;
    $('asMount').textContent='Inspect '+ref+' motor mount';
    $('asWrong').hidden=seat||!row.other_plugs.length;
    $('asWrong').textContent=row.other_plugs.length?
      'Check the label. The '+row.other_plugs.join(' and ')+' lead'+(row.other_plugs.length===1?'':'s')+' may also reach '+ref+'.':'';
    $('asLimit').hidden=seat;
    $('asAction').hidden=seat;$('asTerminal').hidden=seat;
    const m=new T.Matrix4().makeRotationZ(row.angle*Math.PI/180);
    if(row.side<0)m.multiply(new T.Matrix4().makeRotationX(Math.PI));
    m.setPosition(...row.origin);m.invert();
    if(seat){
      // The board and header are removed to see the pockets from below.
      local(base,'AF07',m);
      for(const id of ['RL','RR']){
        for(let i=1;i<=2;i++){
          local(insert,'Pin_'+id+'.'+i,m,steel);
          const p=items.get('Pin_'+id+'.'+i).geometry;
          p.computeBoundingBox();
          const center=p.boundingBox.getCenter(new T.Vector3()).applyMatrix4(m);
          const sample=new T.MeshStandardMaterial({color:'#68e7da',opacity:.54,transparent:true,depthWrite:false});
          materialList.push(sample);
          cylinder(insert,1.05,2,sample,center.x,center.y,-2.6);
        }
      }
    }else{
      local(base,'Header_'+ref,m,ghost?frost:null);
      local(insert,'Plug_'+ref,m,ghost?frost:null);
      // Small FR4 section with actual hole sizes and pitch. This cropped
      // coupon and straight cut tails only appear in the inspection view.
      const outline=new T.Shape();
      outline.moveTo(-10,-6.6);outline.lineTo(10,-6.6);outline.lineTo(10,6);
      outline.lineTo(-10,6);outline.closePath();
      for(let j=0;j<n;j++){
        const suffix=ref+'.'+(j+1),x=((n-1)*.5-j)*2.5;
        const hole=new T.Path(),r=n===2?.5:.475;
        hole.absarc(x,0,r,0,Math.PI*2,true);outline.holes.push(hole);
        const selected=+pin.value===j;
        local(base,'Pin_'+suffix,m,selected?ink:steel);
        local(insert,'Terminal_'+suffix,m,selected?ink:muted);
        local(insert,'Core_'+suffix,m,copper);
        const sleeve=local(insert,'Sleeve_'+suffix,m);
        const wire=leads.find(([,w])=>w.name===row.pins[j].wire)[1];
        cylinder(insert,wire.r,4.5,sleeve.material,x,0,12.05);
        part(base,new T.RingGeometry(r,n===2?(ref==='CAM'?.925:.975):.875,48),ink,x,0,.006);
      }
      part(base,new T.ExtrudeGeometry(outline,{depth:1.6,bevelEnabled:false,curveSegments:30}),film,0,0,-1.6);
      const cv=document.createElement('canvas');cv.width=1024;cv.height=614;
      const c=cv.getContext('2d');
      c.fillStyle='#e0f5eb';c.font='bold 58px monospace';c.textAlign='center';
      c.fillText(ref,512,ref==='ENCF'?83:524);
      const span=(n-1)*1.25;
      c.fillRect((10-span-.95)*51.2,(2.65+6)*51.2,(span*2+1.9)*51.2,9);
      c.beginPath();c.moveTo((10+span+1.60)*51.2,8.65*51.2);c.lineTo((10+span+1.12)*51.2,9.47*51.2);
      c.lineTo((10+span+2.08)*51.2,9.47*51.2);c.fill();
      const label=new T.MeshBasicMaterial({map:new T.CanvasTexture(cv),transparent:true,depthWrite:false});
      materialList.push(label);part(base,new T.PlaneGeometry(20,12),label,0,0,.011);
    }
    if(reset){
      if(seat)frame([14,-32,41],[0,0,-1.6],25);
      else frame(ghost?[8,-53,18]:[24,-48,30],[0,0,7.5],37);
    }
    refresh();
  }
  function refresh(){
    const seat=mode==='pockets',row=data.ports[ref],v=+travel.value/100;
    insert.position.z=seat?0:v;
    $('asNear').textContent=(short[row.nearest]||row.nearest)+' · '+row.gap.toFixed(3)+' mm';
    $('asSide').textContent=(row.side===1?'Upper':'Lower')+' face · '+row.pins.length+' ways';
    $('asPosition').textContent=v.toFixed(2)+' mm';
    $('asPlay').textContent=v>=data.travel?'Insert':'Withdraw';
    $('asProgress').textContent=seat?'0.50 mm past each pin tip':v===0?'Seated':v<=4.95?
      (4.95-v).toFixed(2)+' mm still inside':(v-4.95).toFixed(2)+' mm clear of rim';
    const p=row.pins[+pin.value];
    $('asWire').textContent=ref+'.'+(+pin.value+1)+' → '+p.end+'  /  '+p.awg+' AWG';
    $('asTab').hidden=!p.installed_tab;
    if(p.installed_tab)$('asTab').textContent='Robot upright · '+p.installed_tab+' motor tab. Verify polarity on the actual motor.';
    $('asGuide').textContent=seat?'View from below with the PCB removed. Green shows a Ø2.10 × 2.00 mm solder envelope inside the revised AF07 pocket. The nearest thread is '+data.pockets.web.toFixed(3)+' mm away.':
      mode==='contacts'?'The selected post and crimp are gold. Contact springs are estimated. The model checks geometry only. Verify retention and continuity on a sample.':
      'Match the slotted face to the line on the PCB. Pin 1 is at the end marked with a triangle. Support the housing and pull straight with power disconnected.';
    $('afHint').textContent=seat?'Rear solder pockets  ·  '+ref:'Inspection view  ·  Cut wire tails  ·  '+ref;
    draw();
  }
  pick.onchange=setPort;
  pin.onchange=()=>build();
  travel.max=data.travel*100;travel.oninput=()=>{cancel();refresh()};
  $('asPlay').onclick=()=>{
    cancel();
    const a=+travel.value,b=a===+travel.max?0:+travel.max,start=performance.now();
    function step(now){
      if(!root.visible)return;
      const u=Math.max(0,Math.min(1,(now-start)/1550));
      travel.value=a+(b-a)*u*u*(3-2*u);refresh();
      if(u<1)anim=requestAnimationFrame(step);
    }
    anim=requestAnimationFrame(step);
  };
  for(const b of modes)b.onclick=()=>{
    cancel();mode=b.dataset.as;
    if(mode==='pockets'&&!['RL','RR'].includes(ref)){pick.value='RR';setPort()}
    else build(true);
  };
  return active=>{
    root.visible=active;$('asPanel').hidden=!active;
    if(active)setPort();else{cancel();clear()}
  };
}
