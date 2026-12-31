export const ramp=(v,a,b)=>Math.min(1,Math.max(0,(v-a)/(b-a)));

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
    tool:(start>=5&&start<11)||(finish>=0&&finish<12),
    lift:finish>=0?1-ramp(finish,0,2)+ramp(finish,10,12):1-ramp(start,5,6)+ramp(start,9,11)
  };
}
