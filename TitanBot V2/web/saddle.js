import * as T from 'three';

const $=id=>document.getElementById(id);
const signs=[1,-1,-1,1];
export function grade(h){
  if(h.length!==4||!h.every(x=>Number.isFinite(x)&&x>=13.5&&x<=16.5)) return null;
  const c=h.reduce((v,x,i)=>v+x*signs[i],0)/4;
  const step=Math.sign(c)*Math.floor(Math.abs(c)/.025+.5+1e-10);
  return Math.abs(step)<=4 ? step : null;
}

export function saddleView(scene,bot,refresh) {
  const panel=$('saddleLinks'),pair=$('adPair'),apart=$('adApart');
  const preview=new T.Group(), clamps=new T.Group();
  scene.add(preview);
  bot.add(clamps);
  preview.position.set(-78,0,-15);
  const model=[],original=[],mounted=[],motors=[],leads=[],bolts=[];
  // Crop the keel to a 76 x 35 mm patch, including the existing through holes.
  const base=new T.Shape();
  base.moveTo(44,-17.5);base.lineTo(120,-17.5);base.lineTo(120,17.5);base.lineTo(44,17.5);base.closePath();
  for(const x of [73,96])for(const y of [-14.5,14.5]){
    const hole=new T.Path();
    hole.absarc(x,y,1.9,0,2*Math.PI,true);
    base.holes.push(hole);
  }
  const keel=new T.Mesh(new T.ExtrudeGeometry(base,{depth:3,bevelEnabled:false,curveSegments:40}),
    new T.MeshStandardMaterial({color:0x394855,metalness:.72,roughness:.35}));
  keel.receiveShadow=keel.castShadow=true;
  preview.add(keel);
  // Common four-bit tool envelope. Each 2.48 AF pilot enters the modeled
  // 2.50 AF recess before tracking the screw at 0.50 mm per revolution.
  const tools=[];
  function tool(x,y){
    const hex=new T.Shape();
    for(let j=0;j<6;j++){
      const a=j*Math.PI/3,r=2.48/Math.sqrt(3);
      hex[j?'lineTo':'moveTo'](r*Math.cos(a),r*Math.sin(a));
    }
    hex.closePath();
    const body=new T.Group();
    const bit=new T.Mesh(new T.ExtrudeGeometry(hex,{depth:12,bevelEnabled:false}),
      new T.MeshStandardMaterial({color:0x8998af,metalness:.8,roughness:.31}));
    const grip=new T.Mesh(new T.CylinderGeometry(2.55,2.55,9,12),
      new T.MeshStandardMaterial({color:0x12495a,metalness:.4,roughness:.38}));
    grip.rotation.x=Math.PI/2;
    grip.position.z=16.5;
    const mark=new T.Mesh(new T.BoxGeometry(1.1,1.9,.2),new T.MeshStandardMaterial({color:0xffbd54}));
    mark.position.set(1.2,0,21);
    body.add(bit,grip,mark);
    body.position.set(x,y,0);
    preview.add(body);
    return body;
  }
  const readings=[...document.querySelectorAll('#readings input')];
  let side=1,last;
  function collect(part,name,version,layer,pos){
    if(version===10) {
      const gradeNo=Number(name.match(/-G(\d)/)[1]);
      const kind=Number(name[3]);
      part.visible=false;
      const demo=part.clone();
      preview.add(demo);
      model.push({demo,gradeNo,kind});
      for(let i=0;i<4;i++){
        const c=part.clone();
        c.scale.x=i<2?1:-1;
        c.position.y=i%2?-25.5:25.5;
        clamps.add(c);
        mounted.push({c,gradeNo,i});
      }
    }
    if(version!==0)return;
    if(/^(Saddle pillar24 |M3x8 )/.test(name)&&[73,96].includes(pos[0])&&[11,40].includes(pos[1])){
      const post=part.clone();
      post.position.y-=25.5;
      preview.add(post);
      if(pos[2]===22){
        bolts.push(post);
        tools.push(tool(post.position.x,post.position.y));
      }
    }
    if(/^(TT tie |Clamp pad |Shim )/.test(name))original.push(part);
    if(!/^TT (housing|motor can|shaft|terminal|end cap) /.test(name))return;
    const i=(pos[0]<0?2:0)+(pos[1]<0?1:0);
    if(layer==='drive')motors.push([part,i,pos[2]]);
    if(i===0){
      const demo=part.clone();
      demo.position.fromArray(pos);
      demo.position.y-=25.5;
      preview.add(demo);
      model.push({demo,kind:0,z:demo.position.z});
    }
  }
  function select(){
    const code=grade(readings.map(i=>i.valueAsNumber));
    const valid=code!==null;
    const local=valid?code*side:0;
    const id=4+local, dz=.025*local, amount=+apart.value;
    const f=Math.max(0,(amount-24)/76);
    const pull=Math.max(0,Math.min(10,(amount-4)/2));
    preview.position.z=-9-11*f;
    bolts.forEach((bolt,i)=>{
      bolt.position.z=22+pull+25*f;
      bolt.rotation.z=Math.min(5,pull)*4*Math.PI;
      const bit=tools[i];
      bit.visible=amount>0&&amount<24;
      bit.rotation.z=bolt.rotation.z;
      bit.position.z=bolt.position.z+9.65+Math.max(0,4-amount,amount-19)*1.6;
    });
    $('adGrade').textContent=valid?
      'G'+id+' · Shoe '+(.95+dz).toFixed(3)+' mm · Pocket '+(.205+dz).toFixed(3)+' mm · Opposite pair G'+(8-id):
      'Check all four readings or rematch the wheels. No suitable grade. Showing G4 for reference.';
    for(const [link,stem] of [['adCap','AD01'],['adBase','AD02']]){
      $(link).hidden=!valid;
      if(valid)$(link).href='/ad/'+stem+'-G'+id+'.step';
      else $(link).removeAttribute('href');
    }
    pair.textContent=side===1?'FL / RR':'FR / RL';
    pair.setAttribute('aria-pressed',side<0?'true':'false');
    for(const {demo,gradeNo,kind,z} of model){
      demo.visible=kind===0||id===gradeNo;
      demo.position.z=kind===0?z+dz+10*f:kind===1?25*f:kind===2?5*f:17*f;
    }
    refresh();
  }
  pair.onclick=()=>{side=-side;select();};
  apart.oninput=select;
  $('adReset').onclick=()=>{side=1;for(const i of readings)i.value=i.defaultValue;select();};
  for(const i of readings)i.oninput=select;
  function show(on){
    panel.hidden=!on;
    preview.visible=on;
    if(on)select();
  }
  // Taper the last 16 mm of each real motor lead with the moving terminal.
  function wire(parent,w){
    const i=['FL','FR','RL','RR'].indexOf(w.end.split('.')[0]);
    if(i<0)return;
    const tip=new T.Vector3(...w.points.at(-1));
    parent.traverse(o=>{
      if(!o.isMesh||!o.geometry?.attributes.position)return;
      const p=o.geometry.attributes.position,z=new Float32Array(p.count),weight=new Float32Array(p.count);
      const point=new T.Vector3();
      for(let j=0;j<p.count;j++){
        z[j]=p.getZ(j);
        const d=point.fromBufferAttribute(p,j).distanceTo(tip);
        const a=T.MathUtils.clamp((16-d)/14,0,1);
        weight[j]=a*a*(3-2*a);
      }
      leads.push({p,i,weight,z});
    });
  }
  function draw(level,spread){
    clamps.position.z=spread*6;
    if(last===level?.code)return;
    last=level?.code;
    for(const p of original)p.visible=!level;
    for(const {c,i,gradeNo} of mounted)c.visible=!!level&&4+level.code*signs[i]===gradeNo;
    for(const [p,i,z] of motors)p.position.z=z+(level?.offsets[i]||0);
    for(const {p,i,weight,z} of leads){
      const dz=level?.offsets[i]||0;
      for(let j=0;j<p.count;j++)p.setZ(j,z[j]+weight[j]*dz);
      p.needsUpdate=true;
    }
  }
  show(false);
  clamps.visible=false;
  return {collect,wire,show,draw(level,spread){clamps.visible=!!level;draw(level,spread);}};
}
