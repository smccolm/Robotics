// Times in seconds, distances in millimetres. Screw coordinates follow
// wheel_motion.py. Rotate about the thread datum before indexing the wheel.
const rad=Math.PI/180,tau=2*Math.PI;
const clamp=x=>Math.min(1,Math.max(0,x));
const ramp=(t,a,b)=>{const x=clamp((t-a)/(b-a));return x*x*(3-2*x)};
const order=[0,2,4,1,3];
const load=i=>i?46+4*(i-1)+.38:36;

// One reversible slider for every station. Positive local Z points outboard.
// Values are offsets from the installed solids, in mm and radians.
export function explodedPose(t){
  const move=(a,b)=>ramp(t,a,b);
  // Withdraw all nine axles on their own inclined thread axes first.
  const pinTurns=5*move(0,.20);
  const pin=.45*pinTurns+43.75*move(.20,.48);
  const lift=34*move(.48,.82);
  const bearing=8*move(.74,.97);
  const boltTurns=13*move(.05,.38);
  const bolt=-.40*boltTurns-26*move(.38,.68);
  const split=16*move(.72,1);
  const face=38*move(.38,.68);

  // Release spring and cushion as the locknut backs off. Keep the captive
  // polymer ring in its nut. Offsets accumulate so no part overtakes its seat.
  const nutTurns=8*move(0,.13);
  const unload=Math.min(1,nutTurns*.35/.9);
  const cap=55*move(.22,.66);
  const spring=cap+8*move(.19,.59);
  const cup=spring+10*move(.16,.48)+.7*unload;
  const nut=[cup+.35*nutTurns-.9*unload+7*move(.13,.42),tau*nutTurns];
  const pad=23*move(.48,.74);
  const sleeve=-pad-18*move(.27,.52)-.2*unload;
  const shaft=sleeve-14*move(.23,.48);
  const encoder=shaft-11*move(.28,.58);
  const stretch=1+.7*unload/4.8,relax=1+.2*unload/1.8;
  return {
    pin, pinAngle:tau*pinTurns, lift, bearing,
    bolt:bolt-split, boltAngle:-tau*boltTurns,
    body:{Hub:-split,Rim:split,Spider:face},
    axle:{
      Axle_long_drawbar:[encoder-85*move(.15,.72)],
      encoder:[encoder],shaft:[shaft],Axle_sleeve:[sleeve],
      Axle_cushion:[-pad+10.8*(relax-1),0,relax],
      Axle_cap:[cap],Axle_spring:[spring-14.6*(stretch-1),0,stretch],
      Axle_cup:[cup],Axle_locknut:nut,Axle_lock_ring:nut
    }
  };
}

export const chapters=[
  [0,'Seat both bearings'],[3,'Align the register'],[7,'Drive five rim screws'],
  [36,'Insert a roller'],[39,'Drive its axle'],[46,'Index eight rollers'],
  [78,'Add the hubcap'],[81,'Fit the drawbar'],[85,'Key the sleeve'],
  [88,'Slide on the wheel'],[91,'Seat cap and spring'],[94,'Set preload'],[97,'Complete']
];
export function assemblyPose(t,hand){
  const chapter=chapters.findLastIndex(([start])=>t>=start);
  const pose={chapter,body:t>=3&&(t<81||t>=88),tools:{},axle:{},title:chapters[chapter][1],values:[]};
  const tool=(key,origin,z,phi=0,angle=0,tilt=0)=>{pose.tools[key]={origin,z,phi,angle,tilt}};
  const zero=[0,0,0],base=[0,24.8,0],angle=hand*Math.PI/4;
  const center=[.61,.31,1];
  pose.camera=[
    [[-hand,.48,1],base,60],[[1,.43,.57],[0,0,9],109],
    [[.85,.43,-1],[0,0,-14],112],[[.4,.56,1],[0,22,0],127],
    [[-hand*.14,.69,1],[hand*13,24,11],115],[[.2,.73,1],[0,16,8],142],
    [center,[0,0,6],102],[[1,.34,.1],[0,0,-69],170],
    [[1,.38,.15],[0,0,-14],108],[[1,.3,.25],[0,0,1],142],
    [[1,.46,.34],[0,0,20],40],[[1,.46,.50],[0,0,26],48],
    [center,[0,0,-5],104]
  ][chapter];
  pose.note=[
    'Prepare each overmoulded roller off the rim. Press on the outer race only. The cage, raceways and shield profiles are estimates.',
    'Clock the key, then close the two halves along the hub axis. The register locates the joint.',
    'Seat the cross bit before turning. Tighten in star order, 1 · 3 · 5 · 2 · 4.',
    'Guide the complete bearing and roller unit radially between the two supports.',
    'Slide the smooth journal through both bearings. Engage the hex drive and turn into the threaded support.',
    'Index 40° between rollers. Insert each unit before advancing and turning its screw axle.',
    'Seat the turbine insert against the outer rim. Check the central thrust recess.',
    'With the gearbox omitted, slide the encoder onto the shaft and feed the long drawbar through from inboard.',
    'Align the shaft flats. Slide the cushion over the sleeve key.',
    'Align the hub hex and slide the wheel up to the cushion.',
    'Install the thrust cap, spring and guide cup in order. The displayed compression is nominal.',
    'The white index turns with the socket and locknut. The opposite tool holds the drawbar still. Check preload on the actual wheel.',
    'Check all nine rollers for binding, then verify retention and running clearance. This sequence models nominal motion.'
  ][chapter];
  pose.rim=20*(1-ramp(t,3.4,6.7));
  pose.face=26*(1-ramp(t,78,80.55));
  let index=0;
  for(let j=0;j<8;j++)index+=ramp(t,46+4*j,46.35+4*j);
  pose.index=t>=81?0:hand*40*rad*index;
  // Ease into a steady socket speed, then brake before lifting it off.
  // One thread coordinate drives the tool, locknut and spring stack.
  const elapsed=clamp((t-94.50)/2.25),ease=.08;
  const travel=elapsed<ease?elapsed**2/(2*ease):elapsed>1-ease?
    1-ease-(1-elapsed)**2/(2*ease):elapsed-ease/2;
  const turns=8*(1-travel/(1-ease));
  const preload=1-clamp(turns*.35/.9),shift=.2*(1-preload);
  pose.hub=t<88?0:shift+32*(1-ramp(t,88,90.6));
  pose.screws=Array.from({length:5},(_,i)=>{
    const u=t-7-order.indexOf(i)*5.8;
    const turns=13*clamp((u-1.05)/4.25);
    const z=-21*(1-ramp(u,0,.72))-.4*(13-turns),phi=tau*(turns-13);
    if(u>=0&&u<5.8){
      const a=72*i*rad;
      tool('cross',[13.6*Math.sin(a),13.6*Math.cos(a),0],z-6*(1-ramp(u,.72,1.05))-18*ramp(u,5.3,5.78),phi);
      pose.values=[['Screw',String(i+1)+' of 5'],['Turns',turns.toFixed(2)+' / 13'],['Pitch','0.40 mm']];
    }
    return {visible:u>=0&&pose.body,phi,z,turns};
  });
  pose.rollers=Array.from({length:9},(_,i)=>{
    if(t<3){
      const blind=6*(1-ramp(t,.15,1)),outer=6*(1-ramp(t,1.65,2.5));
      if(i===0){
        const inner=t<1.5;
        tool('press',base,13.9+(inner?blind:outer)+8*ramp(t,inner?1:2.5,inner?1.48:2.98),0,0,angle+(inner?Math.PI:0));
        pose.values=[['Bearing',inner?'Blind side':'Thread side'],['Pair', '2 × MR52ZZ']];
      }
      return {visible:i===0,pin:false,blind,outer,r:0,z:0,phi:0};
    }
    const start=load(i),u=t-(i?start+.65:39);
    const [a,b,c,d]=i?[.75,.95,2.62,2.93]:[2.65,3,6.1,6.8];
    const turns=5*clamp((u-b)/(c-b)),phi=tau*(5-turns);
    const z=46*(1-ramp(u,0,a))+.45*(5-turns);
    const r=40*(1-ramp(t,start,start+(i?.65:2.85)));
    if(u>=0&&u<d){
      const theta=-hand*i*40*rad;
      tool('hex',[-24.8*Math.sin(theta),24.8*Math.cos(theta),0],
        z+4*(1-ramp(u,a,b))+12*ramp(u,c,d),phi,theta,angle);
      pose.values=[['Roller',(i+1)+' of 9'],['Turns',turns.toFixed(2)+' / 5'],['Pitch','0.45 mm']];
    }
    return {visible:pose.body&&t>=start,pin:pose.body&&u>=0,phi,z,turns,r,blind:0,outer:0};
  });
  const parts=pose.axle;
  if(t>=81)parts.shaft=[0];
  if(t>=81.15)parts.encoder=[-10*(1-ramp(t,81.15,82.1))];
  if(t>=82.15)parts.Axle_long_drawbar=[-83*(1-ramp(t,82.15,84.7))];
  if(t>=85)parts.Axle_sleeve=[20*(1-ramp(t,85,86.45))];
  if(t>=86.45){
    const stretch=1+shift/1.8;
    parts.Axle_cushion=[20*(1-ramp(t,86.45,87.9))+12.6*(stretch-1),0,stretch];
  }
  if(t>=91)parts.Axle_cap=[shift+19*(1-ramp(t,91,91.95))];
  if(t>=92){
    const stretch=1+.7*(1-preload)/4.8;
    parts.Axle_spring=[shift+15*(1-ramp(t,92,92.9))-14.6*(stretch-1),0,stretch];
  }
  if(t>=93)parts.Axle_cup=[.9*(1-preload)+12*(1-ramp(t,93,93.9))];
  if(t>=91&&t<94){
    const stage=t<92?'Thrust cap':t<93?'Spring':'Guide cup';
    pose.values=[['Part',stage]];
    if(t>=92)pose.values.push(['Spring length','5.50 mm']);
  }
  if(t>=94){
    const lift=10*(1-ramp(t,94,94.50))+.35*turns,phi=tau*turns;
    parts.Axle_locknut=parts.Axle_lock_ring=[lift,phi];
    if(t<97){
      tool('socket',zero,20.4+lift+19*ramp(t,96.75,97)-pose.hub,phi);
      tool('hold',zero,-54.8-14*ramp(t,96.75,97)-pose.hub);
      pose.values=[['Nut turns',(8-turns).toFixed(2)+' / 8'],['Pitch','0.35 mm'],
        ['Spring length',(5.5-.7*preload).toFixed(2)+' mm']];
    }
  }
  return pose;
}
