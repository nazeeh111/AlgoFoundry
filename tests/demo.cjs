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
const sel=require("../demo/selector.js"), pair=data.selector;
const twin=require("../results/twins/examples.json");
const ballots=[];
assert.deepEqual(pair.ids,source.initial_ids);
assert.deepEqual(pair.stages,require("../results/selector/learn.json")[0].versions);
for(const [i,spec] of pair.filters.entries()){
  const g=sel.build(spec.spec), top=sel.top(g.adj,data.growth[0].selected), row=twin.instances[i];
  assert.equal(g.adj.length,128);assert.equal(top.length,24);
  assert(sel.check(spec.program,spec.taps));
  assert.equal(spec.program.ops.length,317);
  const invalid=JSON.parse(JSON.stringify(spec.program));
  invalid.ops[0][2]=0;
  assert(!sel.check(invalid,spec.taps));
  const votes=sel.votes(g.adj,pair.ids), result=sel.reveal(g,votes);
  assert.deepEqual(votes[0],top);
  assert.equal(result.best,row.best);
  assert.deepEqual([...result.forced].sort(),[...row.forced].sort());
  assert.equal(result.remaining,row.remaining);
  assert.equal(pair.ids[result.winner],row.winner);
  assert.equal(result.errors.length,3*i);
  const patterns=g.adj.map((_,v)=>votes.map(s=>Number(s.includes(v))).join("")).sort();
  ballots.push(patterns);
  for(const [k,model] of pair.stages.entries()){
    const prediction=sel.infer(g,top,model,data.growth[2].selected);
    if(k===3)assert.deepEqual(prediction,result.errors);
    if(k>0&&k<3)assert.equal(prediction.length,0);
  }
}
assert.deepEqual(ballots[0],ballots[1]);
console.log("Both 380-tap programs, all conditional values and 822 matched ballots for each filter passed.");
for(const [tag,answer] of [["parity-control",0],["fold",1]]){
  const raw=data.fold[tag];
  assert.deepEqual(raw,require("../model/"+tag+".json"));
  for(const moves of [[1],[2],[3],[1,3],[1,2,3]]){
    const p=sel.group({adj:data.fold.path},moves,raw,data.growth[2].selected);
    assert.deepEqual(p.warnings,moves.map(i=>Number(i!==2)));
    assert.equal(p.answer,moves.length>1?answer:Number(moves[0]!==2));
  }
}
console.log("The five-choice cancellation counterexample agrees with both trained checkpoints.");

const edit=require("../demo/edits.js");
const [guided,blind]=data.edits.weights;
assert.deepEqual(guided,require("../model/edits.json"));
assert.deepEqual(blind,require("../model/second-edits.json"));
const table=[[6,6,6,7],[4,5,5,5],[5,5,5,5],[12,12,12,13]];
let deletions=0;
for (const [j,lake] of data.edits.lakes.entries()){
  const graph=edit.graph(lake);
  const ids=graph.flatMap((row,u)=>row.filter(v=>v>u).map(v=>[u,v]));
  const keys=ids.map(e=>edit.edge(...e));
  const maskCount=1<<keys.length;
  const tests=[];
  for(let set=0;set<maskCount;set++){
    const ends=ids.filter((_,i)=>set&(1<<i)).flat();
    if(new Set(ends).size===ends.length)tests.push([set,ends.length/2]);
  }
  for(let cut=0;cut<maskCount;cut++){
    const removed=keys.filter((_,i)=>cut&(1<<i));
    const a=edit.solve(lake,removed,guided);
    const b=edit.solve(lake,removed,blind);
    assert.equal(a.minimum,ids.length*2-Math.max(...tests.filter(([m])=>!(m&cut)).map(t=>t[1])));
    assert.deepEqual(a.program,b.program);
    assert.deepEqual(a.bits.map(x=>1-x),b.bits);
    assert.deepEqual(a.cover,b.cover);
    assert.equal(a.forbidden.length,removed.length);
    assert.ok(a.matched.every(e=>!removed.includes(edit.edge(...e))));
    deletions++;
  }
  for(let state=0;state<4;state++){
    const removed=lake.examples.filter((_,i)=>state&(1<<i)).map(e=>edit.edge(...e));
    const result=edit.solve(lake,removed,blind);
    assert.equal(result.minimum,table[j][state]);
    if(j<2){
      const py=require("../results/edit-examples/"+lake.id+".json").outputs[state];
      assert.deepEqual(result.program,py.program);
      assert.deepEqual(result.matched,py.matching);
      assert.deepEqual(result.cover,py.cover);
    }
  }
}
assert.throws(()=>edit.solve(data.edits.lakes[0],["0-3"],guided));
assert.throws(()=>edit.solve(data.edits.lakes[0],[],{...guided,code:[0,0,0,0]}));
console.log("Both charge models checked against every matching for all",deletions,"restriction sets on four lakes.");

const comparison=require("../demo/comparison.js");
const stored=require("../results/mini/rounds.json");
const round=comparison.run(data.comparison,data.growth[2].selected.program);
assert.deepEqual(round[0].values,stored.scores);
assert.deepEqual(round[1].values,stored.runs["101"].scores);
assert.deepEqual(round[1].active,stored.runs["101"].eligible);
assert.deepEqual(round.map(r=>[r.active.length,r.best,r.winners,r.transitions.length]),[[110,56,32,4],[54,8,96,2]]);
assert.equal(round[0].test[6].answer,round[0].test[10].answer);
assert.notEqual(round[1].test[6].answer,round[1].test[10].answer);
console.log("All 9,216 comparison scores, both fitted winners and the 54 retained pairs verified.");
