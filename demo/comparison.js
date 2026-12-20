/* Exact 32-input dispersion scan. The only checkpoint fields read are logits. */
"use strict";
const Comparison = (()=>{
  const growth=typeof module!=="undefined"&&module.exports?require("./growth.js"):Growth;
  const binary=[[0,0,0],[0,0,1],[0,1,0],[0,1,1],[1,0,1],[1,1,1]];
  const edges=[[0,1],[0,2],[0,3],[1,4],[1,5]];
  const key=(a,f,u)=>24*a+4*f+u;
  function corpus(mask,detector){
    const adj=Array.from({length:6},()=>[]);
    const link=(a,b)=>{adj[a].push(b);adj[b].push(a)};
    const path=(x,y,n)=>{
      for(let j=1;j<n;j++){
        const v=adj.length;adj.push([]);link(x,v);x=v;
      }
      link(x,y);
    };
    let weight=0;
    edges.forEach(([x,y],i)=>{const d=(mask>>i)&1;weight+=d;path(x,y,5+d)});
    for(let i=2;i<6;i++)path(i,i,19);
    const marked=adj.map((_,i)=>growth.probe(adj,i,detector).bit);
    const probes=adj.flatMap((ns,i)=>ns.length===2&&ns.some(v=>adj[v].length===3)?[i]:[]);
    if(probes.length!==18)throw Error("Wrong source geometry");
    const anchors=adj.map(row=>row.some(v=>marked[v]));
    const tally=[];
    for(let a=0;a<2;a++)for(let f=0;f<6;f++)for(let u=0;u<4;u++){
      const sent=new Map(),q=[0,0,0,0];
      function send(v,p){
        if(anchors[v])return a;
        const k=v*adj.length+p;
        if(!sent.has(k)){
          const vals=adj[v].filter(i=>i!==p).map(i=>send(i,v));
          const z=vals.reduce((b,c)=>binary[f][b+c]);
          sent.set(k,z?u&1:u>>1);
        }
        return sent.get(k);
      }
      for(const v of probes)q[marked[v]?3:adj[v].reduce((s,j)=>s+send(j,v),0)]++;
      tally.push(q);
    }
    const prediction=new Uint8Array(4608);
    let index=0;
    for(const profile of tally)for(let m=0;m<16;m++){
      const k=profile.reduce((s,n,i)=>s+n*((m>>(3-i))&1),0);
      const bits=[0,Number(k===18),k%2,Number(k>0),1-k%2,1];
      for(const answer of bits)prediction[index++]=answer;
    }
    return {mask,weight,tally,prediction};
  }
  function decode(head){
    const c=head.logits.map(row=>row.indexOf(Math.max(...row)));
    if(c.length!==8||c.some((v,i)=>v!==head.code[i]))throw Error("Invalid comparison weights");
    const h=key(...c);
    return {h,id:96*h+6*(c[3]*8+c[4]*4+c[5]*2+c[6])+c[7]};
  }
  function run(study,detector){
    const records=Array.from({length:32},(_,i)=>corpus(i,detector));
    const pair=[];
    for(let i=0;i<32;i++)for(let j=i+1;j<32;j++)
      if(records[i].weight===records[j].weight)pair.push([i,j]);
    const heads=study.map(decode);
    return heads.map(({h,id},round)=>{
      const same=i=>records[i].tally[heads[0].h].join("/");
      const active=pair.filter(([x,y])=>!round||same(x)===same(y));
      const values=Array(4608).fill(0);
      for(const [x,y] of active){
        const a=records[x].prediction,b=records[y].prediction;
        for(let j=0;j<values.length;j++)values[j]+=a[j]^b[j];
      }
      const best=Math.max(...values),winners=values.filter(v=>v===best).length;
      if(values[id]!==best)throw Error("The displayed weights did not win this comparison");
      const transitions=new Set(values.flatMap((v,i)=>v?[Math.floor(i/96)%24]:[]));
      const test=records.map(r=>({mask:r.mask,signals:r.tally[h],answer:r.prediction[id]}));
      return {active,best,winners,transitions:[...transitions],test,values};
    });
  }
  return {run,edges};
})();

function setupComparison(study,detector,onError){
  let records=null,round=0,position=0;
  const el=id=>document.getElementById("pair-"+id);
  function figure(r){
    const pos=[[100,65],[205,65],[29,20],[29,110],[276,20],[276,110]];
    const segments=Comparison.edges.map(([a,b],i)=>{
      const length=5+((r.mask>>i)&1),tone=length===6?"#1d5fbf":"#9caabe";
      const [x,y]=pos[a],[u,v]=pos[b];
      let content='<path d="M'+x+' '+y+' L'+u+' '+v+'" stroke="'+tone+'" stroke-width="'+(length===6?4:2)+'"/>';
      for(let k=1;k<length;k++)content+='<circle cx="'+(x+(u-x)*k/length)+'" cy="'+(y+(v-y)*k/length)+'" r="3.5" fill="'+tone+'"/>';
      return content;
    });
    pos.forEach(([x,y],i)=>segments.push('<circle cx="'+x+'" cy="'+y+'" r="'+(i<2?7:11)+'" stroke="#152231" stroke-width="2" fill="'+(i<2?"#152231":"white")+'"/>'));
    return '<svg viewBox="0 0 305 130" role="img" aria-label="Link lengths '+
      Comparison.edges.map((_,i)=>5+((r.mask>>i)&1)).join(", ")+'">'+segments.join("")+'</svg>';
  }
  function show(){
    try{
      if(!records)records=Comparison.run(study,detector);
      const r=records[round];
      const both=records[1].active;
      const ids=[[6,10],...both.filter(([x,y])=>x!==6||y!==10)][position];
      for(const [j,id] of ids.entries()){
        const test=r.test[id];
        el("shape-"+j).innerHTML=figure(test);
        el("profile-"+j).textContent=test.signals.join(" · ");
        el("value-"+j).textContent=test.answer;
      }
      el("total").textContent=r.active.length;
      el("best").textContent=r.best;
      el("rules").textContent=r.transitions.length;
      el("step").textContent=(position+1)+" / "+both.length;
      const match=r.test[ids[0]].answer===r.test[ids[1]].answer;
      el("verdict").textContent=!round?"The first model gives these filters identical internal counts. They enter the next round.":
          match?"The second model also gives this pair the same answer. A high score leaves many ties.":
                "The new model separates this pair. It had to look beyond the first model’s counts.";
      ["first","next"].forEach((key,k)=>el(key).setAttribute("aria-pressed",String(round===k)));
    }catch(error){onError(error)}
  }
  el("study").addEventListener("toggle",()=>{if(el("study").open)show()});
  ["first","next"].forEach((key,k)=>el(key).addEventListener("click",()=>{round=k;show()}));
  ["prev","more"].forEach((key,k)=>el(key).addEventListener("click",()=>{
    if(!records)return;
    position=(position+(k?1:-1)+records[1].active.length)%records[1].active.length;show();
  }));
}
if(typeof module!=="undefined"&&module.exports)module.exports=Comparison;
