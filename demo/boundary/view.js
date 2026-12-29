"use strict";
(() => {
  const get=id=>document.getElementById(id);
  const put=(id,text)=>{get(id).textContent=String(text);};
  const stages=["initial","counts","paths","final"];
  const vector=BoundaryChart.display;
  let n=20,seed=4,stage="final",override=null,time,trial,timer=null;
  function options(id,list){
    const menu=get(id);
    menu.replaceChildren();
    for(const v of list){
      const el=document.createElement("option");
      el.value=String(v);
      el.textContent=id==="horizon"?v+" steps":"Step "+v;
      menu.appendChild(el);
    }
  }
  function seek(step){
    time=step;
    get("cursor").value=String(time);
    get("cursor").setAttribute("aria-valuetext","Step "+time+" of "+n);
    put("step",time+" / "+n);
    get("chart").innerHTML=BoundaryChart.chart(trial,time);
    if(time===n)stop();
  }
  function playing(on){
    const verb=on?"Pause":time===n?"Replay":"Play";
    put("play",verb);
    get("play").setAttribute("aria-label",verb+" simulation");
  }
  function stop(){
    if(timer!==null)clearInterval(timer);
    timer=null;
    playing(false);
  }
  function expression(s){
    const {p,taps}=s.program;
    if(taps.length===2&&taps[0][1]+taps[1][1]===p){
      const [[i],[j,u]]=taps;
      return `Take ${u} × (site ${j} − site ${i}), mod ${p}.`;
    }
    return "Use weights "+taps.map(a=>a[1]).join(", ")+" in order, mod "+p+".";
  }
  function detail(s){
    const {p,u,t,taps}=s.program;
    const line=(label,z)=>"<tr><th scope=\"row\">"+label+"</th>"+
      z.map(v=>"<td>"+String(v).replace("-","−")+"</td>").join("")+"</tr>";
    const rows=taps.map(([i,a])=>line("Site "+i+" × "+a,s.grid[0][i].map(v=>v*BigInt(a))));
    rows.push(line("Sum",s.sum),line("Remainder mod "+p,s.residues),
              line("Distance",s.scores),line("Direct edge at step "+n,s.grid[n][0]));
    get("values-body").innerHTML=rows.join("");
    put("steps","Multiply the initial vectors by their weights and add by channel. "+
      "A remainder of "+(p-1)+" is only 1 away from "+p+". The largest distance wins. "+
      "The last row comes from a separate simulation.");
    if(t<0){
      put("reason",`This calibration did not shorten the program. The fallback uses the exact final coefficients reduced modulo ${p}. Only the final active channel has a nonzero remainder. Try another step to find a shorter program.`);
      return;
    }
    const margin=Math.min(...[1,2].map(k=>Math.min((k*u)%p,p-(k*u)%p)));
    put("reason",`Multiply the final coefficients by ${u} and add the coefficients for step ${t}. Reducing each weight modulo ${p} leaves just ${s.paid.length} sites. The amplified final pulse is at least ${margin} away from a multiple of ${p}. The earlier pulse can change its lead by at most 2, so the winner survives.`);
  }
  function draw(resetTime=true){
    stop();
    const s=Boundary.experiment(n,seed,stage,override);
    trial=s;
    const {first,program,paid,opened,suggestion,scores,winner}=s;
    for(const key of stages)get(key).setAttribute("aria-pressed",String(key===stage));
    get("horizon").value=String(n);
    get("cursor").max=String(n);
    get("measure").value=String(opened);
    get("undo").disabled=override===null;
    put("sample","Input "+String(seed).padStart(2,"0"));
    put("training",stages.indexOf(stage)*120+" updates");
    put("choice",(override===null?"The policy chose step "+suggestion+". ":"You chose step "+opened+". The policy chose "+suggestion+". ")+
      (program.t<0?"The original program stays.":`The compiler cuts ${first.reads} site reads to ${program.reads}.`));
    put("cost",`${paid.length} of ${n+1} initial sites used`);
    put("sites","Read sites "+(paid.length===2?paid.join(" and "):paid.join(", ")));
    put("formula",expression(s));
    put("score-label","Distance to a multiple of "+program.p);
    get("scores").innerHTML=scores.map((value,c)=>
      `<div class="score"><span>${Boundary.names[c]}</span><span class="track" aria-hidden="true"><span style="width:${(100*value/Math.floor(program.p/2)).toFixed(3)}%"></span></span><span>${value}</span></div>`).join("");
    put("winner","Channel "+Boundary.names[winner]+" wins");
    put("truth",`Matches step ${n} of the simulation ${vector(s.grid[n][0])}`);
    detail(s);
    seek(resetTime?opened:time);
    playing(false);
  }
  function choose(horizon){
    n=horizon;
    override=null;
    options("measure",Array.from({length:n},(_,i)=>i));
    draw();
  }
  function save(){
    const record={
      modelSHA256:BoundaryWeights.source,weights:BoundaryWeights[stage],
      stage,seed,n,override,displayStep:time,channels:Boundary.names,
      integerEncoding:"Exact vector entries and sums are decimal strings.",
      first:trial.first,opened:trial.opened,suggestion:trial.suggestion,
      program:trial.program,paid:trial.paid,initial:trial.grid[0],
      sum:trial.sum,residues:trial.residues,scores:trial.scores,
      winner:Boundary.names[trial.winner],edge:trial.grid.map(row=>row[0])
    };
    const data=JSON.stringify(record,(_,x)=>typeof x==="bigint"?String(x):x,2)+"\n";
    const a=document.createElement("a");
    const url=URL.createObjectURL(new Blob([data],{type:"application/json"}));
    a.href=url;
    a.download=`boundary-${n}-${seed}-${stage}-${trial.opened}.json`;
    document.body.appendChild(a);
    a.click();
    a.remove();
    setTimeout(()=>URL.revokeObjectURL(url),1000);
  }
  const twins=BoundaryTwins.comparison();
  function compare(t){
    for(const k of [7,18,19])get("at"+k).setAttribute("aria-pressed",String(k===t));
    put("twin-policy",twins[0].choice===t?"The final policy’s choice":"Your alternative to step 7");
    get("price-body").innerHTML=twins.map(instrument=>{
      const a=instrument.answers[t],gap=a.reads-instrument.best;
      return `<tr><th scope="row">${instrument.label}</th><td>${a.taps.map(z=>z[0]).join(", ")}</td><td>${a.reads}</td><td>${instrument.best}</td><td class="${gap?"gap":"exact"}">${gap}</td></tr>`;
    }).join("");
    put("surprise",{
      7:"The first two instruments give the model identical information. The same two-site program is optimal on only one of them.",
      18:"Step 18 leaves the four-site program in place on all three instruments.",
      19:"Now site 20 alone suffices on both altered instruments. The original diffusion problem still needs four reads with this calibration."
    }[t]);
  }
  for(const t of [7,18,19])get("at"+t).addEventListener("click",()=>compare(t));
  function mix(k){
    const x=BoundaryTwins.mix(k,twins);
    const shown=n=>(n/72).toFixed(2);
    get("budget").value=String(k);
    get("budget").setAttribute("aria-valuetext",shown(x.gap)+" expected extra reads");
    put("budget-label",shown(x.gap));
    get("shares").innerHTML=x.law.map((v,i)=>{
      const p=(100*v/72).toFixed(1);
      return `<div class="share"><span>Step ${x.times[i]}</span><span class="track" aria-hidden="true"><span style="width:${p}%"></span></span><span>${p}%</span></div>`;
    }).join("");
    put("expect",`Expect ${shown(x.bills[0])} reads on the diffusion problem and ${shown(x.bills[2])} with both rows changed. Each trial buys just one calibration.`);
  }
  get("budget").addEventListener("input",e=>mix(Number(e.target.value)));
  compare(7);
  mix(24);
  options("horizon",Boundary.sizes);
  for(const checkpoint of stages)get(checkpoint).addEventListener("click",()=>{
    stage=checkpoint;override=null;draw();
  });
  get("measure").addEventListener("change",e=>{override=Number(e.target.value);draw();});
  get("undo").addEventListener("click",()=>{override=null;draw();});
  get("horizon").addEventListener("change",e=>choose(Number(e.target.value)));
  get("fresh").addEventListener("click",()=>{seed=seed%1000000+1;draw(false);});
  get("reset").addEventListener("click",()=>{seed=4;stage="final";choose(20);compare(7);mix(24);});
  get("cursor").addEventListener("input",e=>{seek(Number(e.target.value));stop();});
  get("play").addEventListener("click",()=>{
    if(timer!==null){stop();return;}
    if(time===n)seek(0);
    playing(true);
    timer=setInterval(()=>seek(time+1),280);
  });
  get("save").addEventListener("click",save);
  choose(n);
})();
