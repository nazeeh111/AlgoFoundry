/* Hold the last row fixed and vary the hidden response. This is a separate experiment. */
"use strict";
globalThis.BoundaryTwins=(()=>{
  function instruments(){
    const wall=Boundary.coefficients(20);
    const one=wall.slice(), two=wall.slice();
    one[19]=wall[20].slice(0,20).map(x=>(-10n*x%17n+17n)%17n);
    two[19]=one[19];
    two[7]=[1n,0n,0n,0n,0n,0n,0n,1n];
    return [wall,one,two];
  }
  function comparison(){
    return instruments().map((rows,index)=>{
      const answers=Array.from({length:20},(_,j)=>Boundary.design(rows,"final",j).program);
      const best=Math.min(...answers.map(x=>x.reads));
      const choice=Boundary.design(rows,"final").suggestion;
      const changed=[[],[19],[7,19]][index];
      const label=["Diffusion","Changed step 19","Changed steps 7 and 19"][index];
      return {best,choice,changed,label,answers};
    });
  }
  // At the 20-step terminal row the only possible gains above one are
  // 2 at steps 7 and 18, and 3 at step 19. Use units of 1/72 probability.
  function mix(k,systems){
    if(!Number.isInteger(k)||k<18||k>36)throw Error("Outside the feasible range");
    const m19=72-2*k,m18=Math.max(0,72-3*k),m7=72-m19-m18;
    const law=[m7,m18,m19];
    const times=[7,18,19];
    const bills=systems.map(s=>law.reduce((sum,m,i)=>sum+m*s.answers[times[i]].reads,0));
    const gap=Math.max(72,2*(72-m7),2*(72-m18),3*(72-m19));
    if(gap!==6*k||Math.min(...law)<0)throw Error("Infeasible calibration");
    return {law,times,bills,gap};
  }
  return {instruments,comparison,mix};
})();
