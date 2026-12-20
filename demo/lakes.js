"use strict";
function setupLakes(data,save,onError){
  const $=id=>document.getElementById("edit-"+id);
  const el=(tag,cls,label)=>{
    const node=document.createElement(tag);
    if(cls)node.className=cls;
    if(label!==undefined)node.textContent=label;
    return node;
  };
  const label=(id,value)=>{$(id).textContent=value};
  const blue="#1d5fbf",grey="#abb9cf",dark="#18243a",rust="#aa3c26";
  const point=([x,y])=>x.toFixed(2)+","+y.toFixed(2);
  const pair=([u,v])=>EditLab.edge(u,v);
  const expression=([u,v])=>u+" + "+v;
  const list=xs=>xs.length>1?xs.slice(0,-1).join(", ")+" and "+xs.at(-1):String(xs[0]);
  let index=0,head=1,blocked=new Set(),report,scenarios;
  const presets=[0,1,2,3];
  const lake=()=>data.lakes[index];
  function scenario(m){return lake().examples.filter((_,k)=>m>>k&1).map(pair)}
  function select(m){blocked=new Set(scenario(m));refresh()}
  function renderLake(d,r){
    const units=10**d.places;
    const latitude=d.vertices.reduce((a,v)=>a+v[1],0)/d.vertices.length/units;
    const stretch=Math.cos(latitude*Math.PI/180);
    const geo=d.vertices.map(([x,y])=>[x*stretch/units,-y/units]);
    const xs=geo.map(v=>v[0]),ys=geo.map(v=>v[1]);
    const mx=(Math.min(...xs)+Math.max(...xs))/2,my=(Math.min(...ys)+Math.max(...ys))/2;
    const scale=Math.min(515/(Math.max(...xs)-Math.min(...xs)),144/(Math.max(...ys)-Math.min(...ys)));
    const xy=geo.map(([x,y])=>[300+(x-mx)*scale,137+(y-my)*scale]);
    const centers=d.faces.map(f=>[0,1].map(i=>f.reduce((t,k)=>t+xy[k][i]/3,0)));
    const shapes=d.faces.map((f,i)=>'<polygon points="'+f.map(k=>point(xy[k])).join(" ")+
      '" fill="'+(r.matched.some(e=>e.includes(i))?"#dceafb":"#f2f4f6")+'" stroke="#8799b3" stroke-width="1.5" stroke-linejoin="round"/>');
    for(const [u,v] of r.edges){
      const common=d.faces[u].filter(j=>d.faces[v].includes(j));
      const path=common.map(j=>point(xy[j])).join(" L");
      const off=blocked.has(EditLab.edge(u,v));
      const taken=r.matched.some(t=>t[0]===u&&t[1]===v);
      if(off||taken)shapes.push('<path d="M'+path+'" stroke="'+(off?rust:blue)+'" stroke-width="4" '+
        (off?'stroke-dasharray="6 4"':'')+' fill="none"/>');
    }
    const labels=[];
    centers.map(([x,y],i)=>({x,y,i})).sort((a,b)=>a.x-b.x).forEach(({x,y,i},j)=>{
      const tx=300+(j-(centers.length-1)/2)*Math.min(100,516/(centers.length-1));
      shapes.push('<path d="M'+tx+' 38 L'+x+' '+y+'" fill="none" stroke="#657d9b" stroke-width="1.3"/>'+
                  '<circle cx="'+x+'" cy="'+y+'" r="3" fill="'+dark+'"/>');
      labels.push('<text x="'+tx+'" y="29" font-size="20" font-weight="550" text-anchor="middle" fill="'+dark+'">'+i+'</text>');
    });
    $("shape").innerHTML=shapes.join("")+labels.join("");
    $("shape").setAttribute("aria-label",d.name+" outline with "+d.faces.length+" numbered triangular cells");
  }
  function drawGraph(d,r){
    const g=d.adjacency,n=g.length;
    let pos=[];
    if(g.some(row=>row.length===3)){
      if(n!==4)throw Error("Unexpected tree layout");
      pos=[[102,113],[300,29],[498,113],[300,113]];
    }else{
      let u=g.findIndex(ns=>ns.length===1),p=-1;
      for(let j=0;j<n;j++){
        pos[u]=[52+(496*j)/(n-1),77];
        [p,u]=[u,g[u].find(v=>v!==p)];
      }
    }
    const shapes=[];
    for(const [u,v] of r.edges){
      const key=EditLab.edge(u,v),off=blocked.has(key);
      const taken=r.matched.some(e=>pair(e)===key);
      const a=pos[u],b=pos[v],x=(a[0]+b[0])/2,y=(a[1]+b[1])/2;
      const id=d.examples.findIndex(e=>pair(e)===key);
      shapes.push('<path d="M'+point(a)+' L'+point(b)+'" stroke="'+(off?rust:taken?blue:grey)+
                  '" stroke-width="'+(taken?9:off?3:4)+'" '+(off?'stroke-dasharray="6 4"':'')+'/>');
      if(off)shapes.push('<circle cx="'+x+'" cy="'+y+'" r="12" fill="white"/><path d="M'+(x-7)+' '+(y-7)+
        'l14 14m0 -14l-14 14" fill="none" stroke="'+rust+'" stroke-width="3.5" stroke-linecap="round"/>');
      if(id!==-1)shapes.push('<text font-size="20" font-weight="550" text-anchor="middle" x="'+
           (x+(a[0]===b[0]?-33:0))+'" y="'+(y+(a[0]===b[0]?7:-31))+'" fill="'+(off?rust:dark)+'">'+"AB"[id]+'</text>');
    }
    pos.forEach(([x,y],i)=>{
      const paid=r.cover.includes(i);
      shapes.push('<circle cx="'+x+'" cy="'+y+'" r="22" fill="'+(paid?dark:"white")+'" stroke="'+dark+'" stroke-width="2.5"/>'+
        '<text x="'+x+'" y="'+(y+7.5)+'" text-anchor="middle" font-size="22" font-weight="550" fill="'+(paid?"white":dark)+'">'+i+'</text>');
    });
    $("graph").innerHTML=shapes.join("");
    $("graph").setAttribute("aria-label","Shared sums "+(r.matched.map(expression).join(", ")||"none")+
      ". Blocked sums "+(r.forbidden.join(", ")||"none"));
  }
  function draw(){
    const d=lake(),weights=data.weights[head];
    report=EditLab.solve(d,[...blocked],weights);
    scenarios=presets.map(m=>EditLab.solve(d,scenario(m),weights));
    renderLake(d,report);drawGraph(d,report);
    label("n",d.faces.length+" cells");
    label("cost",report.minimum);
    label("blocks",blocked.size+" blocked");
    label("saving",report.direct+" direct · "+report.cover.length+" saved");
    $("reset").disabled=!blocked.size;
    for(const btn of $("keys").children)btn.setAttribute("aria-pressed",String(blocked.has(btn.dataset.key)));
    for(const btn of $("cases").children){
      const r=scenarios[+btn.dataset.id];
      btn.setAttribute("aria-pressed",String(r.forbidden.length===blocked.size&&r.forbidden.every(x=>blocked.has(x))));
      btn.querySelector("b").textContent=r.minimum;
      btn.querySelector("i span").style.width=100*r.minimum/r.direct+"%";
    }
    const delta=scenarios.map(r=>r.minimum-scenarios[0].minimum);
    const together=delta[3]-delta[1]-delta[2];
    label("finding",together>0?"Alone, each block is free. Together they cost one addition.":
      together<0?"Each block costs one addition on its own. Both together still cost only one.":
      "The third sum is a fallback. Block all three to lose the saving.");
    const k=report.cover.length,used=report.matched.map(expression);
    label("used",k?"Shared "+list(used.map(t=>"("+t+")")):"All sums computed separately");
    label("proof",k?(k===1?"Cell ":"Cells ")+list(report.cover)+(k===1?" touches":" touch")+
          " every allowed link. Each cell can serve one pair at most. This plan uses "+k+".":
          "All links are blocked. Each row must form its own sum.");
    label("bound",report.direct+" − "+k+" = "+report.minimum);
    label("bits",report.bits.join("  "));
    label("states",head?"The second model learned which inputs its predecessor confused. A 1 counts a saving.":
      "Two filter answers taught this model how to combine branches. A 0 counts a saving.");
    label("model-cost",report.minimum+" additions");
    [0,1].forEach(i=>$(i?"unlabeled":"supervised").setAttribute("aria-pressed",String(i===head)));
    $("save").disabled=false;
  }
  function refresh(){
    try{draw()}catch(e){$("save").disabled=true;onError(e)}
  }
  function change(){
    index=Number($("lake").value);
    blocked.clear();
    const d=lake();
    const r=EditLab.solve(d,[],data.weights[head]);
    $("keys").replaceChildren();
    for(const e of r.edges){
      const key=pair(e),i=d.examples.findIndex(t=>pair(t)===key);
      const b=el("button","",expression(e));
      b.dataset.key=key;
      if(i!==-1)b.prepend(el("span","","AB"[i]));
      b.setAttribute("aria-label","Block sum "+expression(e));
      b.addEventListener("click",()=>{if(blocked.has(key))blocked.delete(key);else blocked.add(key);refresh()});
      $("keys").append(b);
    }
    refresh();
  }
  data.lakes.forEach((d,i)=>$("lake").add(new Option(d.name,String(i))));
  ["None","A only","B only","A and B"].forEach((name,i)=>{
    const b=el("button","score");
    b.id="edit-case-"+i;b.dataset.id=String(i);
    const bar=el("i");bar.append(el("span"));
    b.append(el("span","",name),bar,el("b"));b.addEventListener("click",()=>select(i));
    $("cases").append(b);
  });
  $("lake").addEventListener("change",change);
  $("reset").addEventListener("click",()=>select(0));
  $("unlabeled").addEventListener("click",()=>{head=1;refresh()});
  $("supervised").addEventListener("click",()=>{head=0;refresh()});
  $("save").addEventListener("click",()=>save("lake-"+lake().id+"-proof.json",
    {lake:lake(),weights:data.weights[head],...report}));
  change();
}
