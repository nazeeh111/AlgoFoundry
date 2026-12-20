"use strict";
const assert=require("node:assert/strict");
const fs=require("node:fs");
const {createHash}=require("node:crypto");
function integerDigest(value) {
  const digits=value.toString(16);
  return createHash("sha256").update(Buffer.from(digits.length%2?"0"+digits:digits,"hex")).digest("hex");
}
const api=require("../demo/probes/compute.js");
const data=require("../demo/probes/data.js");
const load=path=>JSON.parse(fs.readFileSync(path,"utf8"));
const published=load("results/hosts.json");
const weights=api.train(data.profiles);
assert.deepEqual(weights,load("model/law.json").weights.map(BigInt));
assert.deepEqual(data.weights.map(BigInt),weights);
assert.deepEqual(data.profiles,load("results/laws/profiles.json").items.map(x=>x.observed));
assert.equal(weights.filter(Boolean).length,6);
assert.throws(()=>api.train(data.profiles.slice(0,75)));
for(const x of data.cases) {
  const predicted=api.forecast(weights,x.scores.slice(0,8)).values;
  assert.equal(predicted[0],BigInt(x.scores[8]));
  assert.equal(predicted[1]===BigInt(x.scores[9]),x.tag!=="hardest");
  console.log(x.tag,predicted.map(String).join("/"),"actual",x.scores.slice(8).join("/"));
}
for(const g of data.graphs) {
  const p=published[g.m-1];
  assert.deepEqual(g.hosts,p.hosts);
  assert.deepEqual(g.nodes,p.answer.nodes);
  const final=api.verifyGraph(g);
  assert.deepEqual(final.map(integerDigest),p.count_digests);
  for(let j=0;j<api.program(g.m).length;j++) {
    for(const mode of ["path","star","witness"]) {
      const t=api.testTree(g.m,j,mode);
      const [a,b]=g.hosts.map(h=>api.mapped(h,t));
      assert.equal(a!==b,mode==="witness" && t.length===g.expected);
    }
  }
}
console.log("All seven adjacency pairs and every displayed test, including paths and stars, passed.");
