// P60 local coordinates, millimetres. Both directions evaluate an absolute
// time so dragging or reversing never accumulates transform error.
const clamp=x=>Math.min(1,Math.max(0,x));
const ease=x=>clamp(x)**2*(3-2*clamp(x));
const phase=(t,a,b)=>ease((t-a)/(b-a));
export const pitch=.4, engagement=1.85;
export const chapters=[
  [0,'Build the pickup','Seat the 32 alternating discs in the blind pockets. Close the target against the drive plate.'],
  [5,'Locate the drive','Seat the three steel nuts and align the socket with the double-flat shaft. The carrier stays on the motor during wheel service.'],
  [10,'Seat the sleeves','Fit the two bronze sleeves in each overmoulded roller. Keep the bore clear.'],
  [15,'Load the rollers','Slide the nine roller assemblies radially into the one-piece rim. The silicone stays keyed to its core.'],
  [21,'Slide in the pins','Feed each smooth steel pin along the inclined bore into its blind seat.'],
  [29,'Close the wheel','Engage the rear hex. Lower the turbine plate with all nine stops aligned.'],
  [36,'Start the screws','Pass the three M2 × 25 screws through the face and rim to the captive nuts.'],
  [41,'Drive screw 1','The tool engages the socket and follows the 0.4 mm thread pitch.'],
  [47,'Drive screw 2','The remaining screws stay aligned while the second screw seats.'],
  [53,'Drive screw 3','Seat the last head below the lip and withdraw the driver.'],
  [59,'Installed','All nine pins are captured. Check free rotation and end float on the physical wheel.']
];
export const duration=61;

export function assemblyPose(t){
  const retract=1-phase(t,36,41);
  const screws=Array.from({length:3},(_,i)=>
    (103-engagement)*retract+engagement*(1-phase(t,42+6*i,46+6*i)));
  const index=Math.floor((t-41)/6),s=t-41-index*6;
  return {
    screws, plate:52*(1-phase(t,31,36)), carrier:34*(1-phase(t,29,33)),
    socket:25*(1-phase(t,7,10)), nuts:12*(1-phase(t,5,7)),
    target:20*(1-phase(t,2,5)), poles:8*(1-phase(t,0,2)),
    pins:Array.from({length:9},(_,i)=>39*(1-phase(t,21+i*.65,23.8+i*.65))),
    rollers:34*(1-phase(t,15,21)), bushes:8*(1-phase(t,10,15)),
    driver:index>=0&&index<3?{index,lift:94*(1-phase(s,0,1)+phase(s,5,6))}:null,
    chapter:chapters.findLastIndex(([start])=>t>=start)
  };
}

export function explodedPose(t){
  // Clear the heads before the plate. Remove the pins before lifting any
  // roller. Only separate the sleeves once their shoulders clear the posts.
  return {
    screws:Array(3).fill(103*phase(t,0,.22)),plate:52*phase(t,.18,.39),
    carrier:34*phase(t,.13,.45),socket:25*phase(t,.51,.88),
    nuts:12*phase(t,.5,.84),target:20*phase(t,.51,.81),poles:8*phase(t,.81,1),
    pins:Array(9).fill(39*phase(t,.38,.63)),
    rollers:34*phase(t,.63,.86),bushes:8*phase(t,.86,1)
  };
}

// Local +Z is the axis of each component. Radial feed is expressed
// in the parent frame. Screw geometry is clocked at the seated pose.
export function displacement(part,state){
  const {kind,index:i}=part;
  if(kind==='screw'){
    const z=state.screws[i];
    return [0,0,z,2*Math.PI*Math.min(z,engagement)/pitch];
  }
  if(kind==='face')return [0,0,state.plate,0];
  if(kind==='rim')return [0,0,0,0];
  if(kind==='rod')return [0,0,state.pins[i],0];
  if(['core','silicone','bush'].includes(kind)){
    const a=i*2*Math.PI/9;
    return [-Math.sin(a)*state.rollers,Math.cos(a)*state.rollers,
      kind==='bush'?(part.name.startsWith('Inner')?-1:1)*state.bushes:0,0];
  }
  const extra={shaft:state.socket,drive:0,nut:state.nuts,target:state.target,
    magnet:state.target-state.poles};
  return [0,0,-state.carrier-extra[kind],0];
}
