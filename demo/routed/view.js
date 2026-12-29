"use strict";
(()=>{
  const L=SignalLab,D=SignalDrawing;
  const get=id=>document.getElementById(id);
  const put=(id,x)=>{get(id).textContent=String(x);};
  const fitted=L.train(),pairs=L.comparisons();
  const palette=["#006d5d","#a54821","#2c5ba1"];
  let example=1,mode="restored",choice=L.blank(1),index,trial,misses;
  const labels={no_replay:"Final block only",restored:"One lesson restored",final:"Full replay",
    pooled:"From scratch",three:"Second checkpoint",two:"First checkpoint",dense:"All features"};
  const scenario=[
    "Each site adds its signed inputs. The decoder gets the three sums, with no information about how you routed them.",
    "Two sites predict the edge after 58 steps. The diagram shows each pulse’s signed contribution modulo 29. Only the final readings enter the score.",
    "Two sites predict the edge after 86 steps. Signs show centered residues modulo 43. The strongest reading can point to a different channel."
  ];
  const predictions=[
    "The training example",
    "Two sites, 58 steps",
    "Two sites, 86 steps"
  ];
  const caveats=[
    "This is the decisive example from the arithmetic course. A mark of magnitude 3 can shrink to a unit. Try leaving it out, then replaying it.",
    "Pulse A comes from step 58, B from step 29 and C from the start. All three can reach one channel. Removing the lesson makes that input fail. The second checkpoint also handles this family.",
    "The final decoder works even where every scaled distance test at modulus 43 can fail. The model without replay also passes this family. This example tests the decoder’s form."
  ];
  const routes=[];
  for(let j=0;j<3;j++){
    const box=document.createElement("div");
    box.className="knob";box.style.setProperty("--c",palette[j]);
    const title=document.createElement("b");
    const pick=document.createElement("div");
    pick.className="pick";
    const menu=document.createElement("select");
    menu.setAttribute("aria-label","Route signal "+"ABC"[j]+" to a channel");
    for(let i=0;i<3;i++){
      const option=document.createElement("option");
      option.value=String(i);option.textContent="To "+L.names[i];menu.appendChild(option);
    }
    const flip=document.createElement("button");
    flip.type="button";
    menu.addEventListener("change",e=>{choice.sites[j]=Number(e.target.value);draw();});
    flip.addEventListener("click",()=>{
      const values=example?[1,2,-1,-2]:[1,-1];
      choice.signs[j]=values[(values.indexOf(choice.signs[j])+1)%values.length];draw();
    });
    pick.appendChild(menu);pick.appendChild(flip);
    box.appendChild(title);box.appendChild(pick);get("routing").appendChild(box);
    routes.push({menu,flip,title});
  }
  function explain(){
    const t=trial;
    const selected=t.leaders.map(j=>L.names[j]);
    const name=L.names[t.truth];
    put("verdict",t.correct?"Correct · channel "+name+" contains A":"Failed · A is in channel "+name);
    get("verdict").parentNode.setAttribute("data-state",t.correct?"passed":"failed");
    put("winner",selected.length===1?"Channel "+selected[0]+" wins":"Tie · "+selected.join(" and "));
    const gap=t.scores[t.truth]-Math.max(...t.scores.filter((_,j)=>j!==t.truth));
    let why=gap===0?"A tie cannot identify A.":gap<0?"The correct channel trails by "+Math.abs(gap)+".":"The correct channel leads by "+gap+".";
    if(example!==2&&t.sites.every(s=>s===t.truth)&&[148,212].includes(t.signatures[t.truth])){
      const other=t.truth===0?1:0;
      why=`The marked reading scores ${D.num(t.scores[t.truth])}. Silence scores ${D.num(t.scores[other])}. ${gap>0?"The real signal wins.":gap<0?"Silence wins.":"There is no unique winner."}`;
    }
    put("cause",why);
    put("coverage",`${pairs.length-misses.length} of ${pairs.length} comparisons passed ↓`);
    put("census",`This step passes ${pairs.length-misses.length} of the ${pairs.length} possible winner and rival comparisons. ${misses.length?`A failing pair has signatures ${misses[0][0]} and ${misses[0][1]}. This checkpoint cannot be certified.`:"The current weights satisfy every required comparison."}`);
    put("check-title",predictions[example]);put("interpretation",caveats[example]);
  }
  function arithmetic(){
    const t=trial,s=L.source[example];
    get("math").innerHTML=t.signatures.map((x,j)=>{
      const on=L.bits(x).flatMap((v,b)=>v?[b]:[]);
      const terms=on.filter(i=>t.w[i]).map(i=>D.pm(t.w[i])).join(" ")||"0";
      return `<tr><th scope="row">${L.names[j]}</th><td>${D.num(t.values[j])}</td><td>${on.map(i=>L.terms[i]).join(", ")}</td><td>${terms}</td><td>${D.num(t.scores[j])}</td></tr>`;
    }).join("");
    get("integers").hidden=!t.simulation;
    if(!t.simulation)return;
    const a=t.simulation.read;
    get("exact").innerHTML=a.map(v=>`<div><b>Site ${v.site}</b>${v.values.map((x,k)=>`<code>${L.names[k]} &nbsp;${D.num(x)}</code>`).join("")}</div>`).join("");
    put("measured",`Compute ${a[0].factor} × site ${a[0].site} + ${a[1].factor} × site ${a[1].site} modulo ${s.p}. The center weights alternate between ${s.medium[0]} and ${s.medium[1]}. The left weight is ${s.medium[2]}. Values are exact integers.`.replace("-9","−9"));
  }
  function draw(){
    const cfg=L.source[example],stage=fitted[mode],history=stage.updates;
    const w=index===0?stage.entering:history[index-1][3];
    trial=L.run(example,choice.sites,choice.signs,w);
    misses=L.errors(w,pairs);
    get("diagram").innerHTML=D.chart(trial);
    put("scenario",scenario[example]);
    put("reference",cfg.n?"A is in "+L.names[trial.truth]+" · direct simulation checked":"A is in "+L.names[trial.truth]+" · signed sum checked");
    get("example").value=String(example);
    get("stage").value=mode;
    get("skip").setAttribute("aria-pressed",String(mode==="no_replay"));
    get("keep").setAttribute("aria-pressed",String(mode==="restored"));
    for(let i=0;i<3;i++){
      const {menu,flip,title}=routes[i];
      title.textContent="ABC"[i]+(cfg.n?" · step "+[cfg.n,cfg.p,0][i]:[" · mark"," · pulse"," · pulse"][i]);
      menu.value=String(choice.sites[i]);
      const amplitude=choice.signs[i]*(cfg.n?1:cfg.factors[i]);
      flip.textContent=D.pm(amplitude);
      flip.setAttribute("aria-label",`Signal ${"ABC"[i]} amplitude ${D.pm(amplitude)}. Change amplitude.`);
      flip.title="Cycle pulse amplitude";
    }
    put("protocol",`${labels[mode]} · ${stage.tasks} solvable ${stage.tasks===1?"task":"tasks"} · ${stage.comparisons} distinct comparisons.`);
    put("silence",D.num(w[0]));put("attempts",stage.tried);put("updates",index);
    put("trained","Retrained locally on 64 signed addition tasks · 42 ambiguous tasks rejected");
    put("training",`${labels[mode]}. The selected rule uses ${L.bits(stage.mask).reduce((s,b)=>s+b,0)} of eight membership tests. Move the slider to change the actual weights used above.`);
    const slider=get("step");
    slider.min="0";slider.max=String(history.length);slider.value=String(index);
    slider.setAttribute("aria-valuetext",`Update ${index} of ${history.length}`);
    put("number",index+" / "+history.length);
    get("prev").disabled=index===0;get("next").disabled=index===history.length;
    get("end").disabled=index===history.length;
    const old=index>1?history[index-2][3]:stage.entering;
    get("weights").innerHTML=w.map((v,i)=>{
      const active=(stage.mask>>i)&1;
      return `<div class="weight${active?(v===old[i]?"":" changed"):" off"}"><span>${L.terms[i]}</span><strong>${active?D.num(v):"—"}</strong></div>`;
    }).join("");
    if(index){
      const [gap,a,b]=history[index-1];
      put("failure",`Update ${index} responded to a comparison between signatures ${a} and ${b}. The required winner ${gap===0?"was tied.":"trailed by "+Math.abs(gap)+"."} Highlighted weights changed in that update.`);
    }else{
      put("failure","These are the starting weights for this fit. A dash marks a test excluded by the selected rule.");
    }
    explain();arithmetic();
  }
  function refit(key){
    mode=key;index=fitted[mode].updates.length;draw();
  }
  function restore(n){
    example=n;choice=L.blank(n);draw();
  }
  get("keep").addEventListener("click",()=>refit("restored"));
  get("skip").addEventListener("click",()=>refit("no_replay"));
  get("stage").addEventListener("change",e=>refit(e.target.value));
  get("example").addEventListener("change",e=>restore(Number(e.target.value)));
  get("restore").addEventListener("click",()=>restore(example));
  get("step").addEventListener("input",e=>{index=Number(e.target.value);draw();});
  get("prev").addEventListener("click",()=>{if(index>0){index--;draw();}});
  get("next").addEventListener("click",()=>{if(index<fitted[mode].updates.length){index++;draw();}});
  get("end").addEventListener("click",()=>refit(mode));
  get("shuffle").addEventListener("click",()=>{
    const current=choice.sites.reduce((v,x)=>3*v+x,0);
    const next=(current+7)%27;
    choice.sites=[Math.floor(next/9),Math.floor(next/3)%3,next%3];
    draw();
  });
  get("reset").addEventListener("click",()=>{example=1;choice=L.blank(1);refit("restored");});
  get("download").addEventListener("click",()=>{
    const result={mode,index,case:L.source[example],trial,updates:fitted[mode].updates.slice(0,index),
      failedComparisons:misses,integerEncoding:"Large site entries and direct signals are decimal strings."};
    const text=JSON.stringify(result,(_,v)=>typeof v==="bigint"?String(v):v,2)+"\n";
    const anchor=document.createElement("a");
    const url=URL.createObjectURL(new Blob([text],{type:"application/json"}));
    anchor.href=url;
    anchor.download=`signal-${example}-${mode}-${index}.json`;
    document.body.appendChild(anchor);anchor.click();anchor.remove();
    setTimeout(()=>URL.revokeObjectURL(url),1000);
  });
  refit(mode);
})();
