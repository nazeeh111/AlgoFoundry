"use strict";
const fs=require("node:fs");
const assert=require("node:assert/strict");
const {audit,locate,input,percent}=require("../demo/width/contrast.js");
require("../demo/width/record.js");
assert.equal(WidthRecord,fs.readFileSync("results/staircase.json","utf8"));
const report=audit(WidthRecord);
const truth=JSON.parse(fs.readFileSync("results/staircase-verified.json","utf8")
  .replace(/(-?\d+)(?=[,\]}])/g,'"$1"'));
const str=x=>JSON.parse(JSON.stringify(x,(k,v)=>typeof v==="number"||typeof v==="bigint"?String(v):v));
assert.deepEqual(str(report),truth);
assert.deepEqual(report.stops.map(r=>r.depth),[102,105,106,108,109,110,111,116,118,119,121]);
for(const row of report.stops){
  assert.equal(locate(report,row.units).depth,row.depth);
  assert.equal(input(row.allowance+"%"),row.units);
  assert.equal(input(percent(row.units)),row.units);
  if(row.depth===121)continue;
  const [low,high]=report.levels[row.depth-101].bounds;
  assert.equal(locate(report,high).depth,row.depth);
  assert.equal(locate(report,low).depth,null);
  assert.equal(locate(report,high-1n).depth,null);
  assert(locate(report,low-1n).depth>row.depth);
}
for(const bad of ["","NaN","-1","1.000001",".9999999","0.99959","01","0","1e999999999",
  "0.999999999999999999999","0.9999foo"]) assert.equal(input(bad),null);
for(const [s,v] of [["1.00%",102],["0.9996",121],["0.9999510181265",118],["0.99995101812642055714",121]]){
  assert.equal(locate(report,input(s)).depth,v);
}
assert.throws(()=>locate(report,10n**20n+1n));
assert.throws(()=>locate(report,0n));
const alter=(key,fn)=>WidthRecord.replace(new RegExp('"'+key+'":(\\[.*?\\]|-?\\d+)'),(s,v)=>'"'+key+'":'+fn(v));
for(const bad of [alter("width",()=>"281474976713250"),alter("precision",()=>"4"),
                   alter("real",()=>'["0/1","0/1"]'),alter("medians",v=>v.replace(/\d+/,"90")),
                   alter("second",v=>v.replace(/-?\d+/,"0")),alter("later",()=>'[0,0]')]){
  assert.notEqual(bad,WidthRecord);
  assert.throws(()=>audit(bad));
}
console.log("All prices match the independent reader. 11 possible minimum depths, 40 boundary tests, 6 modified proofs rejected");
