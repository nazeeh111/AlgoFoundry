/* All observations and all verifier failures are computed in this document. */
"use strict";
function openInstrument(source) {
  const keys = "ABCD", full = (1n << 75n) - 1n;
  const mask = d => BigInt("0x" + source.masks[d]);
  const count = x => x.toString(2).replace(/0/g, "").length;
  const names = s => [...keys].filter((_,i) => s & (1<<i)).join("");
  const groups = [[0], ...Array.from({length:15},(_,i)=>[i+1]), ...source.groups];
  const symbol = j => j ? "R" + String(j).padStart(2,"0") : "Quiet";
  const flags = groups.map(row => Array.from({length:6},(_,i) =>
    +row.some(m=>count(m)===1+Math.floor(i/2) && m%2===1-i%2)));
  const options = Array.from({length:16},()=>[]);
  groups.forEach((row,label)=>row.forEach(m=>options[m].push(label)));
  const diff = (x,y)=>flags[x].map((v,i)=>v-flags[y][i]);
  const code = d=>d.reduce((a,x)=>3*a+1+x,0);
  const gap = (w,d)=>d.reduce((s,x,j)=>s+x*w[j],0);
  const histories=[], labels=new Map(), examples=new Map();
  for (let route=0;route<256;route++) {
    const receivers=[0,0,0,0];
    for (let i=0;i<4;i++) receivers[(route>>(2*i))&3] |= 1<<i;
    const chosen=[];
    function emit() {
      const site=chosen.length;
      if (site<4) {
        for (const which of options[receivers[site]]) {
          chosen.push(which);
          emit();
          chosen.pop();
        }
        return;
      }
      const readings=chosen.slice(), marked=route&3, key=readings.join("/");
      if (labels.has(key) && labels.get(key)!==marked) throw Error("Ambiguous assignment");
      labels.set(key,marked);
      const index=histories.length;
      histories.push({route,receivers,readings,marked});
      if (marked===0 && readings[1]) {
        const d=diff(readings[0],readings[1]), k=code(d);
        // Prefer examples with few crossings and simple explanations.
        const who=Array.from({length:4},(_,i)=>(route>>(2*i))&3);
        let inversions=0;
        who.forEach((x,i)=>who.slice(i+1).forEach(y=>{if(y<x)inversions++;}));
        const weight=inversions*8+groups[readings[0]].length+groups[readings[1]].length;
        if (!examples.has(k) || examples.get(k).weight>weight) examples.set(k,{index,d,weight});
      }
    }
    emit();
  }
  if (histories.length!==2812 || labels.size!==2752 || examples.size!==69 ||
      source.order.length!==69 || source.order.some(k=>!examples.has(k))) throw Error("Incomplete example");
  const memo=new Map();
  function inspect(mode,state) {
    const w=source.policies[mode][state.toString(16)];
    if (!w) throw Error("Outside the verified policy");
    const key=w.join("/");
    if (memo.has(key)) return memo.get(key);
    const scores=flags.map(f=>gap(w,f));
    const failed=source.order.filter(k=>gap(w,examples.get(k).d)<=0);
    const correct=histories.filter(({marked,readings})=>readings.every((r,j)=>
      !r || j===marked || scores[r]<scores[readings[marked]])).length;
    if ((!failed.length)!==(correct===histories.length)) throw Error("History test disagrees");
    const test={w,scores,failed,correct};
    memo.set(key,test);
    return test;
  }
  function advance(mode,state,reply) {
    if (!inspect(mode,state).failed.includes(reply)) throw Error("This comparison passes");
    const next=state & mask(reply);
    if (!next || next===state || !source.policies[mode][next.toString(16)]) throw Error("Invalid next state");
    return next;
  }
  function example(reply) {
    return histories[examples.get(reply).index];
  }
  function rival(observation,scores) {
    let other=-1;
    observation.readings.forEach((label,i)=>{
      if (label && i!==observation.marked &&
          (other===-1 || scores[label]>scores[observation.readings[other]])) other=i;
    });
    return other;
  }
  return {source,full,count,names,groups,symbol,flags,examples,histories,labels,
          inspect,advance,example,rival};
}
if (typeof module!=="undefined") module.exports=openInstrument;
