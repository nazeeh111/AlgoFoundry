(function () {
  "use strict";
  const D = globalThis.priceEvidence, api = globalThis.PriceLab;
  const byId = id => document.getElementById(id);
  const put = (id,value) => { byId(id).textContent=value; };
  const fmt = x => x.toLocaleString("en-US");
  const sign = x => x>0 ? "+"+x : x<0 ? "−"+Math.abs(x) : "0";
  const labels = ["Block","Cycle"];
  let set, model, selection;
  const good="#006b5d", warm="#bd4816";
  function draw() {
    const svg=byId("chart");
    const w=svg.clientWidth, h=svg.clientHeight;
    if (!w || !selection) return;
    const small=w<430, limit=model.row.limit, minX=75, maxX=108;
    const l=small?33:43, r=w-8, top=25, bottom=h-29;
    const minY=set===0?-10:-.5, maxY=set===0?16:2;
    const x=t=>l+(t-minX)/(maxX-minX)*(r-l);
    const y=f=>bottom-(f-minY)/(maxY-minY)*(bottom-top);
    svg.replaceChildren();
    svg.setAttribute("viewBox","0 0 "+w+" "+h);
    svg.setAttribute("aria-label",labels[set]+" problem. At the last step the actual cost is "+
           fmt(model.row.low)+" and the alternative is "+fmt(selection.price)+". The limit is "+fmt(limit)+".");
    function add(tag,attrs,content) {
      const node=document.createElementNS("http://www.w3.org/2000/svg",tag);
      for(const [key,v] of Object.entries(attrs)) node.setAttribute(key,v);
      if(content!==undefined)node.textContent=content;
      svg.append(node);
      return node;
    }
    add("rect",{x:l,y:y(0),width:r-l,height:bottom-y(0),fill:"#eaf5ef"});
    const yy=set===0?[-10,-5,0,5,10,15]:[-.5,0,.5,1,1.5,2];
    for(const n of yy) {
      add("path",{d:"M"+l+" "+y(n)+"H"+r,stroke:n?"#d9e3df":"#7f9b96",
                    "stroke-width":n?1:1.25,"stroke-dasharray":n?"none":"5 4"});
      add("text",{x:l-7,y:y(n)+4,"text-anchor":"end"},sign(n));
    }
    const xx=small?[75,85,95,100,105]:[75,80,85,90,95,100,105];
    for (const n of xx) {
      add("path",{d:"M"+x(n)+" "+top+"V"+bottom,stroke:n===100?"#586f70":"#e9efed",
                      "stroke-dasharray":n===100?"3 3":"none"});
      add("text",{x:x(n),y:bottom+18,"text-anchor":"middle"},(n/100).toFixed(n===100?0:2));
    }
    add("text",{x:x(100),y:13,"text-anchor":"middle",class:"target"},"Final cost");
    const pts=Array.from(new Set([minX,maxX,100,...model.knots.filter(z=>z>minX && z<maxX)]))
      .sort((a,b)=>a-b);
    const path = (fn,z)=>z.map(k=>x(k)+","+y(fn(k)-limit)).join(" L");
    add("path",{d:"M"+path(model.original,pts)+" L"+path(selection.plot,[...pts].reverse())+"Z",
      fill:"#e59b68","fill-opacity":.22});
    for (const [f,col,dashed] of [[model.original,good,false],[selection.plot,warm,true]]){
      add("path",{d:"M"+path(f,pts),fill:"none",stroke:col,"stroke-width":dashed?2.7:3.6,
            "stroke-linecap":"round","stroke-linejoin":"round","stroke-dasharray":dashed?"7 6":"none"});
    }
    add("text",{x:l+7,y:y(0)+15},"Pass");
    add("text",{x:l+7,y:y(0)-9},"Fail");
    function pin(p,c,dy) {
      const v=p-limit;
      add("circle",{cx:x(100),cy:y(v),r:5,fill:c,stroke:"#fff","stroke-width":2});
      const title=add("text",{x:x(100),y:y(v)+dy,"text-anchor":"middle",
                     class:"label",stroke:"white","stroke-width":4,"paint-order":"stroke"},sign(v));
      title.style.fill=c;
    }
    pin(model.row.low,good,20);
    if(!selection.actual)pin(selection.price,warm,-12);
  }
  function refresh() {
    const row=model.row, isEven=byId("even").checked;
    const min=row.low, step=isEven?2:1, count=1+Math.floor((row.high-row.low)/step);
    const max=min+(count-1)*step;
    const slider=byId("price");
    const v=Number(slider.value);
    const wanted=Math.max(min,Math.min(max,min+step*Math.floor((v-min)/step)));
    selection=model.select(wanted);
    slider.min=min; slider.max=max; slider.step=step;
    slider.value=wanted; slider.disabled=count===1;
    slider.setAttribute("aria-valuetext",fmt(wanted)+", "+(selection.pass?"passes":"fails"));
    byId("minus").disabled=wanted===min;
    byId("plus").disabled=wanted===max;
    put("chosen",fmt(wanted)); put("threshold",fmt(row.limit)); put("true",fmt(row.low));
    put("low",fmt(min)); put("high",fmt(max)); put("choices",count);
    put("verdict",selection.pass?"Pass":"Fail");
    byId("verdict").classList.toggle("pass",selection.pass);
    put("name",labels[set].toUpperCase()+"  /  PATH "+row.path);
    put("agreements",selection.readings.length+" of 12 readings match");
    const text=count===1 ? "Parity leaves just one even price. The measurements now force a pass." :
      selection.actual ? "The curves coincide. Raise the price to see what the twelve readings leave open." :
      selection.pass ? "Both prices pass. Move above "+fmt(row.limit)+" and only the actual price will pass." :
      isEven ? "Both prices are even. The alternative still fails by "+fmt(wanted-row.limit)+"."
             : "The actual filter passes. The alternative fails by "+fmt(wanted-row.limit)+" with all readings unchanged.";
    put("explain",text);
    put("location","Leave out problem "+row.omitted+". At the winning weight pair ("+row.x+", "+row.y+
         "), the policy uses this "+labels[set].toLowerCase()+" path on its "+(set===0?"second":"first")+
         " attempt. A change from pass to failure at this path changes the audit.");
    byId("values").replaceChildren(...model.values.map((v,i)=>{
      const [a,b]=D.probes[i];
      const card=document.createElement("div");
      card.className="reading";
      const name=document.createElement("span");
      name.textContent=a===b ? "Direct at "+a/100 : "Mean of "+a/100+" and "+b/100;
      const amount=document.createElement("b");
      amount.textContent=v.toLocaleString("en-US",{minimumFractionDigits:3,maximumFractionDigits:3});
      card.append(name,amount);
      return card;
    }));
    draw();
  }
  function choose(index) {
    set=index;
    model=api.make(D,index);
    byId("block").setAttribute("aria-pressed",index===0);
    byId("cycle").setAttribute("aria-pressed",index===1);
    const r=byId("price");
    r.min=model.row.low;
    r.max=model.row.high;
    r.step=1;
    r.value=model.row.example;
    refresh();
  }
  function inspect(show) {
    byId("measures").hidden=!show;
    byId("inspect").setAttribute("aria-expanded",show);
    put("inspect",show?"Hide readings ↑":"Inspect readings ↓");
    if(show)byId("measures").scrollIntoView({block:"nearest"});
    else byId("inspect").focus();
  }
  function replay() {
    const stage=Number(byId("stage").value), rule=byId("weights").value;
    const fixed=rule==="simple" || rule==="all";
    const run=api.evaluate(D,stage,rule);
    const n=D.stages[stage-1].n;
    byId("stage").disabled=fixed;
    put("stage-label",fixed?"Fixed":stage+" of 5");
    put("learned",fixed ? "These rules use no training outcomes." : "Fitted after "+fmt(n)+" observed trials.");
    put("asks",fmt(run.misses));
    const matrix=byId("matrix");
    const passes=run.labels.filter(x=>x===true).length;
    matrix.setAttribute("aria-label",passes+" passes, "+(run.tracked.length-passes-run.misses)+
      " failures and "+run.misses+" price requests");
    matrix.replaceChildren(...run.labels.map((y,i)=>{
      const cell=document.createElement("i"), record=run.tracked[i];
      cell.dataset.result=y===null?"ask":y?"yes":"no";
      cell.title=record[1]+" / "+record[2]+" · "+(y===null?"Price requested":y?"Pass":"Failure");
      return cell;
    }));
  }
  function save() {
    const obj={case:model.row,selected:selection.price,pass:selection.pass,
        parityRequired:byId("even").checked,probes:D.probes,measurements:selection.readings,
        formulas:D.menu,units:"Probes in hundredths of the displacement. Readings as integer ratios."};
    const a=document.createElement("a");
    a.href=URL.createObjectURL(new Blob([JSON.stringify(obj,null,2)+"\n"],{type:"application/json"}));
    a.download="curve-"+model.row.task+"-"+selection.price+".json";
    a.click();
    setTimeout(()=>URL.revokeObjectURL(a.href),3000);
  }
  try{
    byId("block").onclick=()=>choose(0); byId("cycle").onclick=()=>choose(1);
    byId("plus").onclick=()=>{byId("price").stepUp();refresh();};
    byId("minus").onclick=()=>{byId("price").stepDown();refresh();};
    byId("price").oninput=refresh; byId("even").onchange=refresh;
    byId("weights").onchange=replay; byId("stage").oninput=replay;
    byId("inspect").onclick=()=>inspect(byId("measures").hidden);
    byId("close").onclick=()=>inspect(false);
    byId("save").onclick=save;
    choose(0); replay();
    if(typeof ResizeObserver!=="undefined") new ResizeObserver(draw).observe(byId("chart"));
    else window.addEventListener("resize",draw);
  } catch(e) {
    byId("error").hidden=false;
    put("error","The local verification could not finish. "+e.message);
  }
})();
