"use strict";
const assert=require("node:assert/strict"),fs=require("node:fs"),crypto=require("node:crypto");
require("../demo/reversal/evidence.js");
const data=global.reversalEvidence;
const {ids,evaluate,risk}=require("../demo/reversal/engine.js").make(data);
const read=name=>JSON.parse(fs.readFileSync("results/"+name+".json"));
const score=read("proof-change/fit");
const families={heat:read("proof-change/heat"),aperture:read("proof-change/aperture")};
assert.equal(data.map_sha256,crypto.createHash("sha256").update(fs.readFileSync("results/program-map.json")).digest("hex"));
const cases={original:[],single:[0],pairs:ids.filter(i=>i!==0),both:ids};
for(const [source,label] of [["history","stage-5"],["balanced","balanced"]]){
  for(const [menu,set] of Object.entries(cases)){
    const value=evaluate(source,set);
    const r=score[label][menu];
    assert.deepEqual(value.plan,r.fit.adaptive);
    assert.deepEqual(value.readings.training,[r.cross[label+"/original"],r.fit.reads[1]]);
    for(const [family,record] of Object.entries(families)){
      const row=record.scaled[menu];
      assert.deepEqual(value.readings[family],[row[label+"/original"],row[label+"/"+menu]]);
    }
  }
  for(let b=0;b<8;b++){
    const chosen=[0,51,52].filter((id,i)=>b>>i&1);
    const v=evaluate(source,chosen);
    const book=source==="history";
    assert.equal(v.plan.test,book&&(b&5)===5?11:2);
    const q=(b&2)?2:(b&1);
    assert.equal(v.readings.training[1],(book?4666:4441)-q-(book&&(b&5)===5?30:0));
    for(const id of ids.filter(k=>![0,51,52].includes(k))){
      const u=evaluate(source,chosen.concat(id));
      assert.equal(u.selected,v.selected);
      assert.deepEqual(u.readings.training,v.readings.training);
      for(const family of Object.keys(families)){
        assert.ok(u.readings[family][1]<=v.readings[family][1]);
      }
    }
  }
}
for(let i=0;i<=106;i++){
  const r=risk(i);
  assert.equal(r.numerator,Math.max(i*1030,(106-i)*30));
  assert.equal(r.numerator===3090,i===3);
}
assert.throws(()=>evaluate("history",[1000]),/Unknown proof/);
assert.throws(()=>risk(-1),/Invalid mixture/);
console.log("Verified both schedules, the field bills, all critical combinations, 800 single additions and 107 mixtures.");
