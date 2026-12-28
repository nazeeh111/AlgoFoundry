(function(root){
  "use strict";
  const E=root.SensorEngine, G=root.SensorGraph, data=root.SensorExamples;
  const $=id=>document.getElementById(id);
  const set=(id,text)=>{$(id).textContent=text;};
  const fmt=n=>n.toLocaleString("en-US");
  const rules=["field","learned","normalized"];
  const names={field:"First fit",learned:"Final fit",normalized:"Rescaled first"};
  const samples=data.cases.map(sample=>E.build(sample,data));
  const buttons=[];
  let entry=0, mode="field", step=1, override=[], exportTrace=null;
  const readable=task=>task.name.replace(/^./,c=>c.toUpperCase()).replace("-"," ")+" · "+task.d+" axes";
  function redraw(){
    const task=samples[entry], run=task.search(mode,override), history=run.steps;
    step=Math.min(Math.max(step,0),history.length-1);
    const row=history[step], flip=override.length>0;
    const label=mask=>E.labels(mask,task.d).join(", ");
    for(const key of rules)$(key).setAttribute("aria-pressed",String(mode===key));
    $("case").value=String(entry);
    set("progress","Probe "+(step+1)+" of "+history.length);
    $("prev").disabled=step===0;
    $("next").disabled=step===history.length-1;
    $("undo").disabled=!flip;
    set("pool",(row.j===1?"Axis ":"Axes ")+label(row.pool));
    set("pool-note","Is any of the "+task.m+" marked axes in this group?");
    $("axes").innerHTML=E.range(task.d).map(i=>{
      const tag=(row.pool&(1<<i))?"in":(row.found&(1<<i))?"found":"";
      return `<span class="${tag}" title="Axis ${i+1}${tag==="in"?" under test":tag==="found"?" already picked":""}">${i+1}</span>`;
    }).join("");
    const automatic=task.analyze(row.pool,mode).sensor;
    set("recommendation","Model picks "+automatic);
    const reusable=override.find(t=>t.size===row.j);
    $("reuse").hidden=!(row.options&&row.sensor!==automatic&&(!reusable||reusable.v!==row.sensor));
    set("reuse","Use sensor "+row.sensor+" for all "+row.j+"-axis probes");
    $("repair").hidden=entry!==0||mode!=="field";
    const twice=override.some(t=>t.size===2&&t.v===17);
    const first=history[1].sensor;
    const second=history.length>=6&&history[5].sensor===17;
    set("guide",run.ok?(twice?"One choice for every two-axis pool repaired probes 2 and 6.":"Both false hits have been repaired. Clear the edits to compare."):
      (first===17&&!second?"Probe 2 now works. Reuse sensor 17 for all two-axis probes to fix probe 6 as well.":
       "At probe 2, select sensor 17. One different reading changes the next pool. The search still needs a second repair."));
    if(row.options){
      for(const [idx,o] of row.options.entries()){
        const button=buttons[idx];
        button.hidden=false;
        button.innerHTML=`<span>${o.v}</span>${G.spark(o.raw)}<span>${G.fmt(o.estimate)}</span>`;
        button.setAttribute("aria-pressed", String(row.sensor===o.v));
        button.setAttribute("aria-label","Sensor width "+o.v+", predicted signed response "+o.estimate+(o.v===automatic?", model choice":""));
      }
      const picked=row.options.find(o=>o.v===row.sensor);
      const graph=G.response(picked);
      $("chart").style.minWidth=Math.ceil(graph.width*.71)+"px";
      $("chart").innerHTML=`<svg viewBox="0 0 ${graph.width} ${graph.height}" role="img" aria-label="${graph.alt}" xmlns="http://www.w3.org/2000/svg" style="font-family:GeistMono,monospace">${graph.content}</svg>`;
      set("chart-heading","Sensor "+picked.v+" · actual response");
      set("question","If the group is clear, each local change repeats the number of times shown.");
      const cancelled=!picked.change, zero=!row.signal;
      const caption=cancelled
        ?(picked.raw.some(Boolean)?"The terms cancel. This sensor gives no information.":"Every local change is zero. This sensor is silent.")
        :zero?"A mark blocked the response. This group contains a marked axis."
             :"A nonzero reading rules out every axis in the group.";
      set("caption","Net "+G.fmt(picked.change)+". "+caption);
      set("reading","Baseline "+fmt(row.base)+" · observed "+fmt(row.price)+" · difference "+G.fmt(row.signal));
      set("mechanism","The "+names[mode].toLowerCase()+" applies coefficients "+picked.w.join(", ")+". It predicts "+G.fmt(picked.estimate)+" for sensor "+picked.v+". The physical response on a clear group is "+G.fmt(picked.change)+". The search prefers the largest absolute prediction.");
    }else{
      for(const button of buttons)button.hidden=true;
      set("question","At this size, width one directly tests equality.");
      $("chart").innerHTML="";
      set("chart-heading","Direct equality test");
      set("reading","Baseline "+fmt(row.base)+" · observed "+fmt(row.price));
      set("caption",row.signal?"The exact set of unmarked axes has been found.":"This choice contains a marked axis.");
      set("mechanism","A direct test can decide a complete proposed set. Earlier steps use the learned sensor ranking.");
    }
    set("result-tag","After "+run.calls+" readings, including verification");
    set("verdict",run.ok?"Smallest directory found":"Verification rejected the guess");
    set("why",run.ok?"The search located all "+task.m+" marked axes.":"The search used the guaranteed fallback instead.");
    set("entries",fmt(run.entries));
    set("ratio",run.ok?"Matches the exact minimum":"Nearly twice the minimum");
    const trace=history.concat(run.verification);
    set("record",task.name+" / "+names[mode]+(flip?" / edits "+override.map(x=>x.size?"size "+x.size:"#"+(x.index+1)).join(", "):" / recorded policy"));
    set("calls","("+run.calls+" readings)");
    set("ground","Hidden marks on axes "+label(task.D)+". The search picked "+label(run.found)+". The final layout doubles axes "+label(run.output)+". Axes here are numbered from one.");
    $("log").innerHTML=trace.map((t,i)=>`<tr class="${i===step?"current":""}"><td>${i===history.length?"Check":i+1}</td><td>${label(t.pool)}</td><td>${t.sensor}</td><td>${fmt(t.base)}</td><td>${fmt(t.price)}</td><td>${G.fmt(t.signal)}</td></tr>`).join("");
    exportTrace={case:task.name,seed:data.seed,archive:data.source,mode,override,step:step+1,entries:run.entries,
      hit:run.ok,marks:E.labels(task.D,task.d),output:E.labels(run.output,task.d),
      probes:trace.map((t,i)=>({type:i===history.length?"verify":"target",axes:E.labels(t.pool,task.d),sensor:t.sensor,
                              baseline:t.base,observed:t.price,change:t.signal}))};
  }
  function taskChoice(id,pool){return samples[entry].analyze(pool,id).sensor;}
  function navigate(i){step=i;redraw();}
  for(const [i,task] of samples.entries())$("case").options[i].textContent=readable(task);
  for(const [i,v] of E.C.entries()){
    const b=document.createElement("button");
    b.type="button";b.className="option";
    b.addEventListener("click",()=>{
      const run=samples[entry].search(mode,override);
      const from=run.steps[step];
      if(!from.options)return;
      override=override.filter(x=>x.size||x.index<step);
      const candidate=taskChoice(mode,from.pool);
      const previous=override.find(x=>x.size===from.j);
      if(v!==(previous?previous.v:candidate))override.push({index:step,v});
      redraw();
    });
    buttons[i]=b;$("options").appendChild(b);
  }
  for(const key of rules)$(key).addEventListener("click",()=>{mode=key;override=[];redraw();});
  $("case").addEventListener("change",event=>{entry=Number(event.target.value);override=[];step=1;redraw();});
  $("prev").addEventListener("click",()=>navigate(step-1));
  $("next").addEventListener("click",()=>navigate(step+1));
  $("reuse").addEventListener("click",()=>{
    const r=samples[entry].search(mode,override);
    const target=r.steps[step];
    if(!target.options)return;
    override=override.filter(x=>x.size?x.size!==target.j:r.steps[x.index]&&r.steps[x.index].j!==target.j&&x.index<step);
    override.push({size:target.j,v:target.sensor});
    redraw();
  });
  $("undo").addEventListener("click",()=>{override=[];redraw();});
  $("reset").addEventListener("click",()=>{entry=0;mode="field";step=1;override=[];redraw();});
  $("download").addEventListener("click",()=>{
    const content=JSON.stringify(exportTrace,(k,v)=>typeof v==="bigint"?v.toString():v,2)+"\n";
    const link=document.createElement("a");
    const url=URL.createObjectURL(new Blob([content],{type:"application/json"}));
    link.href=url;link.download=exportTrace.case+"-"+mode+".json";
    document.body.appendChild(link);link.click();link.remove();
    setTimeout(()=>URL.revokeObjectURL(url),1000);
  });
  redraw();
})(globalThis);
