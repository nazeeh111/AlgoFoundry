const assert=require("node:assert/strict");
require("../demo/bounds/data.js");
const lab=require("../demo/bounds/engine.js");
const D=globalThis.priceEvidence;
for (let j=0;j<D.pair.length;++j) {
  const m=lab.make(D,j);
  const a=m.select(m.row.low);
  const b=m.select(m.row.high);
  assert.equal(a.pass,true);
  assert.equal(b.pass,false);
  const sides=new Set();
  for (let k=m.row.low;k<=m.row.high;++k) {
    const v=m.select(k);
    assert(Math.abs(v.plot(100)-k)<1e-7);
    if(v.parity)sides.add(v.pass);
    for (let [i,x] of v.readings.entries()) {
      assert.equal(BigInt(x[0])*BigInt(a.readings[i][1]),BigInt(a.readings[i][0])*BigInt(x[1]));
    }
  }
  assert.equal(sides.size,j===0?2:1);
  assert.throws(()=>m.select(m.row.high+1));
  const altered=JSON.parse(JSON.stringify(D));
  altered.pair[j].alternate[0][0]="1";
  assert.throws(()=>lab.make(altered,j));
}
for(let stage=1;stage<=5;++stage) {
  const mix=require("../results/blend/stage-"+stage+".json");
  for(const k of [1,2]) {
    const report=require("../results/screen/fits/stage-"+stage+"-k"+k+".json");
    const measured=lab.evaluate(D,stage,k===1?"single":"sparse",true);
    assert.deepEqual(measured.rows,report.model.coefficients);
    assert.equal(measured.misses,report.history.unresolved);
    assert.equal(measured.n,report.history.samples);
  }
  const a=lab.evaluate(D,stage,"pair",true);
  assert.deepEqual(a.rows,mix.model.coefficients);
  assert.equal(a.misses,mix.results.reduce((v,x)=>v+x.unresolved,0));
  console.log(stage,["simple","single","pair","sparse","all"].map(k=>lab.evaluate(D,stage,k).misses));
}
assert.equal(D.cases.length,98);
assert.equal(lab.evaluate(D,5,"all").misses,3);
console.log("Twelve alternative prices, five checkpoints and 98 contested inputs verified");
