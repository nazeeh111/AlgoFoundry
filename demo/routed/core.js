/* Exact local retraining and simulation. No network, model service or data files. */
"use strict";
globalThis.SignalLab=(()=>{
  const terms=["Quiet","A","B","AB","C","AC","BC","ABC"];
  const names=["I","II","III"];
  const amp=[-2,-1,1,2];
  const valid=(cond,detail)=>{if(!cond)throw new Error(detail);};
  const same=(x,y)=>JSON.stringify(x)===JSON.stringify(y);
  const bits=x=>Array.from({length:8},(_,i)=>x>>i&1);
  const size=x=>bits(x).reduce((s,k)=>s+k,0);
  const dot=(w,x)=>w.reduce((v,k,i)=>v+k*x[i],0);
  const rank=(w,x)=>dot(w,bits(x));
  const minus=(a,b)=>a.map((v,i)=>v-b[i]);
  const zeros=()=>Array(8).fill(0);
  const order=(x,y)=>{
    for(let i=0;i<x.length;i++)if(x[i]!==y[i])return x[i]-y[i];
    return 0;
  };
  const masks=Array.from({length:256},(_,i)=>i).sort((x,y)=>size(x)-size(y)||x-y);
  const mod=(x,p)=>p?((x%p)+p)%p:x;
  const signed=(x,p)=>p&&x*2>p?x-p:x;
  const source=[{label:"Arithmetic",n:0,p:0,factors:[3,1,1],default:[1,-1,-1],sites:[1,1,1]},
                {label:"58 steps",n:58,p:29,medium:[2,4,7],factors:[24,1,1],taps:[[56,6],[58,24]],default:[1,1,2],sites:[1,1,1]},
                {label:"86 steps",n:86,p:43,medium:[2,2,9],factors:[1,-4,-14],taps:[[84,-9],[86,1]],default:[1,2,1],sites:[0,1,2]}];
  function letters(factors,p){
    let table=[new Set([0])];
    for(const c of factors){
      const sets=table.map(L=>new Set(Array.from(L).flatMap(y=>
        (p?amp:[1,-1]).map(v=>mod(y+c*v,p)))));
      table=table.concat(sets);
    }
    const flags=new Map();
    table.forEach((s,i)=>s.forEach(x=>flags.set(x,(flags.get(x)||0)|(1<<i))));
    return {flags,table};
  }
  function task(triple){
    const {flags}=letters(triple,0);
    const seen=new Map(),pairs=new Set();
    for(let assign=0;assign<27;assign++){
      const where=[Math.floor(assign/9),Math.floor(assign/3)%3,assign%3];
      for(let k=0;k<8;k++){
        const signal=[0,0,0];
        for(let j=0;j<3;j++)signal[where[j]]+=triple[j]*(k>>j&1?1:-1);
        const code=signal.join(","),target=where[0];
        if(seen.has(code)&&seen.get(code)!==target)return null;
        seen.set(code,target);
        for(let j=0;j<3;j++)if(j!==target)pairs.add(256*flags.get(signal[target])+flags.get(signal[j]));
      }
    }
    return {triple,keys:[...pairs]};
  }
  function sourceTasks(){
    const list=[];
    for(let a=1;a<=4;a++)for(let b=1;b<=4;b++)for(let c=1;c<=4;c++){
      const t=task([a,b,c]);
      if(t)list.push(t);
    }
    valid(list.length===22,"Source mismatch");
    return list;
  }
  function edges(tasks){
    return [...new Set(tasks.flatMap(t=>t.keys))].sort((x,y)=>x-y).map(k=>[k>>8,k&255]);
  }
  function acyclic(mask,pairs){
    const graph=new Map();
    for(const [x,y] of pairs){
      const u=x&mask,v=y&mask;
      if(u===v)return false;
      if(!graph.has(u))graph.set(u,new Set());
      graph.get(u).add(v);
    }
    const done=new Set(),active=new Set();
    function visit(x){
      if(active.has(x))return false;
      if(done.has(x))return true;
      active.add(x);
      for(const y of graph.get(x)||[])if(!visit(y))return false;
      done.add(x);active.delete(x);
      return true;
    }
    return Array.from(graph.keys()).every(visit);
  }
  function fit(tasks,prior=zeros(),dense=false){
    const pairs=edges(tasks);
    let tried=0;
    for(const mask of dense?[255]:masks){
      tried++;
      if(!acyclic(mask,pairs))continue;
      const seen=new Set(),constraints=[];
      for(const [x,y] of pairs){
        const v=minus(bits(x&mask),bits(y&mask)),key=v.join(",");
        if(!seen.has(key)){seen.add(key);constraints.push({x,y,v});}
      }
      constraints.sort((a,b)=>order(a.v,b.v));
      let w=prior.map((v,i)=>mask>>i&1?v:0);
      const entering=w,updates=[];
      for(let n=0;n<=256;n++){
        let D=null,least=Infinity;
        for(const c of constraints){
          const margin=dot(w,c.v);
          if(margin<least){least=margin;D=c;}
        }
        if(least>0)return {mask,tried,entering,updates,w,tasks:tasks.length,comparisons:pairs.length};
        if(n===256)break;
        w=w.map((v,j)=>v+D.v[j]);
        updates.push([least,D.x,D.y,w]);
      }
    }
    throw Error("No candidate");
  }
  function train(){
    const data=sourceTasks(),group=d=>data.filter(t=>Math.max(...t.triple)===d);
    const first=fit(group(2));
    const second=fit(group(2).concat(group(3)),first.w);
    const last=group(4);
    const result={
      two:first,three:second,
      no_replay:fit(last,second.w),
      restored:fit(last.concat([task([3,1,1])]),second.w),
      final:fit(data,second.w),pooled:fit(data),dense:fit(data,zeros(),true)
    };
    valid(result.final.comparisons===103&&same(result.final.w,[-6,3,-3,2,-2,0,0,0]),"Model changed");
    valid(same(result.restored.w,result.final.w),"Replay differs");
    return result;
  }
  function comparisons(){
    const validPairs=[];
    function collision(x,y){
      for(const t of [1,3,5,7])for(const r of [0,2,4,6]){
        if(t&r)continue;
        const mask=(1<<t)|(1<<r);
        if((x&mask)===mask||(y&mask)===mask)return true;
      }
      return ((x&12)===12||(y&12)===12)&&((x&48)===48||(y&48)===48);
    }
    const live=Array.from({length:255},(_,i)=>i+1).filter(x=>!collision(x,x));
    for(const x of live)for(const y of live){
      if((x&y&1)||collision(x,y))continue;
      if([1,3,5,7].some(t=>x>>t&1&&[0,2,4,6].some(r=>!(r&t)&&(y>>r&1))))validPairs.push([x,y]);
    }
    valid(validPairs.length===752,"Comparison coverage");
    return validPairs;
  }
  function errors(w,pairs){
    const scores=Array.from({length:256},(_,x)=>rank(w,x));
    return pairs.filter(([x,y])=>scores[x]<=scores[y]);
  }
  function pulse(i,x){return [0n,0n,0n].map((v,j)=>j===i?BigInt(x):v);}
  function evolution(settings,sites,signs){
    const {n,p,medium,taps}=settings;
    const signals=Array.from({length:n+1},(_,i)=>pulse((i*i+2*i+1)%3,amp[(i+1)%4]));
    [n,p,0].forEach((t,i)=>{signals[t]=pulse(sites[i],signs[i]);});
    // Solve in space, then use an independent forward trajectory in time.
    const c=BigInt(medium[2]),z=[];
    let before=signals.map(()=>pulse(0,0)),here=signals;
    while(here.length){
      const d=BigInt(medium[z.length%2]);
      z.push(here[0]);
      const next=here.slice(1).map((s,t)=>s.map((v,k)=>v-d*here[t][k]-c*before[t][k]));
      before=here;here=next;
    }
    const read=taps.map(([j,v])=>({site:j,factor:v,values:z[j]}));
    const actual=[0,1,2].map(k=>mod(Number(read.reduce((s,r)=>s+BigInt(r.factor)*r.values[k],0n)%BigInt(p)),p));
    let state=z;
    for(let t=0;t<=n;t++){
      valid(state[0].every((v,k)=>v===signals[t][k]),"Simulation and inverse disagree");
      state=state.slice(0,-1).map((r,j)=>r.map((v,i)=>
        BigInt(medium[j%2])*v+(j?c*state[j-1][i]:0n)+state[j+1][i]));
    }
    return {read,actual,signals};
  }
  function run(example,sites,signs,w){
    const cfg=source[example],p=cfg.p;
    valid(sites.length===3&&sites.every(i=>[0,1,2].includes(i)),"Site");
    valid(signs.length===3&&signs.every(v=>(p?amp:[1,-1]).includes(v)),"Amplitude");
    const observations=[0,0,0];
    const inputs=cfg.factors.map((v,i)=>signed(mod(v*signs[i],p),p));
    for(let i=0;i<3;i++)observations[sites[i]]=mod(observations[sites[i]]+inputs[i],p);
    const simulation=cfg.n?evolution(cfg,sites,signs):null;
    if(simulation)valid(same(observations,simulation.actual),"Wrong taps");
    const {flags}=letters(cfg.factors,p);
    const signatures=observations.map(v=>flags.get(v));
    const scores=signatures.map(x=>rank(w,x));
    const top=Math.max(...scores),leaders=[0,1,2].filter(j=>scores[j]===top);
    const correct=leaders.length===1&&leaders[0]===sites[0];
    const result=leaders.length>1?"tie":correct?"correct":"wrong";
    return {example,sites,signs,w,inputs,observations,signatures,scores,leaders,correct,
            result,truth:sites[0],simulation,values:observations.map(x=>signed(x,p))};
  }
  function blank(example){
    const cfg=source[example];
    return {sites:cfg.sites.slice(),signs:cfg.default.slice()};
  }
  return {terms,names,amp,source,blank,bits,rank,fit,train,task,comparisons,errors,run};
})();
