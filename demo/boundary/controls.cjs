/* Exercise the handlers and accounting on real inputs. Layout needs separate inspection. */
"use strict";
const assert=require("node:assert/strict"),fs=require("node:fs"),path=require("node:path");
const html=fs.readFileSync(path.join(__dirname,"index.html"),"utf8");
const ui={},get=id=>ui[id];
let blob,revoked=false,clock=null;
function element(){
  const events={};
  return {attributes:{},children:[],
    addEventListener(k,f){events[k]=f;},setAttribute(k,v){this.attributes[k]=v;},
    appendChild(el){this.children.push(el);},replaceChildren(){this.children=[];},
    click(){if(!this.disabled&&events.click)this.fire("click");},
    fire(k,value){if(value!==undefined)this.value=String(value);events[k]({target:this});},
    remove(){}};
}
for(const [,id] of html.matchAll(/ id="([^"]+)"/g)){
  assert.ok(!ui[id]);ui[id]=element();
}
global.document={body:element(),getElementById:get,createElement:element};
global.setInterval=callback=>{assert.equal(clock,null);clock=callback;return 123;};
global.clearInterval=id=>{assert.equal(id,123);clock=null;};
global.setTimeout=callback=>callback();
global.URL={createObjectURL:b=>{blob=b;return "offline-test";},revokeObjectURL:()=>{revoked=true;}};
for(const file of ["weights","engine","chart","twins","view"])require("./"+file+".js");
const label=id=>get(id).textContent;
const measure=()=>Number(get("measure").value);
const step=()=>Number(get("cursor").value);
assert.equal(measure(),7);
assert.equal(step(),7);
assert.equal(label("sites"),"Read sites 18 and 20");
assert.equal(label("winner"),"Channel A wins");
assert.equal(label("formula"),"Take 4 × (site 20 − site 18), mod 13.");
assert.ok(get("values-body").innerHTML.includes("−1"));
get("play").click();clock();clock();assert.equal(step(),9);
get("play").click();assert.equal(clock,null);
get("cursor").fire("input",19);
get("play").click();clock();
assert.equal(step(),20);assert.equal(clock,null);
get("play").click();assert.equal(step(),0);clock();
get("cursor").fire("input",3);assert.equal(step(),3);assert.equal(clock,null);
get("initial").click();
assert.equal(label("training"),"0 updates");assert.equal(measure(),19);
assert.equal(label("sites"),"Read sites 5, 7, 18, 20");
get("measure").fire("change",7);
assert.equal(measure(),7);assert.equal(get("undo").disabled,false);
get("fresh").click();assert.equal(label("sample"),"Input 05");assert.equal(measure(),7);
get("undo").click();assert.equal(measure(),19);assert.equal(get("undo").disabled,true);
let changed=0,checked=0;
for(const n of Boundary.sizes){
  get("horizon").fire("change",n);
  assert.equal(get("measure").children.length,n);
  const rows=Boundary.coefficients(n);
  for(const stage of ["initial","counts","paths","final"]){
    get(stage).click();
    const trial=Boundary.experiment(n,5,stage);
    const accessed=[];
    const hidden=new Proxy(rows,{get(target,k){
      if(typeof k==="string"&&/^\d+$/.test(k))accessed.push(Number(k));
      return target[k];
    }});
    const x=Boundary.design(hidden,stage);
    assert.deepEqual(accessed,[n,x.opened]);
    assert.equal(measure(),x.opened);assert.equal(get(stage).attributes["aria-pressed"],"true");
    assert.deepEqual(trial.program,x.program);
    assert.equal(trial.paid.length,stage==="initial"?trial.first.reads:2);
    assert.equal(get("winner").textContent,"Channel "+Boundary.names[trial.winner]+" wins");
    assert.ok(!/NaN|undefined/.test(get("chart").innerHTML+get("scores").innerHTML));
    const reads=[];
    const obs=Boundary.execute(x.program,i=>{reads.push(i);return trial.grid[0][i];});
    assert.deepEqual(reads,trial.paid);assert.deepEqual(obs.scores,trial.scores);
    checked++;
  }
  for(const j of [0,n-1,1,Math.floor(n/2)]){
    get("measure").fire("change",j);
    assert.equal(measure(),j);assert.equal(step(),j);
    assert.ok(label("choice").startsWith("You chose step "+j+"."));
    get("undo").click();assert.equal(get("undo").disabled,true);
    changed++;
  }
  for(const j of [0,1,n-1,n]){
    get("cursor").fire("input",j);
    assert.ok(get("chart").innerHTML.includes("Step "+j+" of "+n+"."));
  }
}
const twin=BoundaryTwins.comparison();
assert.deepEqual(twin.map(x=>x.choice),[7,7,7]);
assert.deepEqual(twin.map(x=>x.best),[2,1,1]);
for(const [time,costs] of [[7,[2,2,4]],[18,[4,4,4]],[19,[4,1,1]]]){
  get("at"+time).click();
  assert.equal(get("at"+time).attributes["aria-pressed"],"true");
  assert.deepEqual(twin.map(x=>x.answers[time].reads),costs);
  assert.equal((get("price-body").innerHTML.match(/<tr>/g)||[]).length,3);
}
assert.deepEqual(twin[0].answers[7],twin[1].answers[7]);
assert.deepEqual(twin[1].answers[19].taps,[[20,10]]);
for(let k=18;k<=36;k++){
  get("budget").fire("input",k);
  const result=BoundaryTwins.mix(k,twin);
  assert.equal(result.law.reduce((x,y)=>x+y),72);
  assert.equal(result.gap,6*k);
  assert.equal(result.bills[2]-72,result.gap);
  assert.equal(result.bills[0],288-2*result.law[0]);
  assert.equal(label("budget-label"),(k/12).toFixed(2));
  assert.ok(label("expect").includes((result.bills[0]/72).toFixed(2)));
}
assert.deepEqual(BoundaryTwins.mix(24,twin).law,[48,0,24]);
get("play").click();get("reset").click();
assert.equal(get("budget").value,"24");assert.equal(clock,null);
assert.equal(get("at7").attributes["aria-pressed"],"true");
get("save").click();
blob.text().then(data=>{
  const value=JSON.parse(data);
  assert.equal(revoked,true);
  assert.equal(value.n,20);assert.equal(value.seed,4);
  assert.equal(value.modelSHA256,BoundaryWeights.source);
  assert.equal(value.stage,"final");assert.equal(value.override,null);
  assert.deepEqual(value.paid,[18,20]);assert.deepEqual(value.scores,[4,2,0]);
  assert.deepEqual(value.initial[20],["860809","-7278275","57492686"]);
  assert.deepEqual(value.edge[7],["0","2","0"]);
  assert.deepEqual(value.edge[20],["-1","0","0"]);
  console.log("Verified",checked,"policy choices and access traces,",changed,"manual changes, playback, reset and download");
});
