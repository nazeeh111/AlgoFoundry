"use strict";
const fs=require("node:fs"),path=require("node:path"),vm=require("node:vm");
const assert=require("node:assert/strict");
const source=fs.readFileSync(path.join(__dirname,"index.html"),"utf8");
const el={};
for(const [,id] of source.matchAll(/ id="([^"]+)"/g)){
  assert(!el[id],"duplicate id "+id);
  const handlers={};
  el[id]={value:"0",addEventListener(k,v){handlers[k]=v;},
    fire(k,value){this.value=String(value);handlers[k]({target:this});},
    click(){if(!this.disabled)handlers.click();},
    tile(index){handlers.click({target:{closest(){return {dataset:{i:index}};}}});}
  };
}
el.dataset.textContent=source.match(/<script id="dataset" type="application\/json">([\s\S]*?)<\/script>/)[1];
const env=vm.createContext({document:{getElementById(k){assert(el[k],k);return el[k];}}});
const js=[...source.matchAll(/<script>([\s\S]*?)<\/script>/g)];
assert.equal(js.length,2);
for(const [i,part] of js.entries())vm.runInContext(part[1],env,{filename:"embedded-"+i+".js"});
const {data,trial}=vm.runInContext("({data,trial:()=>experiment})",env);
assert.equal(data.candidates.length,644);
assert.equal(Object.keys(data.edits).length,168);
const output=[];
function checkStep(index) {
  const {trace}=trial(),t=trace[index];
  assert.equal(el.meter.textContent,index+" / 16 calls");
  const shown=[el.ruled,el.open,el.correct].map(q=>Number(q.textContent));
  assert.deepEqual(shown,[-1,0,1].map(k=>t.status.filter(v=>v===k).length));
  assert.equal((el.grid.innerHTML.match(/<rect data-i=/g)||[]).length,644);
  assert.equal((el.log.innerHTML.match(/<tr>/g)||[]).length,index);
  assert(!/undefined|Infinity|NaN/.test(el.grid.innerHTML+el.reason.textContent+el.calculation.textContent));
  assert.equal(el.finish.disabled,index===trace.length-1);
  assert.equal(el.back.disabled,index===0);
}
for(let key=0;key<=9;key++) {
  for(let priority=0;priority<3;priority++) {
    el.sample.fire("change",key); el.priority.fire("change",priority);
    const {trace,order}=trial();
    assert(trace.length>1&&trace.length<=17);
    checkStep(0);
    for(let i=1;i<trace.length;i++){
      el.next.click();checkStep(i);
      el.back.click();checkStep(i-1);
      el.next.click();checkStep(i);
    }
    el.grid.tile(321);
    assert.equal(el.tile.textContent,"322 / 644");
    el.focusIndex.fire("input",643);
    assert.equal(el.tile.textContent,"644 / 644");
    el.next.click();checkStep(0);
    el.finish.click();checkStep(trace.length-1);
    el.reset.click();checkStep(0);
    output.push({key,priority,order,steps:trace.slice(1).map(({q,d,status})=>
      [q.id,d,status.map(v=>String(v+1)).join("")])});
  }
}
process.stdout.write(JSON.stringify({output,weights:data.weights,ids:data.candidates.map(x=>x[0])}));
