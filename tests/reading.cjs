"use strict";
const fs=require("node:fs"),assert=require("node:assert/strict");
require("../demo/reading/data.js");
const data=global.ReadLabData,engine=require("../demo/reading/engine.js");
const lab=engine.make(data);
const raw=f=>JSON.parse(fs.readFileSync("results/"+f+".json","utf8"));
const order=raw("read-order/comparisons"),memory=raw("read-memory/scores");
const diagnostic=raw("read-memory-check").disjoint;
const names=["stage-1","stage-2","stage-3","stage-4","stage-5","balanced"];
for (const [index,name] of names.entries()) {
  for (const [set,key] of [["history","original"],["balanced","balanced"]]) {
    const m=lab.summarize(index,set);
    assert.equal(m.paths,2160);
    assert.equal(m.requests,set==="history"?3:1);
    assert.equal(m.cost.memory,memory[key][name]);
    assert.equal(m.cost.single,order[key][name].total);
    assert.equal(m.cost.fixed,order[key][name+"-static"].total);
  }
  if ([0,4,5].includes(index)) {
    for (const [set,key] of [["sourceOnly","only_original"],["excluded","only_balanced"],["common","common"]]) {
      const m=lab.summarize(index,set);
      assert.equal(m.paths,diagnostic[key].paths);
      for(const k of ["single","memory"]) assert.equal(m.cost[k],diagnostic[key].costs[name][k]);
    }
  }
}
const pairs=data.cases;
assert.equal(pairs.length,2);
for (const [j,scenario] of pairs.entries()) {
  const sides=scenario.rows.map(i=>lab.samples[i]);
  assert.equal(sides[0].x[2],sides[1].x[2]);
  assert.equal(sides[0].task,sides[1].task);
  let total=0;
  for (const [idx,sample] of sides.entries()) {
    const route=lab.decisions(sample,4,"memory");
    assert.deepEqual(route,lab.decisions(sides[0],4,"memory"));
    const p=lab.replay(sample,route);
    total+=p.bought.size;
    assert.equal(p.answer.pass,j===0 && idx===1);
    assert.ok(p.answer.total<=p.answer.limit);
    assert.equal(lab.replay(sample,route.slice(0,p.bought.size-1)).answer,null);
    assert.throws(()=>lab.replay(sample,[2,2]));
  }
  assert.equal(total,scenario.best);
}
for (const [kind,initial] of [["single",2],["memory",2]]) {
  const full=lab.summarize(4,"history");
  let queries=0,total=0;
  for (const index of lab.parts.history) {
    let n=0;
    const row=lab.samples[index];
    const x=new Proxy(row.x,{get(target,field) {
      n++;
      assert.equal(Number(field),initial);
      return target[field];
    }});
    const order=lab.decisions({...row,x},4,kind);
    assert.equal(n,1);
    const r=lab.replay(row,order);
    total+=r.bought.size;
    if (!r.answer) queries++;
  }
  assert.equal(total,full.cost[kind]);
  assert.equal(queries,full.requests);
}
assert.throws(()=>lab.summarize(9,"history"));
assert.throws(()=>engine.make({...data,error:0}));
console.log("All six read programs and lookup controls matched. Both pairs and 4,320 sequential traces verified.");
