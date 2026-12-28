/* Exercise the event handlers on a minimal document fixture. This is not a rendering test. */
const assert=require("node:assert/strict");
const fs=require("node:fs"), path=require("node:path");
const elements={};
let downloaded=null;
const html=fs.readFileSync(path.join(__dirname,"index.html"),"utf8");
function element(){
  const h={};
  return {children:[],style:{},options:[{},{},{},{}],attributes:{},
    setAttribute(k,v){this.attributes[k]=v;},
    appendChild(e){this.children.push(e);},
    addEventListener(k,f){h[k]=f;},remove(){},
    fire(k){h[k]({target:this});},
    click(){if(!this.disabled&&h.click)this.fire("click");}};
}
for(const m of html.matchAll(/\bid="([^"]+)"/g)){
  assert.ok(!elements[m[1]]);elements[m[1]]=element();
}
global.document={getElementById:k=>elements[k],createElement:element,body:element()};
global.URL={createObjectURL:b=>{downloaded=b;return "test";},revokeObjectURL:()=>{}};
require("./examples.js");
global.SensorEngine=require("./engine.js");
global.SensorGraph=require("./graph.js");
require("./view.js");
const get=k=>elements[k];
const buttons=get("options").children;
assert.equal(buttons.length,6);
const current=()=>buttons.findIndex(e=>e.attributes["aria-pressed"]==="true");
const setcase=i=>{get("case").value=i;get("case").fire("change");};
assert.equal(current(),2);
assert.ok(get("caption").textContent.includes("cancel"));
assert.equal(get("entries").textContent,"17,179,802,769");
get("learned").click();
assert.equal(current(),5);
assert.equal(get("entries").textContent,"8,589,934,592");
get("normalized").click();
assert.equal(current(),5);
get("field").click();
buttons[5].click();
assert.equal(current(),5);
assert.ok(get("record").textContent.endsWith("edits #2"));
get("next").click();
const prev=current();
buttons[(prev+1)%6].click();
assert.ok(get("record").textContent.endsWith("edits #2, #3"));
get("prev").click();
assert.equal(current(),5);
buttons[2].click();
assert.equal(get("undo").disabled,true);
buttons[5].click();
assert.equal(get("reuse").hidden,false);
assert.equal(get("entries").textContent,"17,179,802,769");
get("reuse").click();
assert.equal(get("entries").textContent,"8,589,934,592");
assert.ok(get("guide").textContent.includes("repaired probes 2 and 6"));
for(let i=0;i<4;i++)get("next").click();
assert.equal(current(),5);
get("undo").click();
assert.equal(get("entries").textContent,"17,179,802,769");
let visits=0;
for(let i=0;i<4;i++)for(const mode of ["field","learned","normalized"]){
  setcase(i);get(mode).click();
  const e=global.SensorEngine.build(global.SensorExamples.cases[i],global.SensorExamples);
  const r=e.search(mode);
  assert.equal(get("entries").textContent,r.entries.toLocaleString("en-US"));
  get("prev").click();assert.ok(get("prev").disabled);
  for(let j=0;j<r.steps.length;j++){
    const step=r.steps[j];
    assert.equal(get("progress").textContent,"Probe "+(j+1)+" of "+r.steps.length);
    assert.equal(get("next").disabled,j===r.steps.length-1);
    assert.ok(!get("log").innerHTML.includes("undefined"));
    assert.ok(!get("chart").innerHTML.includes("NaN"));
    if(step.options){
      assert.equal(current(),global.SensorEngine.C.indexOf(step.sensor));
      for(let b=0;b<buttons.length;b++){
        buttons[b].click();
        assert.equal(current(),b);
        const edited=e.search(mode,{index:j,v:global.SensorEngine.C[b]});
        assert.equal(get("entries").textContent,edited.entries.toLocaleString("en-US"));
        get("undo").click();
        visits++;
      }
    }
    get("next").click();
  }
}
get("reset").click();get("download").click();
downloaded.text().then(s=>{
  const t=JSON.parse(s);
  assert.equal(t.probes.length,7);assert.equal(t.entries,"17179802769");
  assert.equal(t.probes[1].sensor,7);
  console.log("all sensor controls",visits,"overrides, including edited paths, reset and JSON");
});
