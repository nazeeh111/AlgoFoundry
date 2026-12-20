"use strict";
const assert=require("node:assert/strict");
const data=require("../demo/precision/data.js");
const lab=require("../demo/precision/compute.js");
const expected=require("./precision.json");
let trials=0,actions=0,proofs=0;
for(const key of Object.keys(expected)) {
  const spec=data.cases[key].spec;
  assert.deepEqual(Object.keys(data.cases[key]).sort(),["id","spec","title","vertices"]);
  for(const [actor,reference] of Object.entries(expected[key])) {
    const run=lab.result(data,key,actor);
    assert.deepEqual(run.trace.map(v=>v.axis),reference.order,key+" "+actor);
    assert.deepEqual(run.x,reference.x);
    assert.equal(run.bits,reference.bits);
    assert.deepEqual(run.work,reference.work);
    const cert=run.certificate;
    const samples=lab.readings(spec);
    const goal=key==="next"?106:key==="derivative"?1:344;
    assert.equal(lab.measure(cert,samples),String(goal));
    for(const direction of [1,-1]) {
      const noisy=samples.map((v,i)=>v+direction*cert.noise[i]*Math.sign(cert.numerator[i]));
      const error=lab.number(lab.measure(cert,noisy))-goal;
      assert.ok(Math.abs(error-direction*lab.number(run.check.cost))<1e-9);
    }
    for(const corrupt of [
      c=>{c.numerator[0]++;}, c=>{c.bits--;}, c=>{c.noise[0]++;},
      c=>{c.proof[1][0]=0;}, c=>{c.proof[3].push([]);}, c=>{c.real="0";},
      c=>{c.dual[0]="3000";}, c=>{c.tolerance="1";},c=>{c.numerator[1]=1e30;}
    ]) {
      const altered=structuredClone(cert);
      corrupt(altered);
      assert.throws(()=>lab.verify(altered,spec));
    }
    trials++;
    actions+=run.trace.length;
    proofs+=run.check.nodes.length;
  }
}
const stress=lab.result(data,"stress","768");
assert.equal(stress.trace[22].axis,6);
assert.equal(stress.expense,1076);
const other=lab.result(data,"stress","768",{step:22,axis:1});
assert.equal(other.expense,882);
assert.equal(other.bits,stress.bits);
assert.equal(lab.result(data,"stress","768",{step:2,axis:3}).expense,1076);
assert.throws(()=>lab.result(data,"next","768",{step:0,axis:11}));
console.log(trials,"solves",actions,"branch decisions",proofs,"proof nodes, two forced actions and",trials*9,"rejections");
