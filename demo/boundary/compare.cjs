/* Exact cross-language fixtures printed to a pipe, never persisted. */
"use strict";
const assert=require("node:assert/strict");
require("./weights.js");
require("./engine.js");
function report(s,override){
  const {n,seed,stage,opened,suggestion,first,program,paid,grid,sum,residues,scores,winner}=s;
  assert.deepEqual(program.taps.map(x=>x[0]),paid);
  const item={n,seed,stage,override,opened,suggestion,first,program,initial:grid[0],edge:grid.map(r=>r[0]),sum,residues,scores,winner};
  console.log(JSON.stringify(item,(_,v)=>typeof v==="bigint"?String(v):v));
}
for(const n of Boundary.sizes){
  for(const seed of [1,4,8,37,999998,1000000])
    for(const stage of ["initial","counts","paths","final"])
      report(Boundary.experiment(n,seed,stage),null);
  for(let t=0;t<n;t++)report(Boundary.experiment(n,4,"final",t),t);
}
