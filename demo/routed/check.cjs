/* Run the three scripts from the actual offline document in a minimal document fixture. */
"use strict";
const assert=require("node:assert/strict"),fs=require("node:fs");
const path=require("node:path"),vm=require("node:vm");
const html=fs.readFileSync(path.join(__dirname,"index.html"),"utf8");
const elements={};
let downloaded=null,revoked=false;
function element(){
  const events={};
  return {attributes:{},style:{setProperty(k,v){this[k]=v;}},children:[],
    appendChild(e){this.children.push(e);e.parentNode=this;},
    setAttribute(k,v){this.attributes[k]=v;},remove(){},
    addEventListener(k,f){events[k]=f;},
    fire(k,v){if(v!==undefined)this.value=String(v);events[k]({target:this});},
    click(){if(!this.disabled&&events.click)this.fire("click");}};
}
for(const [,key] of html.matchAll(/ id="([^"]+)"/g)){
  assert.ok(!elements[key]);elements[key]=element();elements[key].parentNode=element();
}
const get=k=>elements[k],label=k=>get(k).textContent;
global.document={getElementById:get,createElement:element,body:element()};
global.URL={createObjectURL:b=>{downloaded=b;return "local";},revokeObjectURL:()=>{revoked=true;}};
global.setTimeout=callback=>callback();
const scripts=[...html.matchAll(/<script>([\s\S]*?)<\/script>/g)];
assert.equal(scripts.length,3);
for(const [i,match] of scripts.entries())vm.runInThisContext(match[1],{filename:"lab-"+i+".js"});
const L=SignalLab,fits=L.train(),pairs=L.comparisons();
const choose=(k,v)=>get(k).fire("change",v);
const controls=get("routing").children.map(d=>d.children[1].children);
assert.equal(controls.length,3);
assert.equal(label("winner"),"Channel II wins");
assert.equal(label("silence"),"−6");
assert.equal(label("updates"),"44");
assert.equal(get("stage").value,"restored");
assert.ok(label("coverage").startsWith("752 of 752"));
assert.ok(get("exact").innerHTML.includes("Site 56"));
get("skip").click();
assert.equal(label("silence"),"−4");
assert.equal(label("updates"),"28");
assert.equal(label("winner"),"Tie · I and III");
assert.ok(label("coverage").startsWith("748 of 752"));
get("keep").click();
choose("example",0);
assert.equal(get("integers").hidden,true);
assert.equal(label("winner"),"Channel II wins");
get("skip").click();assert.equal(label("winner"),"Tie · I and III");
get("keep").click();
choose("example",2);
assert.equal(label("winner"),"Channel I wins");
assert.equal(get("integers").hidden,false);
assert.ok(get("exact").innerHTML.includes("Site 84"));
const modes=Object.keys(fits);
const trace=[];
for(let example=0;example<3;example++){
  choose("example",example);
  for(const key of modes){
    choose("stage",key);
    const n=fits[key].updates.length;
    assert.equal(label("updates"),String(n));
    assert.equal(get("end").disabled,true);
    get("prev").click();assert.equal(label("updates"),String(n-1));
    get("next").click();assert.equal(label("updates"),String(n));
    get("step").fire("input",0);assert.equal(get("prev").disabled,true);
    get("end").click();assert.equal(label("updates"),String(n));
    const x=L.blank(example);
    const y=L.run(example,x.sites,x.signs,fits[key].w);
    assert.equal(get("verdict").parentNode.attributes["data-state"],y.correct?"passed":"failed");
    assert.ok(!/NaN|undefined/.test(get("diagram").innerHTML+get("math").innerHTML));
    trace.push(y);
  }
  get("keep").click();
  for(let i=0;i<3;i++){
    const [route,flip]=controls[i];
    const initial=flip.textContent;
    for(let j=0;j<(example?4:2);j++)flip.click();
    assert.equal(flip.textContent,initial);
    for(let j=0;j<3;j++){
      route.fire("change",j);
      assert.equal(route.value,String(j));
      assert.equal(get("verdict").parentNode.attributes["data-state"],"passed");
    }
  }
  const seen=new Set();
  for(let j=0;j<27;j++){
    get("shuffle").click();
    seen.add(controls.map(([el])=>el.value).join(""));
  }
  assert.equal(seen.size,27);
  get("restore").click();
  assert.deepEqual(controls.map(([el])=>Number(el.value)),L.source[example].sites);
}
get("reset").click();
assert.equal(get("example").value,"1");
get("download").click();
downloaded.text().then(text=>{
  assert.ok(revoked);
  const res=JSON.parse(text);
  assert.deepEqual(res.trial.signatures,[65,212,65]);
  assert.deepEqual(res.trial.scores,[-6,-5,-6]);
  assert.equal(res.trial.simulation.signals.length,59);
  assert.equal(res.updates.length,44);
  assert.equal(res.failedComparisons.length,0);
  const details={fits,pairs,trace,restored:res};
  process.stdout.write(JSON.stringify(details,(_,v)=>typeof v==="bigint"?String(v):v));
});
