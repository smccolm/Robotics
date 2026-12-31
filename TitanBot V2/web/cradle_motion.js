export const ramp=(v,a,b)=>Math.min(1,Math.max(0,(v-a)/(b-a)));

// Heights above the bench in mm. One tool serves the two stations
// of its own grade. Measure to the top of the pin, not its axis.
export const heights=grade=>grade===2?[9.575,27.175]:[9.475,27.075];

export function checkHeight(grade,low,high,error){
  if(![low,high,error].every(Number.isFinite)||Math.min(low,high)<=0||error<0)
    return 'Enter both readings and their uncertainty. Use a tape tab if the fit is unknown.';
  if(error>.020)return 'Uncertainty exceeds ±0.020 mm. Use a tape tab.';
  const delta=heights(grade).map((target,i)=>[low,high][i]-target);
  const side=delta.findIndex(d=>Math.abs(d)+error>.020000001);
  if(side===-1)return 'Both heights are in range. Check for rocking and try both nuts by hand.';
  const which=side?'High position':'Low position';
  if(Math.abs(delta[side])<=.020000001)return which+' is too close to the limit for this uncertainty. Recheck or use a tape tab.';
  return which+(delta[side]<0?' is below the target. Check the grade and use a tape tab.':' is above the target. Check the grade before finishing that sole.');
}

// Signed differences, cradle minus gearbox. A positive roof error points
// toward the foot. Tilt each screw away from its own bore center, as a
// conservative check when the direction of the hand error is unknown.
export function dryPass(roof,spacing,tilt){
  const a=tilt*Math.PI/180;
  const gap=(r,x)=>r-1.25*(1/Math.cos(a)-1)-x*Math.tan(a);
  const wall=gap(.15,27);
  return [roof,roof+spacing].map(error=>{
    const r=.25-Math.abs(error),bore=gap(r,23.95);
    const minimum=Math.min(wall,bore);
    return {gap,r,bore,minimum,clear:minimum>1e-9,limit:wall<bore?'far wall':'motor bore'};
  });
}

// Time is the assembly slider value. The dry pass and the 4 mm withdrawal
// are unthreaded. Only the last 3 mm follow the nut at 0.45 mm per turn.
export function crossPose(t,j){
  const pass=t-(j===1?22:29),park=t-(j===1?36:39);
  const start=t-(j===1?43:54),finish=t-(j===1?65:77);
  const travel=.45*ramp(start,6,9)+2.55*ramp(finish,2,10);
  return {
    visible:pass>=0,
    headGap:33*(1-ramp(pass,0,6))+4*ramp(park,0,3)-ramp(start,4,5)-travel,
    turns:(3-travel)/.45,
    nutTravel:11*(1-ramp(start,0,4)),
    nutVisible:start>=0,
    holder:start>=0&&start<11,
    holderTravel:11*(1-ramp(start,0,4)+ramp(start,9,11)),
    tool:(start>=5&&start<11)||(finish>=0&&finish<12),
    lift:finish>=0?1-ramp(finish,0,2)+ramp(finish,10,12):1-ramp(start,5,6)+ramp(start,9,11)
  };
}
