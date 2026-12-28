/* Compare every decision, reading and fallback on the 128 archived array tasks. */
const path=require("node:path"), fs=require("node:fs"), zlib=require("node:zlib");
const assert=require("node:assert/strict"), crypto=require("node:crypto");
const E=require("./engine.js");
require("./examples.js");
const samples=globalThis.SensorExamples;
const bytes=fs.readFileSync(path.join(__dirname,"../../results/reduction/history.zlib"));
assert.equal(crypto.createHash("sha256").update(bytes).digest("hex"),samples.source);
// Preserve large integers in the oracle transcript. Input tape values are small.
const source=zlib.inflateSync(bytes).toString().replace(/([:\[,])([0-9]{16,})(?=[,\]}])/g,'$1"$2"');
const archive=JSON.parse(source);
let layouts=0,measurements=0,overrides=0,cases=0;
for (const spec of archive.inputs.slice(0,128)) {
  const task=E.build(spec,samples), record=archive.histories[task.name];
  assert.equal(task.R,record[0]);
  assert.equal(task.capacity,BigInt(record[1]));
  assert.equal(task.target,BigInt(record[2]));
  const chosen=samples.cases.find(a=>a[0]===task.name);
  if(chosen){assert.deepEqual(chosen,spec);cases++;}
  for(const mode of ["field","learned","normalized"]) {
    const layout=task.search(mode);
    const [ok,cost,targets,bill,log]=record[3][mode+"-blind"];
    assert.equal(layout.ok,Boolean(ok));
    assert.equal(layout.entries,BigInt(cost));
    assert.equal(layout.calls,targets);
    assert.equal(layout.calls,bill);
    const charged=layout.steps.concat(layout.verification);
    assert.equal(charged.length,log.length);
    for(let i=0;i<charged.length;i++){
      const t=charged[i],[kind,pool,v,h]=log[i];
      assert.equal(kind,i<charged.length-1?"target":"verify");
      assert.equal(pool,t.pool);assert.equal(v,t.sensor);assert.equal(t.price,BigInt(h));
      measurements++;
      if(chosen&&t.options)for(const o of t.options){
        const change=task.search(mode,{index:i,v:o.v});
        assert.equal(change.steps[i].sensor,o.v);
        assert.equal(change.steps[i].price,o.price);
        assert.equal(change.ok,change.found===task.D);
        assert.equal(change.ok,change.entries===task.target);
        overrides++;
      }
    }
    layouts++;
  }
}
assert.equal(cases,4);
assert.equal(layouts,384);
console.log({layouts,measurements,overrides,cases});
const sample=E.build(samples.cases[0],samples);
for (const id of ["field","learned","normalized"]) {
  const r=sample.search(id);
  console.log(id,r.steps[1].sensor,r.calls,String(r.entries),r.ok);
}
