(function(scope){
  "use strict";
  const engine=typeof module!=="undefined"&&module.exports?require("./engine.js"):scope.Foundry;
  const adjacent=(adj,i,j)=>adj[i].includes(j);
  const links=adj=>adj.flatMap((list,i)=>list.filter(j=>j>i).map(j=>[i,j]));
  function enumerate(adj){
    const n=adj.length;
    if(n!==16) throw Error("Unexpected challenge size");
    const forced=new Array(n).fill(0);
    const witnesses=forced.slice();
    let maximum=0;
    const bits=adj.map(ns=>ns.reduce((v,j)=>v|(1<<j),0));
    for(let mask=1;mask<(1<<n);mask++){
      let size=0,valid=true;
      for(let i=0;i<n;i++) if(mask>>i&1){
        if(mask&bits[i]) {valid=false;break}
        size++;
      }
      if(!valid) continue;
      maximum=Math.max(maximum,size);
      for(let i=0;i<n;i++) if(mask>>i&1 && size>forced[i]){
        forced[i]=size;witnesses[i]=mask;
      }
    }
    return {maximum,forced,witnesses};
  }

  function points(adj){
    const center=adj.findIndex((a,i)=>a.length===3 &&
      !a.some(b=>a.some(c=>b!==c&&adj[b].includes(c))));
    const xy=adj.map(()=>[0,0]);
    // One arm per spoke. A triangle closes each arm.
    const cx=340,cy=260;
    xy[center]=[cx,cy];
    adj[center].forEach((u,i)=>{
      const theta=[-Math.PI/2,Math.PI/6,5*Math.PI/6][i];
      const dx=Math.cos(theta),dy=Math.sin(theta);
      const pos=(r,t=0)=>[cx+dx*r-dy*t,cy+dy*r+dx*t];
      const v=adj[u].find(j=>j!==center), w=adj[v].find(j=>j!==u);
      xy[u]=pos(52);xy[v]=pos(104);xy[w]=pos(156);
      adj[w].filter(j=>j!==v).forEach((j,k)=>xy[j]=pos(220,k===0?-44:44));
    });
    return xy;
  }
  function solve(data,table,observer){
    const {adjacency:adj,faces}=data;
    const active=new Set(adj.map((_,i)=>i)),order=[];
    const rings=[];
    for(let i=0;i<16;i++) for(let j=i+1;j<16;j++) for(let k=j+1;k<16;k++){
      if(adjacent(adj,i,j)&&adjacent(adj,j,k)&&adjacent(adj,i,k)) rings.push([i,j,k]);
    }
    // The only cycles in this example are its three terminal triangles.
    if(rings.length!==3) throw Error("Wrong example");
    while(active.size){
      let best=null;
      const ns=v=>adj[v].filter(x=>active.has(x));
      const degree=v=>ns(v).length;
      for(const i of active){
        const ds=ns(i).map(degree).sort((a,b)=>a-b);
        const bit=ds.length===2&&rings.some(c=>c.includes(i)&&c.every(x=>active.has(x))&&c.filter(x=>degree(x)>2).length===1);
        const safe=ds.length<=1||(bit&&ds.at(-1)>2);
        const score=table.get(ds.join(","));
        const layer=Number(observer&&safe);
        if(!best||layer>best.layer||layer===best.layer&&score>best.score) best={i,score,ds,bit,layer};
      }
      order.push(best);
      for(const j of [best.i,...adj[best.i]]) active.delete(j);
    }
    return order;
  }

  function circuit(problem,faces,order){
    const adds=[],rows=Array.from({length:problem.m},()=>new Set());
    for(const [r,c] of problem.edges) rows[r].add(c);
    for(const i of order){
      const [a,b,u,v]=faces[i];
      for(const r of [u,v]){
        if(!rows[r].delete(a)||!rows[r].delete(b)) throw Error("Conflict");
        rows[r].add(problem.n+adds.length);
      }
      adds.push([a,b]);
    }
    const roots=rows.map(row=>[...row].reduce((a,b)=>{adds.push([a,b]);return problem.n+adds.length-1}));
    const polys=Array.from({length:problem.n},(_,i)=>[i]);
    for(const [a,b] of adds)polys.push([...polys[a],...polys[b]]);
    for(let r=0;r<problem.m;r++){
      const actual=polys[roots[r]].sort((a,b)=>a-b);
      const expected=problem.edges.filter(e=>e[0]===r).map(e=>e[1]).sort((a,b)=>a-b);
      if(actual.join()!==expected.join()) throw Error("Coefficient mismatch");
    }
    return {adds,roots};
  }
  const api={enumerate,links,points,solve,circuit};
  if(typeof module!=="undefined"&&module.exports) module.exports=api;
  else scope.Challenge=api;
})(typeof window==="undefined"?{}:window);
