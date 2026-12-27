"use strict";
const assert=require("node:assert/strict"),fs=require("node:fs"),crypto=require("node:crypto");
const {build,unit}=require("../demo/geometry/engine.js");
require("../demo/geometry/data.js");
const {examples,stages,weights_sha256}=global.GeometryCases;
const read=p=>JSON.parse(fs.readFileSync(p));
const source=read("results/centering/traces.json");
const weights=read("results/centering/models/conditional.json").stages;
assert.equal(crypto.createHash("sha256").update(fs.readFileSync("model/centering.json")).digest("hex"),weights_sha256);
assert.deepEqual(stages,weights.map(k=>k.weights));
let calls=0;
for(const problem of examples){
  const runner=build(problem);
  const old={geometry:"incident",tick:unit};
  const action=runner.pick(stages.at(-1));
  assert.throws(()=>runner.solve({geometry:"incident",tick:-1}),/Outside/);
  const rows=runner.enumerate(old);
  for(const q of [old,action]){
    const play=runner.solve(q);
    const proof=runner.enumerate(q);
    assert.equal(proof.length,2**(problem.matrix.length-1));
    for(const trial of play.trials){
      assert.deepEqual(trial,proof.find(d=>d.path===trial.path));
    }
    assert.equal(play.expanded,2*problem.matrix.length-3);
    assert.equal(play.trials.length,play.trials[0].passed?1:2);
  }
  if(problem.external){
    const ref=read("examples/light-band-answer.json");
    const actual=runner.solve(action).trials[0];
    assert.equal(actual.price,ref.trials[0].cost);
    assert.deepEqual(actual.row,ref.trials[0].row);
    continue;
  }
  const failure=read("results/signed-failures.json");
  const known=failure.unreachable.includes(problem.id);
  assert.equal(rows.every(q=>!q.passed),known);
  const observed=read("results/signed-reads/cases/"+problem.id+".json");
  for(const r of rows){
    const status=observed.signs.full[parseInt(r.path,2)];
    const pass=status==="?"?failure.direct[problem.id+"/"+r.path].success:status==="1";
    assert.equal(r.passed,pass);
  }
  const record=source.find(r=>r.key===problem.id);
  assert.deepEqual(runner.features,record.features);
  for(const [j,geometry] of ["incident","dual"].entries()){
    let lo=0;
    for(const [end,i,k] of record.ranges[j]){
      for(const tick of new Set([lo,end,(lo+end)>>1])){
        const reply=runner.solve({geometry,tick});
        const [first,last]=reply.trials;
        assert.deepEqual(first.coords,record.coords[i]);
        if(last) assert.deepEqual(last.coords,record.coords[k]);
        assert.equal(record.limit,first.limit);
        calls++;
      }
      lo=end+1;
    }
    assert.equal(lo,2*unit+1);
  }
  const broken=structuredClone(problem);
  broken.real[0]="1000000";
  assert.throws(()=>build(broken),/optimum/);
  console.log(problem.id,"old passes",rows.filter(t=>t.passed).length,
    "attempts",stages.map(w=>runner.solve(runner.pick(w)).trials.map(v=>v.price)),
    "cap",runner.limit);
}
console.log(examples.length,"exact designs and",calls,"interval boundary and interior samples passed.");
