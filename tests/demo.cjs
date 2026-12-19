"use strict";
const engine=require("../demo/engine.js"),data=require("../demo/data.js");
const lab=require("../demo/challenge.js");
const assert=require("node:assert/strict");
const policies={};
for(const [name,{weights,reference}] of Object.entries(data.policies)){
  policies[name]=engine.compile(weights,reference);
  assert.equal(policies[name].size,70);
}
for(const spec of data.examples){
  for(const [key,table] of Object.entries(policies)){
    const result=engine.run(spec,table);
    assert.equal(result.g.direct,spec.expected.direct);
    assert.equal(result.certificate.cost,spec.expected.minimum);
    if(spec.expected.trace[key])assert.deepEqual(result.learned.chosen,spec.expected.trace[key]);
  }
}
const witness=data.obstruction;
const graph=lab.enumerate(witness.adjacency);
assert.deepEqual(graph.forced,witness.forced);
assert.equal(graph.maximum,7);
assert.equal(new Set(lab.points(witness.adjacency).map(p=>p.join())).size,16);
for(const first of witness.adjacency.keys()){
  const mask=graph.witnesses[first];
  const picked=witness.adjacency.map((_,i)=>i).filter(i=>(mask>>i)&1);
  assert.ok(picked.includes(first));
  assert.equal(lab.circuit(witness.problem,witness.faces,picked).adds.length,30-graph.forced[first]);
}
for(const [name,table] of Object.entries(policies)){
  for(const observer of [false,true]){
    const sel=lab.solve(witness,table,observer);
    const program=lab.circuit(witness.problem,witness.faces,sel.map(o=>o.i));
    if(observer) assert.equal(program.adds.length,23);
    if(!observer&&name==="echo") assert.equal(program.adds.length,24);
  }
}
for(let mask=0;mask<512;mask++){
  const spec={width:3,height:3,sites:Array.from({length:9},(_,i)=>i).filter(i=>mask>>i&1)};
  const r=engine.run(spec,policies.echo);
  const faces=[...r.g.faces.keys()];
  let max=0;
  for(let i=0;i<1<<faces.length;i++){
    const set=faces.filter((v,j)=>i>>j&1);
    if(set.every(v=>r.g.adj.get(v).every(j=>!set.includes(j))))max=Math.max(max,set.length);
  }
  assert.equal(max,r.certificate.chosen.length);
}
console.log("Four live checkpoints, ten saved inputs, 512 edited masks and 65,536 subsets verified.");
const teaching=require("../demo/teaching.js");
const supports=data.teachers.map(teaching.problem);
assert.deepEqual(supports.map(t=>[t.groups.length,t.best]),[[3,2],[7,4],[15,8]]);
const counts=[
 [729,243,243,162,18,7,3,3],
 [5625,2250,2025,1350,340,249,35,30],
 [21609,9261,8379,5733,1705,1352,519,491]
];
for(let range=1;range<=3;range++){
  const fits=teaching.analyze(supports,range);
  assert.deepEqual(fits.map(r=>r.count),counts[range-1]);
  assert(fits.every(r=>r.universal===[3,30,123][range-1]));
  assert.deepEqual(fits[7].first,{obs:7,w:[-1,0,0,1],norm:2,exact:true});
}
console.log("All eight lesson selections at three capacity limits reproduced.");
const growth=require("../demo/growth.js"), pool=require("../results/growth/pool.json");
const queries=require("../results/growth/active.json");
const source=require("../results/growth/source.json");
assert.equal(data.growth[0].selected.id,source.initial_ids[0]);
assert.equal(data.growth[0].remaining,source.initial_ids.length);
for(const j of [0,1]){
  assert.deepEqual(data.growth[j+1].selected,queries[j].selected);
  assert.equal(data.growth[j+1].remaining,queries[j].remaining);
  assert.equal(data.growth[j+1].k,queries[j].k);
}
function tapGraph(taps){
  const pairs=new Map(), groups=new Set();
  for(const a of taps)for(const b of taps)if(a<b){
    const key=b-a;
    assert(Number.isSafeInteger(a)&&Number.isSafeInteger(b));
    const v=pairs.get(key)||[];
    for(const [x,y] of v){
      if(a!==y&&b!==x)groups.add([x,y,a,b].sort((u,v)=>u-v).join(","));
    }
    v.push([a,b]);pairs.set(key,v);
  }
  const rows=[...groups].map(q=>q.split(",").map(Number))
      .sort((a,b)=>a[0]-b[0]||a[1]-b[1]||a[2]-b[2]||a[3]-b[3]);
  return rows.map((a,i)=>rows.flatMap((b,j)=>i!==j&&a.some(v=>b.includes(v))?[j]:[]));
}
for(let k=1;k<=16;k++){
  const row=pool[k-1], adj=row?tapGraph(row.taps):null;
  for(let n=0;n<3;n++){
    const model=data.growth[n].selected, v=growth.run(k,model);
    assert.equal(v.adj.length,4+12*k);
    assert.equal(v.optimum,6*k+1);
    assert.equal(v.unsafe.length,n===0?3:n===2||k<9?0:3*k);
    for(const [i,[x,y]] of v.xy.entries()){
      assert(x>11&&x<545&&y>11&&y<453);
      for(let j=0;j<i;j++)assert(Math.hypot(x-v.xy[j][0],y-v.xy[j][1])>2*Math.min(10.5,152/(2*k+1)));
    }
    if(row){
      assert.equal(v.optimum,row.optimum);
      const measured=growth.rank(adj,model);
      const pairs=(s,bad)=>s.map((v,i)=>[v,bad[i]]).sort((a,b)=>a[0]-b[0]||a[1]-b[1]);
      assert.deepEqual(pairs(measured,row.labels.map(x=>x<row.optimum)),pairs(v.scores,v.forbidden));
    }
    if(n===2){
      assert.equal(v.top.length,6);
      const loop=growth.probe(v.adj,v.probes.loop,model.program);
      const spoke=growth.probe(v.adj,v.probes.spoke,model.program);
      assert.equal(loop.visited.length,2*k);assert.equal(loop.outside.length,1);
      assert.equal(spoke.visited.length,2*k);assert.equal(spoke.outside.length,2);
    }
  }
}
console.log("All 48 size/checkpoint combinations checked against solver labels or analytical predictions.");
