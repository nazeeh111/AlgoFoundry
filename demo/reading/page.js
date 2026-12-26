(function(){
  "use strict";
  const el=id=>document.getElementById(id);
  const num=v=>v.toLocaleString("en-US");
  const ticks=v=>(v/10000000).toFixed(7);
  const make=(tag,parent,text,cls)=>{
    const p=document.createElement(tag);
    if (cls) p.className=cls;
    if (text!==undefined) p.textContent=text;
    parent.appendChild(p);
    return p;
  };
  const names=["Start","Back ½","Half step","Step ¾","Fold ¼","Fold ¾","Fold 1","Fold 1¼","Fold 1½","Fold 2","Offset ¼","Offset ¾"];
  const sites=[[0],[-.5],[.5],[.75],[-.25,.25],[-.75,.75],[-1,1],[-1.25,1.25],[-1.5,1.5],[-2,2],[-.41,.91],[.09,1.41]];
  function description(i) {
    const p=sites[i];
    if (p.length===1) return "Normalized cost at "+p[0]+" of the final step.";
    return "Average at "+p[0]+" and "+p[1]+(i<10?", minus the starting cost.":".");
  }
  function plot(parent,i){
    const svg=document.createElementNS("http://www.w3.org/2000/svg","svg");
    svg.setAttribute("viewBox","0 0 110 26");
    svg.setAttribute("aria-hidden","true");
    function part(kind,attributes){
      const shape=document.createElementNS(svg.namespaceURI,kind);
      for (const [k,v] of Object.entries(attributes)) shape.setAttribute(k,v);
      svg.appendChild(shape);
    }
    const x=z=>55+24*z;
    part("line",{x1:7,y1:14,x2:103,y2:14,stroke:"#a6bcb7","stroke-width":1.2});
    for (const z of [-2,-1,0,2]) part("line",{x1:x(z),x2:x(z),y1:z===0?7:11,y2:z===0?21:17,
                                               stroke:z===0?"#809892":"#a6bcb7"});
    part("line",{x1:x(1),x2:x(1),y1:2,y2:25,stroke:"#b64414","stroke-dasharray":"3 2","stroke-width":1.3});
    const [a,b]=sites[i];
    if (b!==undefined) part("line",{x1:x(a),x2:x(b),y1:14,y2:14,stroke:"#087467","stroke-width":1.7});
    for (const z of sites[i]) part("circle",{cx:x(z),cy:14,r:4,fill:"#096d63",stroke:"white","stroke-width":1});
    parent.appendChild(svg);
  }
  function start(){
    const data=globalThis.ReadLabData;
    const lab=globalThis.ReadLab.make(data);
    let pair=0,route=[2],origin="manual",trace=[];
    const pairInfo=()=>data.cases[pair];
    const rows=()=>pairInfo().rows.map(k=>lab.samples[k]);
    function act(newRoute,who="manual"){
      route=newRoute;
      origin=who;
      render();
    }
    const buttons=names.map((label,i)=>{
      const b=make("button",el("choices"));
      b.type="button";
      b.id="read-"+i;
      b.title=description(i);
      const top=make("span",b,undefined,"top");
      make("span",top,label);
      make("span",top,"+","plus");
      plot(b,i);
      b.addEventListener("click",()=>{
        act([...route,i]);
        const focus=buttons.slice(i+1).concat(buttons).find(q=>!q.disabled);
        (focus||el("undo")).focus({preventScroll:true});
      });
      return b;
    });
    function render(){
      const records=rows();
      trace=records.map(s=>lab.replay(s,route));
      const done=trace.every(t=>t.answer!==null);
      const cost=trace.reduce((s,t)=>s+t.bought.size,0);
      const best=pairInfo().best;
      const proof=new Set(trace.flatMap(t=>t.answer ? t.answer.items.map(i=>i[0]):[]));
      buttons.forEach((b,i)=>{
        const n=route.indexOf(i)+1;
        b.disabled=!!n || done;
        b.className=n?(proof.has(i)?"paid proof":"paid"):"";
        b.querySelector(".plus").textContent=n?"#"+n:"+";
        b.setAttribute("aria-label",names[i]+". "+description(i)+(n?" Reading "+n+".":""));
      });
      el("spent").textContent=num(cost);
      el("target").textContent="Best total for this pair is "+best+".";
      el("results").replaceChildren();
      el("formula").replaceChildren();
      const selected=origin==="memory"?"Lookup":origin==="single"?"One cutoff":"Your order";
      el("desk").textContent=done?selected:"Pick the next reading";
      el("caption").textContent=route.length===1 ?
        "The half step is already paid for. A fold averages two positions and subtracts the starting level." :
        names[route.at(-1)]+" · "+description(route.at(-1))+
          (proof.size?" Checks mark the readings used in a proof.":"");
      for (const [i,t] of trace.entries()) {
        const record=records[i],d=t.answer;
        const box=make("section",el("results"),undefined,"case");
        const title=make("div",box,undefined,"case-head");
        make("div",title,(i?"B":"A")+" · "+record.path);
        make("span",title,d?(d.pass?"Pass":"Fail"):"Open",d?(d.pass?"yes":"no"):"");
        for (const [j,x] of t.bought) {
          const used=d && d.items.some(([k])=>j===k);
          const line=make("div",box,undefined,"entry"+(used?" used":""));
          make("span",line,names[j]);
          make("b",line,ticks(x));
        }
        const tile=make("section",el("formula"));
        make("h3",tile,record.task+" · "+record.path);
        if (!d) {
          make("p",tile,"No proof yet. "+t.checks+" of 108 inequalities checked.");
        } else {
          const expression=d.items.map(([j,w],k)=>
            (w<0?"− ":(k?"+ ":""))+num(Math.abs(w))+" × "+num(t.bought.get(j))).join(" ");
          make("code",tile,expression+" = "+num(d.total)+" ≤ "+num(d.limit));
          make("p",tile,"Proof "+(d.id+1)+" settled this "+(d.pass?"pass":"failure")+" after "+
               t.bought.size+" reads and "+t.checks+" checks. One unit is ten million ticks.");
        }
      }
      el("hint").textContent=done?(cost===best?selected+" reaches the minimum. Both decisions are proved.":
          selected+" uses "+(cost-best)+" more "+(cost-best===1?"read":"reads")+" than the minimum.") :
        (trace.some(t=>t.answer)?"One filter has a proof. Only the other one pays for the next reading.":
          "Both filters are still open. The next choice costs two reads.");
      el("story").textContent="The two "+(pair?"cycle":"change")+" filters start with "+ticks(records[0].x[2])+
         ". If you could choose the second reading separately with perfect foresight, you could settle both in "+
         pairInfo().separate+" reads. A verifier that only sees this identical first value must choose the same second reading. It needs at least "+best+".";
      el("undo").disabled=el("reset").disabled=route.length===1;
      el("change").setAttribute("aria-pressed",String(!pair));
      el("cycle").setAttribute("aria-pressed",String(!!pair));
    }
    function choose(i){pair=i;act([2]);}
    el("change").onclick=()=>choose(0);
    el("cycle").onclick=()=>choose(1);
    el("undo").onclick=()=>act(route.slice(0,-1));
    el("reset").onclick=()=>act([2]);
    function replay(kind){
      const records=rows(),seq=lab.decisions(records[0],4,kind);
      const length=Math.max(...records.map(t=>lab.replay(t,seq).bought.size));
      act(seq.slice(0,length),kind);
    }
    el("single").onclick=()=>replay("single");
    el("table").onclick=()=>replay("memory");
    el("save").onclick=()=>{
      const out=rows().map((s,i)=>({task:s.task,path:s.path,origin,unit:data.scale,
          allowance:data.error,readings:Array.from(trace[i].bought,([index,value])=>({index,name:names[index],value})),
          checks:trace[i].checks,proof:trace[i].answer}));
      const file=new Blob([JSON.stringify(out,null,2)+"\n"],{type:"application/json"});
      const link=document.createElement("a");
      link.href=URL.createObjectURL(file);
      link.download=(pair?"cycle":"change")+"-readings.json";
      link.click();
      setTimeout(()=>URL.revokeObjectURL(link.href),30000);
    };
    function charts(){
      const index=Number(el("fit").value),w=data.models[index];
      const tags=el("exclude").checked?["sourceOnly","excluded"]:["history","balanced"];
      const results=tags.map(tag=>lab.summarize(index,tag));
      const end=Math.ceil(Math.max(...results.flatMap(t=>Object.values(t.cost)))/500)*500;
      el("charts").replaceChildren();
      for (const [i,t] of results.entries()) {
        const panel=make("div",el("charts"),undefined,"panel");
        make("h3",panel,i?"Balanced sample":"Search history");
        const legend=make("div",panel,undefined,"mini");
        make("span",legend,num(t.paths)+" paths");
        make("span",legend,t.requests+" exact "+(t.requests===1?"price":"prices")+" requested");
        for (const [tag,key] of [["Fixed order","fixed"],["One cutoff","single"],["Lookup","memory"]]) {
          const line=make("div",panel,undefined,"bar "+key);
          make("span",line,tag);
          const track=make("div",line,undefined,"track");
          track.setAttribute("aria-hidden","true");
          make("i",track).style.width=(t.cost[key]*100/end)+"%";
          make("b",line,num(t.cost[key])).id=key+"-"+i;
        }
      }
      const effect=t=>{
        const d=t.cost.memory-t.cost.single;
        return d===0?"ties the single cutoff":"uses "+num(Math.abs(d))+(d>0?" more":" fewer")+
                  (Math.abs(d)===1?" read":" reads");
      };
      el("contrast").textContent="Against one cutoff, the "+w.memory.cuts.length+"-cutoff lookup "+
        effect(results[0])+" on the search history and "+effect(results[1])+" on the balanced sample.";
    }
    el("fit").onchange=charts;
    el("exclude").onchange=charts;
    render();
    charts();
  }
  try {start();} catch(err) {
    el("error").textContent="The local data could not be verified. "+err.message;
    el("error").hidden=false;
    throw err;
  }
})();
