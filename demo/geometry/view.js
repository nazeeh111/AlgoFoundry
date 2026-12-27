"use strict";
(function(){
  const $=id=>document.getElementById(id);
  const put=(id,value)=>{$(id).textContent=value;};
  const num=x=>x.toLocaleString("en-US");
  const el=(tag,text)=>{const v=document.createElement(tag);v.textContent=text;return v;};
  const cases=globalThis.GeometryCases,engine=globalThis.GeometryEngine;
  const initial={geometry:"incident",tick:32768};
  const menu=[...document.querySelectorAll("[data-stage]")];
  const totals=[0,216,432,624,816];
  const pickBest=play=>play.trials.reduce((a,b)=>a.price<=b.price?a:b);
  let item,runner,model,action,stage,old,checkpoints,diagnosis=null;
  function ink(tag,attributes,label){
    const obj=document.createElementNS("http://www.w3.org/2000/svg",tag);
    for(const [k,v] of Object.entries(attributes))obj.setAttribute(k,String(v));
    if(label!==undefined)obj.textContent=label;
    $("paths").append(obj);
  }
  function draw(){
    const end=Number($("step").value);
    const depth=model.trail.length;
    const layer=model.trail[end-1];
    put("stepText","Step "+end+" / "+depth);
    $("back").disabled=end===1;
    $("forward").disabled=end===depth;
    $("finish").disabled=end===depth;
    $("step").setAttribute("aria-valuetext","Show "+end+" of "+depth+" steps");
    const selected=model.trials.map(q=>q.path);
    const points=new Map([["",[16,119]]]);
    $("paths").replaceChildren();
    const tiny=$("graph").getBoundingClientRect().width<450;
    const radius=tiny?19:16;
    const size=tiny?21:16;
    const step=536/(depth-1);
    const ordered=[];
    const story=[];
    const accent="#006b58";
    for(let j=0;j<depth;j++){
      const here=model.trail[j],x=77+j*step;
      ink("text",{x,y:13,fill:j<end?"#3d6064":"#778e90","font-size":tiny?20:14},"z"+(here.axis+1));
      if(j>=end)continue;
      const options=[...here.choices].sort((a,b)=>a.path<b.path?-1:1);
      for(const [index,r] of options.entries()){
        const y=options.length===2?71+index*98:45+index*50;
        const [xx,yy]=points.get(r.path.slice(0,-1));
        points.set(r.path,[x,y]);
        const active=selected.some(v=>v.startsWith(r.path));
        const color=active?accent:r.kept?"#76959c":"#b9cdca";
        const half=(x+xx)/2;
        ink("path",{d:"M "+xx+" "+yy+" C "+half+" "+yy+", "+half+" "+y+", "+x+" "+y,
                    fill:"none",stroke:color,"stroke-width":active?4:r.kept?2.5:1.7,
                    "stroke-dasharray":r.kept?"none":"4 4"});
        ordered.push({r,x,y,active,color});
      }
      story.push("Coefficient "+(here.axis+1)+" retained "+here.choices.slice(0,2).map(q=>q.value).join(" and "));
    }
    ink("circle",{cx:16,cy:119,r:7,fill:"#153a3e"});
    for(const {r,x,y,active,color} of ordered){
      const marker=String(r.value).replace("-","−");
      const rx=marker.length>2?radius+6:radius;
      ink("rect",{x:x-rx,y:y-radius,width:2*rx,height:2*radius,rx:radius,
                  fill:active?accent:r.kept?"#e1edef":"white",stroke:color,
                  "stroke-width":active?2:1.7});
      ink("text",{x,y:y+1,fill:active?"white":r.kept?"#234c54":"#547074",
                  "font-size":marker.length>2?size-3:size,"font-weight":active?650:520},marker);
    }
    put("plot-desc",story.join(". ")+". Branches are shown through step "+end+".");
    const top=layer.choices.filter(q=>q.kept);
    $("ranked").replaceChildren(...layer.choices.map(r=>{
      const tr=document.createElement("tr");
      for(const t of [r.path,r.value,r.estimate.toFixed(2),r.kept?"Keep":"Drop"])tr.append(el("td",t));
      return tr;
    }));
    const z="z"+(layer.axis+1);
    put("stepNote",(end===1?"Both choices survive. ":"The two lowest forecasts survive. ")+
      "At "+z+" they choose "+top[0].value+" and "+top[1].value+". "+
      (end===depth?"Round the last coefficient to its nearest integer.":"Each survivor branches in two at the next step."));
  }
  function explore(){
    const pos=Number($("probe").value);
    const a=old[pos],b=diagnosis[pos];
    for(const matrix of $("matrices").children){
      for(const [idx,node] of [...matrix.children].entries())node.classList.toggle("on",idx===pos);
    }
    const info="Path "+b.path+" · initial "+num(a.price)+" · selected "+num(b.price);
    put("probe-result",info);
    $("probe").setAttribute("aria-valuetext",info);
  }
  function inspect(){
    if(!old)old=runner.enumerate(initial);
    diagnosis=runner.enumerate(action);
    const count=rows=>num(rows.filter(r=>r.passed).length)+" / "+num(rows.length);
    put("old-pass",count(old));
    put("new-pass",count(diagnosis));
    $("diagnostic").hidden=false;
    put("enumerate","Close path audit");
    $("matrices").replaceChildren(...[old,diagnosis].map(rows=>{
      const box=document.createElement("div");
      box.className="matrix";
      box.setAttribute("aria-hidden","true");
      for(const [i,q] of rows.entries()){
        const mark=document.createElement("i");
        if(q.passed)mark.className="pass";
        mark.title=q.path+" · "+num(q.price);
        mark.onclick=()=>{$("probe").value=String(i);explore();};
        box.append(mark);
      }
      return box;
    }));
    $("probe").max=String(diagnosis.length-1);
    const best=pickBest(model);
    $("probe").value=String(parseInt(best.path,2));
    put("audit-note","Passing paths are green. The outline follows the slider. The same binary path can give different coefficients in each tree.");
    explore();
  }
  function update(){
    model=runner.solve(action);
    const best=pickBest(model);
    const ok=best.passed;
    put("outcome",ok?"A formula fits":"No passing submission");
    put("verdict",ok?(model.trials.length===1?"First try":"Second try"):"Both tried");
    $("verdict").className=ok?"ok":"fail";
    put("price",num(best.price));
    put("cap",num(best.limit));
    put("difference",ok?"Under by":"Over by");
    put("gap",num(Math.abs(best.price-best.limit)));
    $("gap").className=ok?"nice":"miss";
    put("factor",(action.tick/engine.unit).toFixed(4)+" ×");
    $("shift").value=String(action.tick);
    $("shift").setAttribute("aria-valuetext",action.tick+" out of "+engine.unit+" units");
    for(const kind of ["incident","dual"])$(kind).setAttribute("aria-pressed",String(kind===action.geometry));
    for(let j=0;j<5;j++){
      menu[j].setAttribute("aria-pressed",String(j===stage));
      $("scores").children[j].setAttribute("aria-pressed",String(j===stage));
    }
    const w=cases.stages[stage-1];
    if(stage===0){
      put("reason","Start at the original centroid. All free coefficients use the incident geometry.");
    } else if(w){
      const text=w.feature==="largest"?"Largest spread":"Mean spread";
      const v=runner.features[w.feature],left=v<=w.threshold;
      put("reason",num(totals[stage])+" training tasks. "+text+" "+(v/1e6).toFixed(6)+
           (left?" ≤ ":" > ")+(w.threshold/1e6).toFixed(6)+". Choose the "+(left?"lower":"upper")+" branch.");
    } else {
      put("reason","Manual settings. Each change runs the same search with your chosen starting point and metric.");
    }
    put("description",(ok?"The passing formula":"The lower-cost failed formula")+" uses path "+best.path+
        ". The last "+best.coords.length+" entries, shown in green, multiply the extra readings.");
    $("coefficients").replaceChildren(...best.row.map((v,i)=>{
      const free=i>=item.target.length;
      const b=el("span",String(v).replace("-","−"));
      if(free)b.className="free";
      b.title=(free?"Extra "+(1+i-item.target.length):"Raw "+(1+i))+" · "+v;
      return b;
    }));
    put("denominator","Divide the weighted sum by "+runner.gain+" ("+item.bits+" fractional bits). Worst error "+
        num(best.price)+" / "+runner.gain+" = "+(best.price/runner.gain).toFixed(5)+". The allowed error is "+item.budget+".");
    draw();
    if(!$("diagnostic").hidden)inspect();
  }
  function runStage(j){
    stage=j;
    action=j===0?{...initial}:runner.pick(cases.stages[j-1]);
    $("step").value=$("step").max;
    update();
  }
  function choose(){
    const index=Number($("case").value);
    item=cases.examples[index];
    runner=engine.build(item);
    old=diagnosis=null;
    put("goal",item.goal);
    put("origin",item.external?"Separate example":"Development example");
    put("story",[
      "The initial tree misses on all 32 paths. After 816 tasks the learned metric and displacement make one passing formula reachable. The model finds it on its first try.",
      "Every trained checkpoint finds a formula here. The starting rule cannot reach one even if it explores every branch.",
      "The initial method succeeds. Every trained checkpoint misses and the final tree excludes all passing solutions. More search inside that tree would not help.",
      "This hand-built example was outside training. Both the starting rule and the final checkpoint succeed at the certified minimum of eight bits. The starting rule gives a lower price."
    ][index]);
    $("step").max=String(item.matrix.length-1);
    checkpoints=[initial,...cases.stages.map(w=>runner.pick(w))].map(a=>runner.solve(a));
    $("scores").replaceChildren(...checkpoints.map((play,j)=>{
      const q=pickBest(play);
      const b=el("button","");
      b.type="button";
      const result=el("span",q.passed?"Pass":"Miss");
      result.className=q.passed?"nice":"miss";
      b.append(el("span",j?"Stage "+j:"Initial"),el("strong",num(q.price)),result);
      b.onclick=()=>runStage(j);
      return b;
    }));
    runStage(4);
    put("enumerate",$("diagnostic").hidden?"Check all "+(2**(item.matrix.length-1))+" paths":"Close path audit");
  }
  function save(){
    const run={input:item,weightsSHA256:cases.weights_sha256,
               selectedStage:stage,parameters:stage>0?cases.stages[stage-1]:null,model,
               initial:checkpoints[0],trained:checkpoints.slice(1),
               diagnostic:$("diagnostic").hidden?null:{initial:old,selected:diagnosis}};
    const blob=new Blob([JSON.stringify(run,null,2)+"\n"],{type:"application/json"});
    const link=document.createElement("a");
    link.href=URL.createObjectURL(blob);link.download=item.id+"-run.json";
    document.body.append(link);link.click();link.remove();
    setTimeout(()=>URL.revokeObjectURL(link.href),1500);
  }
  try{
    $("case").onchange=choose;
    menu.forEach((b,j)=>{b.onclick=()=>runStage(j);});
    $("restore").onclick=()=>runStage(4);
    $("shift").oninput=()=>{stage=null;action.tick=Number($("shift").value);update();};
    for(const k of ["dual","incident"])$(k).onclick=()=>{stage=null;action.geometry=k;update();};
    $("step").oninput=draw;
    $("forward").onclick=()=>{$("step").stepUp();draw();};
    $("back").onclick=()=>{$("step").stepDown();draw();};
    $("finish").onclick=()=>{$("step").value=$("step").max;draw();};
    $("probe").oninput=explore;
    $("enumerate").onclick=()=>{
      if($("diagnostic").hidden){inspect();return;}
      $("diagnostic").hidden=true;
      put("enumerate","Check all "+diagnosis.length+" paths");
    };
    $("save").onclick=save;
    choose();
  }catch(err){
    $("fault").hidden=false;
    put("fault","The continuous certificate could not be loaded. Please check the local data and scripts.");
    throw err;
  }
})();
