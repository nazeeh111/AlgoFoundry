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
        "The refit saves 30 training reads. Starting with the wide average costs more across all four families.":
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
    let offset=0;
    function teaching(){
      const trial=engine.teaching(Number(byId("take").value),byId("include").checked,offset);
      const n=trial.count-Number(trial.include);
      text("taken",trial.count);
      text("cost-half",number(trial.half));
      text("cost-wide",number(trial.wide));
      byId("row-half").classList.toggle("winner",trial.outcome==="half");
      byId("row-wide").classList.toggle("winner",trial.outcome==="wide");
      const tiles=byId("tiles");
      tiles.replaceChildren();
      for(let j=0;j<30;j++){
        const tile=document.createElement("span");
        const special=j===0&&trial.include;
        if(j<trial.count){
          tile.className=special?"special":"ordinary";
          tile.textContent=special?"+2":"+1";
        }
        tiles.append(tile);
      }
      const initial=trial.include?"One double contribution":"No double contribution";
      text("gains",initial+" and "+n+" single"+(n===1?"":"s")+
        ". Closed "+(trial.count+Number(trial.include))+" of 30 reads.");
      const different=trial.wide-trial.half;
      text("repair-status",trial.protectedChoice?"The half step wins by one read":
           trial.outcome==="tie"?"A tie leaves both choices possible":
           "The wide average still leads by "+number(-different)+(-different===1?" read":" reads"));
      const why=trial.protectedChoice?
        "Every optimal order now fits the original objective, for every proof library. Any 29 of the screened examples work with the special one.":
        trial.outcome==="tie"?
        (trial.include?"Add one more screened example to force the first move.":
                       "Thirty ordinary examples only tie. Include the two-read example to rule out the wide average."):
        (trial.include?"Move toward 30 to close the gap. A tie still permits the old mistake.":
                       "Each example closes one read. Even 30 of these cannot force the half step.");
      text("repair-why",why);
      const body=byId("trials");
      body.replaceChildren();
      for(const r of trial.rows){
        const row=document.createElement("tr");
        for(const v of [r.task,r.path,r.half,r.wide]){
          const cell=document.createElement("td");
          cell.textContent=v;
          row.append(cell);
        }
        body.append(row);
      }
      return trial;
    }
    byId("take").oninput=teaching;
    byId("include").onchange=teaching;
    byId("minimum").onclick=()=>{
      byId("take").value="30";
      byId("include").checked=true;
      teaching();
    };
    byId("swap").onclick=()=>{
      offset=(offset+31)%data.repair.eligible;
      teaching();
      byId("records").open=true;
    };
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
                        aperture:"reads on 216 equally weighted tasks of mass 256",
                        wave:"reads on 192 equally weighted tasks of mass 256",
                        fringe:"reads on 192 equally weighted tasks of mass 256"},
                    allTieBounds:data.certificates,repair:teaching(),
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
    render();game();teaching();
  } catch(e){
    byId("error").hidden=false;
    text("error","The experiment could not open its evidence. Reload the complete page to retry.");
    throw e;
  }
})();
