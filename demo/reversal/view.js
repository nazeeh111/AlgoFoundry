"use strict";
(function(){
  const byId=k=>document.getElementById(k);
  const text=(id,s)=>{byId(id).textContent=s;};
  const number=v=>v.toLocaleString("en-US");
  const label={2:"Half step",11:"Wide average",3:"Three-quarter step"};
  const main={0:"u",52:"l",51:"v"};
  let sample="history";
  try {
    const data=globalThis.reversalEvidence;
    const engine=globalThis.Reversal.make(data);
    const others=engine.ids.filter(k=>!(k in main));
    const inputs=new Map();
    for(const id of engine.ids){
      if(id in main){
        inputs.set(id,byId(main[id]));
      } else {
        const row=document.createElement("label");
        const input=document.createElement("input");
        input.type="checkbox";
        input.checked=true;
        input.id="rule-"+id;
        const equation=data.rules[id].map(([j,z],k)=>{
          const sign=z<0?"−":(k===0?"":"+");
          const factor=Math.abs(z)===1?"":Math.abs(z)+"·";
          return sign+factor+(j===12?"f(1)":"x"+j);
        }).join(" ")+" ≥ 0";
        const span=document.createElement("span");
        span.textContent=equation;
        row.append(input,span);
        byId("additional").append(row);
        inputs.set(id,input);
      }
    }
    const live=()=>[...inputs].filter(([i,el])=>el.checked).map(([i])=>i);
    function render(){
      const result=engine.evaluate(sample,live());
      const p=result.plan;
      const cut=(p.cut/1e7).toFixed(7);
      const low=label[p.low[0]],high=label[p.high[0]];
      text("sample",sample==="history"?
        "The original search chose which proposals to test.":
        "The same number of proposals was selected without using final prices.");
      text("count",(108+result.enabled.length)+" / 161");
      text("root-label",label[p.test]);
      text("left",low);
      text("right",high);
      text("low","≤ "+cut);
      text("high","> "+cut);
      text("tree-desc","Read the "+label[p.test].toLowerCase()+". If more evidence is needed, read the "+
          low.toLowerCase()+" at or below "+cut+" times the allowance, or the "+high.toLowerCase()+" above it.");
      text("tree-note","Values use the allowed excess noise as one unit. Stop immediately when a proof fires.");
      for(const k of ["history","balanced"]) byId(k).setAttribute("aria-pressed",String(sample===k));
      for(const [name,[before,after]] of Object.entries(result.readings)){
        const el=byId(name);
        el.querySelector(".before").textContent=number(before);
        el.querySelector("strong").textContent=number(after);
        const delta=after-before;
        const diff=el.querySelector(".diff");
        diff.className="diff "+(delta<0?"less":delta>0?"more":"");
        diff.textContent=delta===0?"Same cost":number(Math.abs(delta))+(delta<0?" fewer reads":" more reads");
        el.querySelector(".number").setAttribute("aria-label","Keep "+number(before)+", refit "+number(after));
      }
      const status=result.selected==="b"?
        "The refit saves 30 training reads. Starting with the wide average costs more in both new domains.":
        (sample==="balanced"?
         "On this sample the best order always starts at the half step. No choice among the 53 proofs changes the selected order.":
         "The order still starts at the half step. Activate both U and L to make it switch to the wide average.");
      text("conclusion",status);
    }
    for(const cb of inputs.values()) cb.addEventListener("change",render);
    function enable(ids,on){for(const k of ids) inputs.get(k).checked=on;render();}
    byId("none").onclick=()=>enable(engine.ids,false);
    byId("all").onclick=()=>enable(engine.ids,true);
    byId("extras-off").onclick=()=>enable(others,false);
    byId("extras-on").onclick=()=>enable(others,true);
    for(const k of ["history","balanced"]) byId(k).onclick=()=>{sample=k;render();};
    function game(){
      const risk=engine.risk(Number(byId("mix").value));
      const percent=(100*risk.m/106).toFixed(2)+"%";
      text("percent",percent);
      byId("mix").setAttribute("aria-valuetext",risk.m+" out of 106, or "+percent);
      text("regret",risk.regret.toFixed(2));
      text("adversary",risk.m===3?
        "At 3 in 106 the two hardest cases tie. The exact worst regret is 1,545 / 53.":
        risk.m<3?"The most expensive library includes both U and L.":"The most expensive library omits both U and L.");
    }
    byId("mix").oninput=game;
    byId("solve").onclick=()=>{byId("mix").value="3";game();};
    byId("save").onclick=()=>{
      const record=engine.evaluate(sample,live());
      const bundle={...record,units:{training:"reads",heat:"reads on 216 equally weighted tasks of mass 256",
                        aperture:"reads on 216 equally weighted tasks of mass 256"},
                    columns:["keep","refit"],commitment:engine.risk(Number(byId("mix").value))};
      const blob=new Blob([JSON.stringify(bundle,null,2)+"\n"],{type:"application/json"});
      const link=document.createElement("a");
      link.href=URL.createObjectURL(blob);
      link.download="order-comparison.json";
      document.body.append(link);
      link.click();
      link.remove();
      setTimeout(()=>URL.revokeObjectURL(link.href),1500);
    };
    render();game();
  } catch(e){
    byId("error").hidden=false;
    text("error","The experiment could not open its evidence. Reload the complete page to retry.");
    throw e;
  }
})();
