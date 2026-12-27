"use strict";
const assert=require("node:assert/strict");
const fs=require("node:fs");
require("../demo/rice/engine.js");
const R=globalThis.RiceLab;
const raw=JSON.parse(fs.readFileSync("results/rice/states.json"));
function direct(values,b) {
  let best=[0,Infinity];
  for (let j=0;j<b;j++) {
    const score=values.reduce((s,x)=>s+(x>>>j)+1+j,0);
    if (score<best[1]) best=[j,score];
  }
  return best;
}
let tested=0,classes=0,rounds=0;
for (const joint of [false,true]) {
  for (const n of [2,8,16,32,64]) {
    for (const b of [2,4,8,12,16,24]) {
      const z=R.profile(n,b,joint);
      assert.equal(z.counts[0],1);
      if (n===64 && b===16) {
        const expected=raw[joint?"joint":"index"];
        assert.equal(z.bits,22);assert.equal(z.position,32);
        assert.deepEqual(z.counts,expected.layers.slice(0,-1));
      }
      for (let t=1;t<n;t++) {
        const book=R.layer(n,b,t,joint);
        classes++;
        assert.ok(book.size>1);
        assert.equal(book.size,z.counts[t]);
        const alternatives=book.size-2**(R.bits(book.size)-1);
        for (const k of [0,823242,alternatives-1]) {
          const w=R.witness(book,k);
          assert.equal(w.ids[0]+2**(w.width-1),w.ids[1]);
          for (let m=0;m<2;m++) {
            const a=w.heads[m], ans=w.answers[m];
            assert.deepEqual(direct(a.concat(w.tail),b),[ans.k,ans.length]);
            assert.equal(book.rank(R.state(n,b,a,joint)),w.ids[m]);
          }
          assert.ok(w.answers[0].k!==w.answers[1].k || joint && w.answers[0].length!==w.answers[1].length);
          tested++;
        }
      }
    }
  }
}
for (const [n,b] of [[2,2],[3,2],[4,3]]) {
  const words=Array.from({length:n+1},(_,i)=>{
    let v=[[]];
    for (let j=0;j<i;j++) v=v.flatMap(a=>Array.from({length:2**b},(_,p)=>a.concat(p)));
    return v;
  });
  for (let t=0;t<n;t++) {
    for (const joint of [true,false]) {
      const book=R.layer(n,b,t,joint),answers=new Map(),ids=new Map();
      for (const x of words[t]) {
        const model=book.rank(R.state(n,b,x,joint));
        const truth=JSON.stringify(words[n-t].map(tail=>{
          const label=direct(x.concat(tail),b);return joint?label:label[0];
        }));
        if (ids.has(model)) assert.equal(ids.get(model),truth);
        if (answers.has(truth)) assert.equal(answers.get(truth),model);
        ids.set(model,truth);answers.set(truth,model);rounds++;
      }
      assert.equal(book.size,answers.size);
    }
  }
}
const preset=JSON.parse(fs.readFileSync("demo/rice/view.js","utf8").match(/const preset=(\[[\d,\s]+\]);/)[1]);
assert.deepEqual(direct(preset,16),[3,320]);
for (let t=0;t<=64;t++){
  const sample=R.run(preset,16,t);
  assert.equal(sample.result.length,320);
  assert.equal(sample.checkResult.k,3);
}
assert.equal(R.profile(2,2,true).bits,2);
assert.equal(R.profile(1,16,true).bits,0);
assert.equal(R.best([2,2],16).k,0);
assert.throws(()=>R.run([-1,0],16,1));
assert.throws(()=>R.run([300000,0],16,1));
console.log("Rice lab verified",{tested,classes,rounds,realSplits:65});
