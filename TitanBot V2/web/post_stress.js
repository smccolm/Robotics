// Display the actual skin of the solved tetrahedral mesh in its local frame.
// Nodal colours are volume-weighted. Peak and p99 use the unsmoothed elements.
export function postStudy(T,cases){
  const stops=['#1b325a','#2566b2','#19bfa8','#fee667','#f58639','#be2848'];
  const scale=stops.map(hex=>new T.Color(hex));
  const group=new T.Group();
  const patches=cases.map(data=>{
    const geometry=new T.BufferGeometry();
    geometry.setAttribute('position',new T.Float32BufferAttribute(data.points,3));
    geometry.setIndex(data.faces);
    geometry.setAttribute('color',new T.Float32BufferAttribute(new Float32Array(data.points.length),3));
    const skin=new T.Mesh(geometry,new T.MeshBasicMaterial({vertexColors:true,toneMapped:false,
      polygonOffset:true,polygonOffsetUnits:1,polygonOffsetFactor:1}));
    const lines=new T.Mesh(geometry,new T.MeshBasicMaterial({wireframe:true,color:0xb3dafa,
      transparent:true,opacity:.115,depthWrite:false,toneMapped:false}));
    skin.add(lines);group.add(skin);
    return skin;
  });
  const direction=new T.Vector3(),tail=new T.Vector3(),color=new T.Color();
  const arrow=new T.ArrowHelper(new T.Vector3(0,1,0),tail,4.2,0xffffff,1,.55);
  group.add(arrow);
  const byId=id=>document.getElementById('wheel'+id);
  byId('Scale').style.background='linear-gradient(to right,'+stops.join(',')+')';
  function update(){
    const i=Number(byId('Half').value);
    const data=cases[i],load=data[byId('Force').value];
    patches.forEach((mesh,j)=>{mesh.visible=i===j});
    const colors=patches[i].geometry.attributes.color;
    load.level.forEach((stress,j)=>{
      const t=Math.min(1,stress/6)*(scale.length-1),k=Math.min(scale.length-2,Math.floor(t));
      color.copy(scale[k]).lerp(scale[k+1],t-k);
      colors.setXYZ(j,color.r,color.g,color.b);
    });
    colors.needsUpdate=true;
    direction.fromArray(load.force).normalize();
    arrow.setDirection(direction);
    arrow.position.fromArray(data.origin).addScaledVector(direction,-4.2);
    byId('StressCsv').href='/post-'+(i?'Inner':'Outer')+'.csv';
    return [['Web peak',load.peak.toFixed(2)+' MPa'],['Web 99th percentile',load.p99.toFixed(2)+' MPa'],
      ['Load point travel',load.travel.toFixed(4)+' mm'],['Tetrahedra',data.tets.toLocaleString()]];
  }
  return {group,update};
}
