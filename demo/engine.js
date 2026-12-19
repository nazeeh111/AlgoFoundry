// Implementation independent of the synthesis engine. A site is a row-major
// index. A face is identified by its upper-left site. No network requests.
(function(scope) {
  "use strict";
  const range=n=>Array.from({length:n},(_,i)=>i);
  const asc=(a,b)=>a-b;
  const same=(a,b)=>a.length===b.length&&a.every((e,i)=>e===b[i]);
  const sigKey=degrees=>degrees.slice().sort(asc).join(",");
  const key=(u,v)=>Math.min(u,v)+"-"+Math.max(u,v);
  function assert(test,msg){if(!test) throw Error(msg)}
  function signatures(){
    const list=[];
    function visit(s){
      list.push(s);
      if(s.length<4) for(let i=s.at(-1)||1;i<=4;i++) visit(s.concat(i));
    }
    visit([]);return list;
  }

  // Run the two-round AF3 policy on canonical incidence neighborhoods.
  // In a square grid all groups have four entries and log2(|group|/4)=0.
  function compile(weights,reference){
    const H=8, zero=()=>new Array(H).fill(0), add=(x,y)=>x.map((v,i)=>v+y[i]);
    let offset=0;
    const row=()=>{const a=weights.slice(offset,offset+H);offset+=H;return a};
    const matrix=()=>range(H).map(row);
    const bias=row();row();
    const layer=()=>({vertex:matrix(),skip:matrix(),action:matrix(),vb:row(),vs:row(),ab:row(),as:row()});
    const layers=[layer(),layer()],head=row();
    assert(offset+1===weights.length&&weights.every(Number.isFinite),"Invalid AF3 weights");
    const dot=(b,x,w)=>b.map((v,j)=>x.reduce((u,y,i)=>u+y*w[i][j],v));
    const avg=values=>values.reduce(add,zero()).map(z=>z/values.length);
    function vertex(L,a,b){
      const x=dot(L.vb,b?avg([a,b]):a,L.vertex);
      return x.map((v,i)=>Math.tanh(v+(b?L.vs[i]:0)));
    }
    const face=(L,a,bonds)=>dot(dot(L.ab,a,L.skip),avg(bonds),L.action).map(Math.tanh);
    const z=bias.map(Math.tanh);
    const first=range(5).map(d=>face(layers[0],z,range(4).map(i=>vertex(layers[0],z,i<d?z:null))));
    const scores=new Map();
    for(const sig of signatures()){
      const y=first[sig.length];
      const out=face(layers[1],y,range(4).map(i=>vertex(layers[1],y,i<sig.length?first[sig[i]]:null)));
      const v=head.reduce((acc,u,i)=>acc+u*out[i],0);
      scores.set(sigKey(sig),Math.sign(v)*Math.floor(Math.abs(v)*1e6+.5));
    }
    assert(reference.length===70&&reference.every(([s,x])=>scores.get(sigKey(s))===x),
           "This browser does not reproduce the released scores");
    return scores;
  }

  function build(spec){
    const {width:w,height:h,source=0}=spec;
    assert(Number.isInteger(w)&&w>=2&&Number.isInteger(h)&&h>=2&&w*h<=5000,"Unsupported grid");
    const live=new Set(spec.sites);
    const xy=i=>[i%w,Math.floor(i/w)], parity=i=>(i%w+Math.floor(i/w))&1;
    function neighbors(i){
      const [x,y]=xy(i),ns=[];
      if(x>0) ns.push(i-1);
      if(x+1<w) ns.push(i+1);
      if(y>0) ns.push(i-w);
      if(y+1<h) ns.push(i+w);
      return ns;
    }
    const blocked=new Set((spec.blocked||[]).map(e=>key(...e)));
    const links=new Map();
    for(const i of live) {
      assert(Number.isInteger(i)&&i>=0&&i<w*h,"Bad site");
      const ns=neighbors(i).filter(j=>live.has(j)&&!blocked.has(key(i,j)));
      if(ns.length) links.set(i,ns);
    }
    const rank=(i)=>spec.order?.[i]??i;
    const inputs=[...links.keys()].filter(i=>parity(i)===source).sort((a,b)=>rank(a)-rank(b)||a-b);
    const outputs=[...links.keys()].filter(i=>parity(i)!==source).sort((a,b)=>rank(a)-rank(b)||a-b);
    const direct=outputs.reduce((s,x)=>s+links.get(x).length-1,0);
    const corners=i=>[i,i+1,i+w+1,i+w],faces=new Map();
    for(const i of [...live].sort(asc)) {
      const [x,y]=xy(i);
      if(x===w-1||y===h-1) continue;
      const c=corners(i);
      if(!c.every((t,k)=>links.get(t)?.includes(c[(k+1)%4]))) continue;
      const pair=c.filter(t=>parity(t)===source).sort((a,b)=>rank(a)-rank(b)||a-b);
      faces.set(i,{pair,recipients:c.filter(t=>!pair.includes(t)),order:pair.map(rank)});
    }
    const adj=new Map([...faces.keys()].map(i=>[i,neighbors(i).filter(j=>faces.has(j))]));
    return {w,h,spec,xy,live,parity,inputs,outputs,links,direct,corners,faces,adj};
  }

  // Independently compute a maximum matching with augmenting paths, then
  // derive a vertex cover. The two equal sizes certify the minimum cost.
  function certify(grid){
    const {adj,parity}=grid;
    const left=[...adj.keys()].filter(v=>!parity(v));
    const mate=new Map();
    function augment(v,seen){
      for(const t of adj.get(v)){
        if(seen.has(t)) continue;
        seen.add(t);
        if(!mate.has(t)||augment(mate.get(t),seen)){
          mate.set(t,v);mate.set(v,t);return true;
        }
      }
      return false;
    }
    left.forEach(v=>augment(v,new Set()));
    const matching=left.filter(v=>mate.has(v)).map(v=>[v,mate.get(v)]);
    const queue=left.filter(v=>!mate.has(v)), reach=new Set(queue);
    for(let i=0;i<queue.length;i++){
      const v=queue[i];
      for(const t of adj.get(v)){
        if(t===mate.get(v)||reach.has(t)) continue;
        assert(mate.has(t),"Augmenting path still open");
        reach.add(t);reach.add(mate.get(t));queue.push(mate.get(t));
      }
    }
    const cover=[...adj.keys()].filter(v=>parity(v)?reach.has(v):!reach.has(v));
    const covered=new Set(cover), taken=new Set();
    for(const [a,b] of matching){
      assert(!taken.has(a)&&!taken.has(b)&&adj.get(a).includes(b),"Invalid matching");
      taken.add(a);taken.add(b);
    }
    assert(cover.length===matching.length,"Cover and matching do not meet");
    const chosen=[...adj.keys()].filter(x=>!covered.has(x));
    assert(chosen.every(x=>adj.get(x).every(v=>covered.has(v))),"Conflict in optimum");
    return {matching,cover,chosen,cost:grid.direct-chosen.length};
  }

  function plan(grid,table){
    const adj=new Map([...grid.adj].map(([i,ns])=>[i,new Set(ns)]));
    const steps=[];
    while(adj.size){
      let best=null;
      for(const [i,ns] of adj){
        const sig=[...ns].map(j=>adj.get(j).size).sort(asc);
        const priority=table?table.get(sigKey(sig)):0;
        const order=grid.faces.get(i).order;
        assert(Number.isFinite(priority),"Missing score");
        if(!best||priority>best.priority||priority===best.priority&&
           (order[0]<best.order[0]||order[0]===best.order[0]&&order[1]<best.order[1]))
          best={i,order,priority,sig,loses:[...ns]};
      }
      steps.push(best);
      const remove=[best.i,...best.loses];
      for(const i of remove){
        for(const j of adj.get(i)) adj.get(j).delete(i);
        adj.delete(i);
      }
    }
    return {steps,chosen:steps.map(s=>s.i),cost:grid.direct-steps.length};
  }

  // Straight-line program, followed by a separate coefficient expansion.
  function program(g,chosen){
    const bases=new Map(g.inputs.map((j,i)=>[j,i]));
    const rows=new Map(g.outputs.map(o=>[o,new Set(g.links.get(o))]));
    const ops=[],roots=new Map(g.outputs.map(i=>[i,[]]));
    function plus(a,b){ops.push([a,b]);return g.inputs.length+ops.length-1}
    for(const i of chosen){
      const {pair,recipients}=g.faces.get(i);
      const add=plus(...pair.map(x=>bases.get(x)));
      for(const dst of recipients){
        for(const x of pair) assert(rows.get(dst).delete(x),"Double use of an input");
        roots.get(dst).push(add);
      }
    }
    const outputs=g.outputs.map(o=>{
      const terms=roots.get(o).concat([...rows.get(o)].map(x=>bases.get(x)));
      return terms.reduce(plus);
    });
    const poly=g.inputs.map(x=>[x]);
    for(const [a,b] of ops) poly.push(poly[a].concat(poly[b]));
    outputs.forEach((j,i)=>assert(same(poly[j].slice().sort(asc),g.links.get(g.outputs[i]).slice().sort(asc)),
                                  "Coefficient error at "+i));
    assert(ops.length===g.direct-chosen.length,"Addition count mismatch");
    return {inputSites:g.inputs,outputSites:g.outputs,adds:ops,roots:outputs};
  }

  function run(spec,table){
    const g=build(spec),certificate=certify(g),learned=plan(g,table);
    const algorithm=program(g,learned.chosen),optimum=program(g,certificate.chosen);
    assert(algorithm.adds.length>=optimum.adds.length,"Impossible reported optimum");
    return {g,learned,algorithm,certificate,optimum};
  }
  const exported={build,certify,plan,program,compile,run,signatures};
  if(typeof module!=="undefined"&&module.exports) module.exports=exported;
  else scope.Foundry=exported;
})(typeof window==="undefined"?{}:window);
