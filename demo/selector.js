/* Replay the two connected experiments, with no optimum in the scoring path. */
const SelectorLab = (() => {
  "use strict";
  const probeEngine=typeof module!=="undefined"&&module.exports?require("./growth.js"):Growth;
  const ops=[[0,0,0],[0,0,1],[0,1,0],[0,1,1],[1,0,1],[1,1,1]];
  function decode(head){
    const code=head.logits.map(row=>row.indexOf(Math.max(...row)));
    if(JSON.stringify(code)!==JSON.stringify(head.code))throw Error("Selector weights do not match the program");
    return code;
  }
  function build(spec){
    const xy=[[175,153],[349,153],[523,153],[95,63],[95,235],[349,87],[603,63],[603,235]];
    const adj=xy.map(()=>[]), paths=[];
    const vertex=(x,y)=>{xy.push([x,y]);adj.push([]);return adj.length-1};
    const link=(x,y)=>{adj[x].push(y);adj[y].push(x)};
    function route(a,b,k,position){
      const path=[a];
      for(let j=1;j<k;j++){
        const v=vertex(...position(j/k));
        link(path.at(-1),v);path.push(v);
      }
      link(path.at(-1),b);path.push(b);paths.push(path);
    }
    for(const [a,b,k] of spec.links){
      route(a,b,k,t=>xy[a].map((v,j)=>v+(xy[b][j]-v)*t));
    }
    for(let i=0;i<spec.cycles.length;i++){
      const v=i+3,[x,y]=xy[v], phi=v===5?-Math.PI/2:v<5?Math.PI:0;
      route(v,v,spec.cycles[i],t=>[x+34*(Math.cos(phi)-Math.cos(phi+2*Math.PI*t)),
                                    y+34*(Math.sin(phi)-Math.sin(phi+2*Math.PI*t))]);
    }
    return {adj,xy,paths};
  }
  function top(adj,head){
    const z=probeEngine.rank(adj,head), bound=Math.max(...z);
    return z.flatMap((s,i)=>s===bound?[i]:[]);
  }
  function infer(graph,proposals,head,probe){
    const {adj}=graph, [a,op,f,...flags]=decode(head);
    const mark=adj.map((_,i)=>probeEngine.probe(adj,i,probe.program).bit);
    const known=new Map();
    function send(v,parent){
      const key=v*adj.length+parent;
      if(known.has(key))return known.get(key);
      if(adj[v].some(x=>mark[x]))return a;
      const bits=adj[v].filter(u=>u!==parent).map(u=>send(u,v));
      const fold=bits.length?bits.reduce((b,c)=>ops[op][b+c]):Number(op===1||op===4);
      const answer=fold?f%2:f>>1;
      known.set(key,answer);return answer;
    }
    return proposals.filter(i=>flags[mark[i]?3:adj[i].reduce((n,u)=>n+send(u,i),0)]);
  }
  // Enumerate the eight junction decisions. Each segment is then a path.
  function oracle({adj,paths}){
    const forced=adj.map(()=>0);
    let best=0;
    for(let mask=0;mask<256;mask++){
      const bit=i=>(mask>>i)&1;
      let value=0;
      for(let i=0;i<8;i++)value+=bit(i);
      const gains=paths.map(p=>Math.floor((p.length-1-bit(p[0])-bit(p.at(-1)))/2));
      value+=gains.reduce((a,b)=>a+b,0);best=Math.max(best,value);
      for(let i=0;i<8;i++)if(bit(i))forced[i]=Math.max(forced[i],value);
      paths.forEach((p,i)=>{
        const a=bit(p[0]),b=bit(p.at(-1)),k=p.length-1;
        for(let j=1+a;j<k-b;j++){
          const score=value-gains[i]+1+Math.floor((j-1-a)/2)+Math.floor((k-j-1-b)/2);
          forced[p[j]]=Math.max(forced[p[j]],score);
        }
      });
    }
    return {best,forced};
  }
  function setting(id){
    const w=[];
    for(let i=0;i<4;i++){w.unshift(id%5-2);id=Math.floor(id/5)}
    if(!id)return {coefficients:w,program:{return:0}};
    const p=id-1;
    const [i,j]=[[0,1],[0,2],[0,3],[1,2],[1,3],[2,3]][Math.floor(p/3)%6];
    const fields=["one","degree","crossings","outside"];
    return {coefficients:w,program:{degree:1+Math.floor(p/18)%4,
      rounds:[0,1,2,4,8,"until_stable"][Math.floor(p/72)],
      left:fields[i],right:fields[j],relation:"<=>"[p%3]}};
  }
  function votes(adj,ids){
    const views=new Map();
    return ids.map(id=>{
      const m=setting(id),key=Math.floor(id/625);
      if(!views.has(key))views.set(key,adj.map((_,i)=>probeEngine.probe(adj,i,m.program).bit));
      const flag=views.get(key),[a,b,c,e]=m.coefficients;
      const scores=adj.map((ns,i)=>ns.length*(a+flag[i]*c)+(b+flag[i]*e)*ns.reduce((s,j)=>s+adj[j].length,0));
      const best=Math.max(...scores);
      return scores.flatMap((x,i)=>x===best?[i]:[]);
    });
  }
  function reveal(graph,ballots){
    const {best,forced}=oracle(graph);
    const allowed=ballots.map(row=>row.every(v=>forced[v]===best));
    const errors=ballots[0].filter(i=>forced[i]<best);
    return {best,forced,errors,remaining:allowed.filter(Boolean).length,winner:allowed.indexOf(true)};
  }
  function check(program,taps){
    // Preserve exact offsets even if future exports use larger coefficients.
    const refs=[new Set([0n])];
    for(const [a,b,d,y,z] of program.ops){
      if(y||z||!Number.isSafeInteger(d)||!refs[a]||!refs[b])return false;
      const next=new Set(refs[a]);
      for(const j of refs[b]){
        const x=j+BigInt(d);if(next.has(x))return false;
        next.add(x);
      }
      refs.push(next);
    }
    const [[v,x,y,z]]=program.out;
    return !y&&!z&&Number.isSafeInteger(x)&&refs[v].size===taps.length&&
      taps.every(i=>Number.isSafeInteger(i)&&refs[v].has(BigInt(i)-BigInt(x)));
  }
  function group(graph,proposals,head,probe){
    if(!proposals.length)throw Error("Propose at least one move");
    const rule=decode(head)[7];
    const flags=infer(graph,proposals,head,probe);
    const warnings=proposals.map(v=>Number(flags.includes(v)));
    return {warnings,answer:warnings.reduce((a,b)=>ops[rule][a+b])};
  }
  return {build,decode,top,infer,oracle,votes,reveal,setting,check,group};
})();
if(typeof module!=="undefined"&&module.exports)module.exports=SelectorLab;
