/* Run the bundled application in a small DOM fixture. No browser is launched. */
"use strict";
const fs=require("node:fs"),path=require("node:path"),vm=require("node:vm");
const assert=require("node:assert/strict");
const source=fs.readFileSync(path.join(__dirname,"index.html"),"utf8");
const el={};
for(const [,id] of source.matchAll(/ id="([^"]+)"/g)){
  assert(!el[id],"duplicate id "+id);
  const handlers={};
  el[id]={
    addEventListener(k,f){handlers[k]=f;},
    fire(k,v){if(v!==undefined)this.value=String(v);handlers[k]({target:this});},
    focus(){this.focused=true;},
    click(){if(!this.disabled&&!this.hidden)this.fire("click");}
  };
}
el.instrument.textContent=source.match(/<script type="application\/json" id="instrument">([\s\S]*?)<\/script>/)[1];
const env=vm.createContext({document:{getElementById(k){assert(el[k],k);return el[k];}}});
const js=[...source.matchAll(/<script>([\s\S]*?)<\/script>/g)];
assert.equal(js.length,2);
for(const [i,part] of js.entries())vm.runInContext(part[1],env,{filename:"embedded-"+i+".js"});
const {lab,state}=vm.runInContext("({lab,state:()=>trace.at(-1).state})",env);
assert.equal(lab.histories.length,2812);
assert.equal(lab.labels.size,2752);
assert.equal(lab.examples.size,69);
const results={};
const begin=k=>el.policy.fire("change",k);
function visual() {
  for(const field of ["instrumentView","dots"]){
    const markup=el[field].innerHTML;
    assert(markup.includes('role="img"')&&markup.includes("aria-labelledby="));
    assert(markup.includes("<title")&&markup.includes("<desc"));
    assert(!/NaN|undefined|Infinity/.test(markup));
  }
  assert.equal((el.dots.innerHTML.match(/<circle /g)||[]).length,75);
  assert.equal((el.terms.innerHTML.match(/<tr>/g)||[]).length,6);
}
for(const mode of ["trained","frequency","simple"]) {
  const reached=new Map([[lab.full,[]]]);
  const steps=[];
  let branches=0;
  for(const [key,replies] of reached) {
    begin(mode);
    for(const d of replies){el.reply.fire("change",d); el.advance.click();}
    assert.equal(state(),key);
    const {failed,w,correct}=lab.inspect(mode,key);
    assert.equal(el.accuracy.value,correct);
    assert.equal(el.checked.hidden,!!failed.length);
    assert.equal(el.asking.hidden,!failed.length);
    steps.push([key.toString(16),w,correct,failed]);
    visual();
    if(!failed.length)continue;
    assert.equal((el.reply.innerHTML.match(/<option /g)||[]).length,failed.length);
    for(const d of failed){
      const after=lab.advance(mode,key,d);
      assert(replies.length<6);
      if(!reached.has(after))reached.set(after,[...replies,d]);
      el.reply.fire("change",d);
      const projected=lab.example(d).readings;
      assert.equal(el.markedLabel.textContent,lab.symbol(projected[0]));
      assert.equal(el.otherLabel.textContent,lab.symbol(projected[1]));
      assert.equal(el.count.innerHTML,lab.count(key)+" <span>→ "+lab.count(after)+"</span>");
      el.advance.click();
      assert.equal(state(),after);
      el.back.click();
      assert.equal(state(),key);
      assert.equal(el.reply.value,String(d));
      branches++;
    }
  }
  assert.equal(reached.size,Object.keys(lab.source.policies[mode]).length);
  begin(mode);
  const widths=[];
  for(let j=1;j<=7;j++){
    widths.push(lab.count(state()));
    if(!el.checked.hidden)break;
    el.advance.click();
  }
  assert.deepEqual(widths,mode==="frequency"?[75,19,8,1]:[75,19,13,9,4,2,1]);
  el.reset.click();
  assert.equal(state(),lab.full);
  el.finish.click();
  assert(el.advance.focused&&!el.checked.hidden);
  el.history.fire("input",2812);
  el.advance.click();
  assert.equal(el.history.value,"1");
  results[mode]={steps,branches,widths};
}
for(let j=0;j<lab.histories.length;j++){
  el.history.fire("input",j+1);
  const obs=lab.histories[j];
  assert.equal(el.markedLabel.textContent,lab.symbol(obs.readings[obs.marked]));
  assert(el.explain.textContent.includes("2,752"));
  visual();
}
if(process.argv.includes("--json"))console.log(JSON.stringify(results));
else for(const [tag,row] of Object.entries(results))console.log(tag,row.steps.length,"states",row.branches,"reply choices");
