(function(){
  "use strict";
  const $=id=>document.getElementById(id);
  const put=(id,value)=>{ $(id).textContent=value; };
  const format=x=>x.toLocaleString("en-US");
  const units=(x,noun)=>format(x)+" "+noun+(x===1?"":"s");
  const R=globalThis.RiceLab;
  const ns="http://www.w3.org/2000/svg";
  let profile, joint=true, chosen=32, ordinal=823242, witness, hidden=false, geometry;
  const compact=window.matchMedia("(max-width: 690px)");
  const preset=[0,0,0,0,0,2,1,12,4,3,11,0,0,12,11,0,6,3,6,2,1,3,4,8,2,2,2,0,1,6,6,6,
                14,34,31,2,1,0,16,8,4,0,6,10,34,6,19,22,45,20,0,8,15,5,1,12,46,6,44,8,6,25,63,71];
  function svg(parent,name,props,text){
    const el=document.createElementNS(ns,name);
    for (const [k,v] of Object.entries(props)) el.setAttribute(k,String(v));
    if (text!==undefined) el.textContent=text;
    parent.append(el);
    return el;
  }
  const abbreviated=x=>x>=1e6 ? +(x/1e6).toFixed(2)+"M" : x>=1e3 ? +(x/1e3).toFixed(1)+"k" : String(x);
  function plot(){
    const {counts,n,bits,peak,position}=profile;
    const narrow=compact.matches, width=narrow?340:700,height=narrow?225:272;
    const l=narrow?51:62,r=width-19,top=34,bottom=height-35;
    geometry={l,r,width};
    const upper=peak<10?peak:Math.ceil(peak/10**Math.floor(Math.log10(peak)))*10**Math.floor(Math.log10(peak));
    const x=i=>l+(r-l)*i/(n-1), y=z=>bottom-z/upper*(bottom-top);
    const el=$("lines");
    $("curve").setAttribute("viewBox","0 0 "+width+" "+height);
    el.replaceChildren();
    const ticks=[...new Set([0,1,2,3,4].map(i=>Math.round(i*upper/4)))];
    for (const tick of ticks) {
      svg(el,"line",{class:"guide",x1:l,y1:y(tick),x2:r,y2:y(tick)});
      svg(el,"text",{x:l-9,y:y(tick)+4,"text-anchor":"end"},abbreviated(tick));
    }
    const positions=[...new Set(n===2?[0,1]:[0,n/4,n/2,3*n/4,n-1])];
    for (const i of positions) svg(el,"text",{x:x(i),y:height-10,"text-anchor":"middle"},i);
    const path=counts.map((v,i)=>(i?"L":"M")+x(i)+" "+y(v)).join(" ");
    const grad=svg(svg(el,"defs",{}),"linearGradient",{id:"tint",x1:"0%",x2:"0%",y1:"0%",y2:"100%"});
    svg(grad,"stop",{offset:"0%","stop-color":"#6ad3ae","stop-opacity":.65});
    svg(grad,"stop",{offset:"100%","stop-color":"#c4f2e6","stop-opacity":.15});
    svg(el,"path",{d:path+" L"+r+" "+bottom+" H"+l+" Z",fill:"url(#tint)"});
    const ceiling=2**(bits-1);
    svg(el,"line",{class:"limit",x1:l,x2:r,y1:y(ceiling),y2:y(ceiling)});
    svg(el,"path",{class:"series",d:path});
    if (chosen!==position) svg(el,"circle",{cx:x(position),cy:y(peak),r:4,fill:"#006b5b"});
    const col=x(chosen),cy=y(counts[chosen]);
    svg(el,"line",{x1:col,y1:cy,x2:col,y2:bottom,stroke:"#173b3c","stroke-width":1.5});
    svg(el,"circle",{cx:col,cy,r:5.4,fill:"#12353a",stroke:"white","stroke-width":2});
    const text=format(counts[chosen]),w=18+text.length*(narrow?7.5:8.1);
    const tx=Math.min(r-w,Math.max(l,col-w/2));
    svg(el,"rect",{x:tx,y:cy-33,width:w,height:23,rx:5,fill:"#12353a"});
    svg(el,"text",{class:"tag",x:tx+w/2,y:cy-17,"text-anchor":"middle"},text);
    put("limit-legend",units(bits-1,"bit")+" · "+format(ceiling)+" IDs");
    put("curve-alt","Peak at "+position+" samples, "+format(peak)+" states. Selected "+chosen+
        " samples with "+format(counts[chosen])+" states. Drag the slider to inspect the values.");
  }
  function select(k){
    const {n,counts,b,peak,position,bits}=profile;
    chosen=Math.min(n-1,Math.max(0,k));
    $("cut").max=n-1;
    $("cut").value=chosen;
    $("cut").setAttribute("aria-valuetext",chosen+" of "+n+" samples");
    $("back").disabled=chosen===0;
    $("next").disabled=chosen===n-1;
    put("bits",bits);
    put("meaning","After "+units(position,"sample")+", "+format(peak)+" histories"+
        " need different IDs. "+units(bits-1,"bit")+(bits===2?" gives":" give")+" only "+format(2**(bits-1))+".");
    put("states",format(counts[chosen]));
    put("seen",chosen+" / "+n);
    put("here",R.bits(counts[chosen]));
    plot();
    const place=counts[chosen]===1?position:chosen;
    witness=R.witness(R.layer(n,b,place,joint),ordinal);
    hidden=false;
    paintPair();
  }
  function refresh(){
    profile=R.profile(+$("n").value,+$("b").value,joint);
    $("joint").setAttribute("aria-pressed",String(joint));
    $("index").setAttribute("aria-pressed",String(!joint));
    select(profile.position);
  }
  function strip(id,row,tail,top){
    const graph=$(id);
    graph.replaceChildren();
    const items=row.concat(tail);
    const w=480/items.length;
    const mark=row.length*w;
    svg(graph,"rect",{x:0,y:0,width:mark,height:90,fill:"#f1f8f5"});
    svg(graph,"rect",{x:mark,y:0,width:480-mark,height:90,fill:"#fef4eb"});
    items.forEach((v,i)=>{
      const h=v>0 ? Math.round(9+72*Math.log2(1+v)/Math.log2(1+top)) : 2;
      const bar=svg(graph,"rect",{x:i*w+Math.min(w*.16,2),y:85-h,
        width:w-2*Math.min(w*.16,2),height:h,rx:1.2,fill:i<row.length?"#00705c":"#cc5c28"});
      svg(bar,"title",{},String(i+1)+" · "+format(v));
    });
    svg(graph,"line",{x1:mark,x2:mark,y1:0,y2:90,stroke:"white","stroke-width":2});
  }
  function bitsLine(id,v,width){
    const el=$(id);
    const high=document.createElement("mark"),tail=document.createElement("span");
    const digits=v.toString(2).padStart(width,"0");
    high.textContent=hidden?"×":digits[0];
    high.classList.toggle("hidden-bit",hidden);
    tail.textContent=digits.slice(1) || (hidden?"empty":"");
    el.replaceChildren(high,tail);
    el.setAttribute("aria-label",hidden?"Retained value "+witness.shared:"Full ID "+v);
  }
  function describe(x,show=true){return "k = "+x.k+(show?" · "+units(x.length,"bit"):"");}
  function conceal(){
    const {ids,width,answers,shared}=witness;
    bitsLine("binaryA",ids[0],width);bitsLine("binaryB",ids[1],width);
    put("aid","ID "+format(hidden?shared:ids[0]));
    put("bid","ID "+format(hidden?shared:ids[1]));
    put("remove",hidden?"Restore the first bit":"Hide the first bit");
    const head=hidden?"Both histories now have ID "+format(shared)+". ":"Only the first bit differs. ";
    const effect=answers[0].k!==answers[1].k?"different parameters":"different lengths";
    put("message",head+"The same ending requires "+effect+". "+
        (hidden?"A decoder with only that ID cannot tell which answer is correct.":"Hide the bit to see the collision."));
  }
  function paintPair(){
    const {t,n,width,answers,tail,heads}=witness;
    put("why",(chosen===t?"":"The selected split has only one state, so this example uses the peak. ")+
      "Here are two "+t+"-sample histories. The last "+units(n-t,"sample")+
      (n-t===1?" is":" are")+" identical. Their state IDs agree in all but one bit.");
    put("example-head","From "+units(width,"bit")+" to "+units(width-1,"bit"));
    const max=Math.max(1,...heads[0],...heads[1],...tail);
    strip("a-row",heads[0],tail,max);
    strip("b-row",heads[1],tail,max);
    put("ares",describe(answers[0],joint));put("bres",describe(answers[1],joint));
    put("xa",heads[0].join(", "));put("xb",heads[1].join(", "));put("xs",tail.join(", "));
    $("another").disabled=witness.size-2**(width-1)<2;
    conceal();
  }
  function run(){
    try {
      const words=$("values").value.trim().split(/[,\s]+/);
      if (words.length<2 || words.length>64 || !words.every(s=>/^\d+$/.test(s) && +s<=65535))
        throw new Error("Enter 2 to 64 whole numbers between 0 and 65,535, separated by spaces or commas.");
      const xs=words.map(Number),t=Math.floor(xs.length/2);
      const r=R.run(xs,16,t);
      $("problem").hidden=true;$("calculation").hidden=false;
      put("saved","After "+units(t,"sample")+", keep ID "+format(r.id)+" in "+units(R.bits(r.size),"bit")+".");
      put("direct",describe(r.result));put("substitute",describe(r.checkResult));
      const tied=r.result.costs.map((l,i)=>l===r.result.length?i:null).filter(v=>v!==null);
      const count=r.head.filter((a,i)=>a!==r.substitute[i]).length;
      put("same",tied.length>1?"A tie at k = "+tied.join(", ")+". The smallest parameter wins.":count?
          units(count,"value")+" changed in the first part. Both exact results agree.":
          "The representative matches the input. Both exact results agree.");
      put("recovered",r.substitute.join(", "));
    } catch (e) {
      $("calculation").hidden=true;
      $("problem").hidden=false;
      put("problem",e.message);
    }
  }
  function setSample(data){ $("values").value=data.join(", ");run(); }
  function save(){
    const node=document.createElement("a");
    const body=JSON.stringify({format:"rice-continuation-v1",...witness},null,2)+"\n";
    const url=URL.createObjectURL(new Blob([body],{type:"application/json"}));
    node.download="rice-witness.json";node.href=url;
    document.body.append(node);node.click();node.remove();
    setTimeout(()=>URL.revokeObjectURL(url),2000);
  }
  try {
    $("n").onchange=$("b").onchange=refresh;
    $("joint").onclick=()=>{joint=true;refresh();};
    $("index").onclick=()=>{joint=false;refresh();};
    $("cut").oninput=()=>select(+$("cut").value);
    $("back").onclick=()=>select(chosen-1);
    $("next").onclick=()=>select(chosen+1);
    $("peak").onclick=()=>select(profile.position);
    $("curve").onclick=e=>{
      const box=$("curve").getBoundingClientRect();
      const u=(e.clientX-box.left)/box.width*geometry.width;
      select(Math.round((u-geometry.l)/(geometry.r-geometry.l)*(profile.n-1)));
    };
    $("remove").onclick=()=>{hidden=!hidden;conceal();};
    $("another").onclick=()=>{
      const available=witness.size-2**(witness.width-1);
      ordinal=(ordinal+Math.max(1,Math.floor(available*.381966)))%available;
      select(chosen);
    };
    $("download").onclick=save;
    $("solve").onclick=run;
    $("values").oninput=()=>{$("calculation").hidden=true;$("problem").hidden=true;};
    $("preset").onclick=()=>setSample(preset);
    $("tie").onclick=()=>setSample([2,2]);
    compact.addEventListener("change",plot);
    refresh();
    setSample(preset);
  } catch (err) {
    put("fault","The local calculation stopped. "+err.message);
    $("fault").hidden=false;
    throw err;
  }
})();
