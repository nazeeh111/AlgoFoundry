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
