(function(scope){
  "use strict";
  function problem(taps){
    // Group equal pair sums. Each collision is a potential shared addition.
    const sums=new Map();
    for(const a of taps)for(const b of taps)if(a<b){
      const u=a+b;
      if(!sums.has(u))sums.set(u,[]);
      sums.get(u).push([a,b]);
    }
    const groups=[];
    for(const pairs of sums.values())for(let i=0;i<pairs.length;i++)
      for(let j=0;j<i;j++)groups.push([...pairs[i],...pairs[j]].sort((a,b)=>a-b));
    groups.sort((p,q)=>p[0]-q[0]||p[1]-q[1]||p[2]-q[2]||p[3]-q[3]);
    const adj=groups.map((row,i)=>groups.flatMap((other,j)=>{
      if(i===j)return [];
      const k=row.filter(x=>other.includes(x)).length;
      if(k>1)throw Error("Overlapping reuse groups");
      return k?[j]:[];
    }));
    const n=groups.length;
    if(n>16)throw Error("This exhaustive demo is limited to 16 choices");
    const forced=new Array(n).fill(0),bonds=adj.map(ns=>ns.reduce((a,j)=>a|(1<<j),0));
    for(let set=1;set<(1<<n);set++){
      let size=0;
      for(let v=0;v<n;v++)if((set>>v)&1){
        if(bonds[v]&set){size=-1;break}
        size++;
      }
      if(size>0)for(let v=0;v<n;v++)if((set>>v)&1)forced[v]=Math.max(forced[v],size);
    }
    const best=Math.max(...forced);
    const rows=adj.map((ns,i)=>{
      const d=ns.length,s=ns.reduce((a,j)=>a+adj[j].length,0);
      let bits=0;
      if(d===2) {
        const stack=[[ns[0]]];
        while(stack.length) {
          const path=stack.pop();
          if(path.at(-1)===ns[1]){
            const length=path.length+1;
            const two=1+path.filter(j=>adj[j].length===2).length;
            bits=2+(length%2)*4+(8<<Math.min(2,two))+(64<<Math.min(2,length-two));
            break;
          }
          for(const u of adj[path.at(-1)])if(u!==i&&!path.includes(u))stack.push([...path,u]);
        }
      }
      return {d,s,bits,safe:forced[i]===best};
    });
    return {taps,groups,adj,rows,forced,best};
  }
  function universal(obs,A,B,C,D){
    if(obs!==7)return false;
    // Maxima of a linear function on each interval use its endpoints.
    // Checks the 191 inequalities without listing duplicate endpoints.
    const top=Math.max(2*A+4*B,2*A+8*B,4*A+8*B,4*A+16*B);
    for(const k of [2,3,4]){
      if(A+k*B<=Math.max(top,k*(A+B),k*(A+4*B)))return false;
    }
    for(const k of [3,4]){
      if(2*(A+C)+(k+2)*(B+D)<=Math.max(top,2*(A+C)+4*(B+D)))return false;
    }
    return true;
  }
  function analyze(problems,r){
    if(![1,2,3].includes(r))throw Error("Invalid weight bound");
    const results=Array.from({length:8},()=>({count:0,universal:0,first:null}));
    for(let obs=0;obs<9;obs++)for(let A=-r;A<=r;A++)for(let B=-r;B<=r;B++)
      for(let C=-r;C<=r;C++)for(let D=-r;D<=r;D++){
        let bad=0;
        problems.forEach(({rows},i)=>{
          let best=-Infinity,wrong=-Infinity;
          for(const {d,s,bits,safe} of rows){
            const value=A*d+B*s+((bits>>obs)&1)*(C*d+D*s);
            if(safe)best=Math.max(best,value);else wrong=Math.max(wrong,value);
          }
          if(wrong>=best)bad|=1<<i;
        });
        const exact=universal(obs,A,B,C,D);
        const w=[A,B,C,D],norm=w.reduce((n,v)=>n+Math.abs(v),0);
        for(let mask=0;mask<8;mask++)if(!(mask&bad)){
          const result=results[mask];
          result.count++;
          if(exact)result.universal++;
          if(!result.first||norm<result.first.norm)result.first={obs,w,norm,exact};
        }
      }
    return results;
  }
  const api={problem,analyze,universal};
  if(typeof module!=="undefined"&&module.exports)module.exports=api;
  else scope.Teaching=api;
})(typeof window==="undefined"?{}:window);
