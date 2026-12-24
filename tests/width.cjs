"use strict";
const fs=require("node:fs");
const assert=require("node:assert/strict");
const engine=require("../demo/width/solver.js");
require("../demo/width/timeline.js");
const folder="results/missing/";
const read=path => JSON.parse(fs.readFileSync(path,"utf8"));
const ref=read("results/missing-verified.json").widths;
const data={};
for(const name of fs.readdirSync(folder).filter(q=>q.startsWith("range-"))) {
  Object.assign(data,read(folder+name));
}
const every=process.argv.includes("--all");
let checked=0,failures=0;
for(let n=4;n<=2051;n++){
  assert.equal(parseInt(WidthHeights[n-4],36),ref[n].bits);
  if(!every && n>12 && n%127!==0 && ![199,260,516,775,1028,1536,1537,1538,2048,2051].includes(n)) continue;
  const {certificate,audit}=engine.solve(n);
  assert.deepEqual(certificate,data[n].certificate,"certificate "+n);
  assert.equal(audit.rows,ref[n].medians);
  assert.equal(audit.integers,ref[n].pairs);
  assert(Math.abs(audit.excessPPB-ref[n].excess_ppb)<=1);
  if(n<=8 || n===1537) {
    assert.throws(()=>engine.verify({...certificate,integer:[42,43]}));
    assert.throws(()=>engine.verify({...certificate,real:["0","0"]}));
    assert.throws(()=>engine.verify({...certificate,bits:certificate.bits+1,integer:certificate.integer.map(x=>2*x)}));
    failures+=3;
  }
  checked++;
  if(every && n%256===0) console.log("through",n);
}
assert.equal(WidthHeights.length,2048);
assert.throws(()=>engine.solve(4.5));
assert.throws(()=>engine.solve(2052));
for(let r=20;r<=128;r++){
  const center=r%2?-3:3,low=2*r+2;
  const high=2*r+3*Math.ceil(Math.floor(r/2)/3)+3;
  const bits=Array.from({length:9},(_,i)=>engine.windowDepth(r,i-4));
  assert.equal(bits.filter(m=>m===low).length,1);
  assert.equal(bits[center+4],low);
  assert.equal(bits[center+3],high);
  assert.equal(bits[center+5],high);
  assert.equal(bits[4],Math.ceil(5*r/2)+4);
}
console.log(checked,"independent browser solves and lower proofs,",failures,"tamper rejections, 109 nine-site windows");
