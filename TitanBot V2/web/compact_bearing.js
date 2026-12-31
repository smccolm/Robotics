// Rigid, ideal rolling with the inner ring held by the pin. The velocity
// of the ball centre is half the speed at the outer rolling circle.
export function rollingAngles(turn,diameter,pitch){
  const cage=turn*(1+diameter/pitch)/2;
  return {cage,spin:cage*pitch/diameter};
}

export function openBearing(T,data){
  const group=new T.Group();
  const metal=(color,roughness,metalness)=>new T.MeshStandardMaterial({color,roughness,metalness});
  function component(name,material){
    const [v,t]=data.shapes[name],g=new T.BufferGeometry();
    g.setAttribute('position',new T.Float32BufferAttribute(v.flat(),3));
    g.setIndex(t.flat());g.computeVertexNormals();
    const part=new T.Mesh(g,material);part.name='MR52ZZ-'+name;group.add(part);
    return part;
  }
  const inner=component('inner',metal('#8c9daf',.33,.65));
  const outer=component('outer',metal('#c2cad7',.29,.72));
  const rear=component('rear',metal('#5b697a',.37,.58));
  const cage=component('cage',metal('#d59d51',.38,.55));
  const first=component('ball',metal('#e0edf9',.18,.82));
  const balls=data.centers.map((p,i)=>{
    const ball=i?first.clone():first;
    ball.name='MR52ZZ-ball-'+i;group.add(ball);
    return {ball,start:new T.Vector3(...p)};
  });
  // Surface ink marks expose rotation on the otherwise axisymmetric rings.
  function mark(owner,r){
    const stripe=new T.Mesh(new T.PlaneGeometry(.065,.24),new T.MeshBasicMaterial({color:0x114157}));
    stripe.position.set(0,r,1.251);owner.add(stripe);
  }
  mark(inner,1.255);mark(outer,2.245);
  const z=new T.Vector3(0,0,1);
  function pose(turn){
    const motion=rollingAngles(turn,data.diameter,data.pitch);
    outer.rotation.z=rear.rotation.z=turn;
    cage.rotation.z=motion.cage;
    for(const {ball,start} of balls){
      ball.position.copy(start).applyAxisAngle(z,motion.cage);
      ball.rotation.z=motion.spin;
    }
    return motion;
  }
  pose(0);
  return {group,pose};
}
