/* The registered three-arm examples, using no labels to rank moves. */
const Growth = (() => {
  "use strict";
  function graph(k) {
    if(!Number.isInteger(k)||k<1||k>16)throw new RangeError("Scale must be 1 through 16");
    const adj=[], xy=[], forbidden=[], probes={};
    function vertex(x,y,bad) {
      adj.push([]);xy.push([x,y]);forbidden.push(bad);
      return xy.length-1;
    }
    function join(i,j){adj[i].push(j);adj[j].push(i)}
    const size=2*k+1;
    vertex(22,232,false);
    for(let a=-1;a<=1;a++){
      let last=0;
      const y=232+154*a;
      for(let j=1;j<=size;j++){
        const t=j/size;
        const v=vertex(22+392*t,232+(y-232)*(1-(1-t)**3),j%2===1);
        join(last,v);last=v;
        if(a===0&&j===size-1)probes.spoke=v;
      }
      const junction=last;
      for(let j=1;j<size;j++){
        const angle=2*Math.PI*j/size;
        const v=vertex(476-62*Math.cos(angle),y+62*Math.sin(angle),false);
        join(last,v);last=v;
        if(a===0&&j===1)probes.loop=v;
      }
      join(last,junction);
    }
    return {k,adj,xy,probes,forbidden,optimum:6*k+1};
  }

  function probe(adj,i,p) {
    const degree=adj[i].length;
    if(degree!==p.degree)return {bit:0,visited:[],outside:[],crossings:0};
    const reached=new Set([i]), queue=[[i,0]];
    for(const [j,r] of queue){
      if(p.rounds!=="until_stable"&&r>=p.rounds)continue;
      for(const v of adj[j]){
        if(!reached.has(v)&&adj[v].length===degree){
          queue.push([v,r+1]);reached.add(v);
        }
      }
    }
    const visited=[...reached], edges=visited.flatMap(j=>adj[j].filter(v=>!reached.has(v)));
    const outside=[...new Set(edges)];
    const row={one:1,degree,crossings:edges.length,outside:outside.length};
    const x=row[p.left], y=row[p.right];
    if(x==null||y==null||!["<","=",">"].includes(p.relation))throw new Error("Unknown observation");
    const bit=Number(p.relation==="="?x===y:p.relation==="<"?x<y:x>y);
    return {bit,visited,outside,crossings:edges.length};
  }

  function rank(adj,model) {
    const [a,b,c,e]=model.coefficients;
    return adj.map((row,i)=>{
      const d=row.length, s=row.reduce((t,j)=>t+adj[j].length,0);
      const t=probe(adj,i,model.program).bit;
      return a*d+b*s+(c*d+e*s)*t;
    });
  }

  function run(k,model) {
    const g=graph(k);
    const scores=rank(g.adj,model), high=Math.max(...scores);
    const top=scores.flatMap((x,i)=>x===high?[i]:[]);
    return {...g,scores,top,unsafe:top.filter(i=>g.forbidden[i])};
  }
  return {graph,probe,rank,run};
})();
if(typeof module!=="undefined"&&module.exports)module.exports=Growth;
