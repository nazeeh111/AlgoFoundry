(function () {
  "use strict";
  const $ = id => document.getElementById(id);
  const fmt = n => n.toLocaleString("en-US");
  const scale=["#ffb453","#f7e6a4","#bce2b8","#77cbb0","#39a799","#147c84","#175b70","#153f59","#102c41"];
  const mode = {index:0,hidden:false,wide:false};
  const map=$("map"), svg=$("guides");
  let grid, active, reference, shown, cases, x=0, y=0, bounds, receipt, rivalX, rivalY;

  function fail(error) {
    $("error").hidden=false;
    $("error").textContent="The local check stopped. "+error.message;
  }
  function point(a,b) {
    x=Math.min(65535,Math.max(0,Math.round(a)));
    y=Math.min(65535,Math.max(0,Math.round(b)));
    $("x").value=x;
    $("y").value=y;
    const ix=grid.location(x,y);
    const value=active.cost[ix];
    const unknown=grid.tasks.length-active.resolved[ix];
    $("detail").textContent=fmt(value)+" failures"+(unknown ? " · "+fmt(unknown)+" unresolved" :
      value===shown.least ? " · Best score" : " · "+fmt(value-shown.least)+" above best");
    markers();
  }

  function ticks(low,high,k) {
    const span=(high-low)/k;
    const unit=10**Math.floor(Math.log10(span));
    const step=[1,2,2.5,5,10].find(n=>n*unit>=span)*unit;
    const labels=[];
    for(let v=Math.ceil(low/step)*step;v<=high;v+=step) labels.push(v);
    return labels;
  }

  function plot() {
    if(!active) return;
    const {x:a,y:b}=reference.first;
    const u=rivalX,v=rivalY;
    const minX=0,maxX=mode.wide?65536:Math.max(1500,Math.ceil((Math.max(a,u)+180)/250)*250);
    const pad=Math.max(950,Math.abs(b-v)*.16);
    const minY=mode.wide?0:Math.max(0,Math.floor((Math.min(b,v)-pad)/500)*500);
    const maxY=mode.wide?65536:Math.min(65536,Math.ceil((Math.max(b,v)+pad)/500)*500);
    bounds={minX,minY,maxX,maxY};
    const factor=Math.min(window.devicePixelRatio||1,2);
    const w=map.width=Math.round(map.clientWidth*factor);
    const h=map.height=Math.round(map.clientHeight*factor);
    if(!w || !h) return;
    const ctx=map.getContext("2d",{alpha:false});
    const img=ctx.createImageData(w,h), pixels=img.data;
    const range=mode.wide?[0,1,3,6,9,12,15,19]:[0,1,2,3,4,5,6,8];
    const colors=scale.map(c=>[1,3,5].map(i=>parseInt(c.slice(i,i+2),16)));
    const colorsByCost=Array.from({length:2*grid.tasks.length+1},(_,k)=>{
      const i=range.findIndex(b=>k-shown.least<=b);
      return colors[i<0?colors.length-1:i];
    });
    const cols=Array.from({length:w},(_,j)=>grid.location(minX+(j+.5)*(maxX-minX)/w,0));
    let pos=0;
    for(let row=0;row<h;row++) {
      const offset=grid.location(0,maxY-(row+.5)*(maxY-minY)/h);
      for(let col=0;col<w;col++){
        const c=colorsByCost[active.cost[cols[col]+offset]];
        pixels[pos++]=c[0]; pixels[pos++]=c[1]; pixels[pos++]=c[2]; pixels[pos++]=255;
      }
    }
    ctx.putImageData(img,0,0);
    markers();
  }

  function markers() {
    if(!bounds) return;
    const {minX,minY,maxX,maxY}=bounds;
    const w=map.clientWidth,h=map.clientHeight;
    const l=map.offsetLeft,t=map.offsetTop;
    const tx=u=>l+(u-minX)*w/(maxX-minX);
    const ty=v=>t+(maxY-v)*h/(maxY-minY);
    const u=rivalX,v=rivalY;
    const fragments=[];
    const labels=(value)=>mode.wide && value>=10000?value/1000+"k":fmt(value);
    for(const q of ticks(minX,maxX,w<380?4:7)) {
      const place=tx(q);
      fragments.push('<text x="'+place+'" y="'+(t+h+19)+'" text-anchor="'+
       (place>l+w-14?"end":"middle")+'" class="tick">'+labels(q)+'</text>');
    }
    for(const q of ticks(minY,maxY,5)) {
      fragments.push('<text x="'+(l-8)+'" y="'+(ty(q)+3)+'" text-anchor="end" class="tick">'+labels(q)+'</text>');
    }
    const rx=tx(u+.5),ry=ty(v+.5);
    const win=reference.first;
    const wx=tx((win.x+win.endX+1)/2),wy=ty((win.y+win.endY+1)/2);
    function pin(x0,y0,title,bright) {
      const sign=x0>l+w*.58?-1:1;
      const dy=y0>t+h*.6?-31:31;
      const width=title.length*6.7+19;
      const dx=x0+sign*18;
      const left=Math.max(l+1,Math.min(l+w-width-1,sign===1?dx:dx-width));
      const color=bright?"#ffbf6c":"#fff";
      fragments.push('<path d="M'+x0+' '+y0+' L'+dx+' '+(y0+dy)+'" stroke="#102c40" fill="none" stroke-width="1.35"/>',
        '<circle cx="'+x0+'" cy="'+y0+'" r="6" fill="'+color+'" stroke="#102c40" stroke-width="2.3"/>',
        '<rect x="'+left+'" y="'+(y0+dy-12)+'" rx="4" width="'+width+'" height="24" fill="'+color+'" stroke="#153345"/>',
        '<text x="'+(left+width/2)+'" y="'+(y0+dy+4)+'" text-anchor="middle" class="pin" fill="#102c40">'+title+'</text>');
    }
    if(!mode.wide && (Math.abs(rx-wx)>173 || Math.abs(ry-wy)>90)) {
      pin(wx,wy,reference.least===shown.least?"Winner":"Former best",true);
    }
    pin(rx,ry,mode.hidden?(shown.least<reference.least?"New best":"New tie"):"Rival",false);
    const X=tx(x+.5),Y=ty(y+.5);
    if(x>=minX && x<maxX && y>=minY && y<maxY && (x!==u || y!==v)){
      fragments.push('<path stroke="#fff" stroke-width="1.5" stroke-dasharray="3 3" d="M'+l+' '+Y+'H'+(l+w)+' M'+X+' '+t+'V'+(t+h)+'"/>',
        '<circle cx="'+X+'" cy="'+Y+'" r="4.5" fill="#102e43" stroke="white" stroke-width="2"/>');
    }
    svg.innerHTML=fragments.join("");
  }

  function update() {
    const [i,id,skip,u,v]=cases[mode.index],t=grid.tasks[i];
    const code=evidenceEngine.path(id);
    const base=grid.field(skip);
    reference=grid.summarize(base);
    const removed=grid.field(skip,i,id), after=grid.summarize(removed);
    const index=grid.location(u,v);
    if (removed.cost[index]===after.least && removed.resolved[index]!==grid.tasks.length) {
      rivalX=u; rivalY=v;
    } else {
      const replacement=grid.cell(after.winners.find(k=>removed.resolved[k]!==grid.tasks.length));
      rivalX=Math.floor((replacement.x+replacement.endX)/2);
      rivalY=Math.floor((replacement.y+replacement.endY)/2);
    }
    active=mode.hidden?removed:base;
    shown=mode.hidden?after:reference;
    const gap=base.cost[grid.location(rivalX,rivalY)]-reference.least;
    $("step").textContent="Failure "+String(mode.index+1).padStart(2,"0")+" / "+cases.length;
    $("task").textContent="Task "+t.name;
    $("path").replaceChildren(...Array.from(code,c=>{
      const digit=document.createElement("span");
      digit.textContent=c;
      if(c==="1")digit.className="alt";
      return digit;
    }));
    $("path").setAttribute("aria-label","Path "+Array.from(code).join(" "));
    $("price").textContent=fmt(BigInt(t.seen.get(id)));
    $("cap").textContent=fmt(t.cap);
    $("status").textContent=mode.hidden?"1,271 results · Unresolved":"1,272 results · Settled";
    $("count").textContent=fmt(shown.count);
    $("count-label").textContent=mode.hidden?"possible winning pairs":"winning weight pairs";
    $("effect").textContent=mode.hidden?
      fmt(shown.unresolved)+" apparent winners now depend on missing evidence. Restore the failure to exclude them.":
      "The rival has at least "+gap+" more "+(gap===1?"failure":"failures")+
      " than the best score of "+shown.least+".";
    $("scope-key").textContent="Omitted task · "+grid.tasks[skip].name;
    $("scope-body").textContent="This comparison leaves out one training task. Hiding a result changes the evidence for a different task.";
    $("toggle").textContent=mode.hidden?"Restore this result":"Hide this result";
    $("toggle").setAttribute("aria-pressed",String(mode.hidden));
    $("toggle").disabled=false;
    document.querySelector("aside").classList.toggle("warning",mode.hidden);
    $("focus").setAttribute("aria-pressed",String(!mode.wide));
    $("full").setAttribute("aria-pressed",String(mode.wide));
    plot();
    point(rivalX,rivalY);
  }

  function verify() {
    $("check").disabled=true;
    $("progress").textContent="Checking all fits…";
    setTimeout(()=>{
      try {
        const r=receipt=grid.audit();
        $("progress").textContent=fmt(r.fits)+" fits verified";
        $("proof-numbers").textContent="All "+fmt(r.labels)+" recorded trials settle "+fmt(r.fits)+
          " fits. Across them, "+fmt(r.pairs)+" distinct weight pairs win at least once. Those winners use "+
          fmt(r.union)+" different trials.";
        $("lower-numbers").textContent="With "+r.auditLabels+" extra checks, "+evidenceData.rivals.length+
          " rival settings require "+fmt(r.demand)+" weighted units of evidence. All tasks together supply at most "+
          fmt(r.surplus)+" plus "+r.price+" per trial beyond those "+r.union+". That requires at least "+r.more+
          " more trials, for a minimum of "+fmt(r.union+r.more)+".";
        $("receipt").hidden=false;
        $("check").textContent="Run again";
      } catch(error) {
        $("progress").textContent="Check failed";
        fail(error);
      } finally { $("check").disabled=false; }
    },20);
  }

  function init() {
    grid=evidenceEngine.indexGrid(evidenceData);
    cases=evidenceData.examples;
    $("scale").innerHTML=scale.map(c=>'<i style="background:'+c+'"></i>').join("");
    $("composition").innerHTML=Array.from({length:1272},(_,i)=>
        '<i class="'+(i<870?"c1":i<888?"c2":"c3")+'"></i>').join("");
    $("toggle").onclick=()=>{mode.hidden=!mode.hidden;update();};
    function cycle(step) {
      mode.index=(mode.index+step+cases.length)%cases.length;
      mode.wide=mode.hidden=false;
      update();
    }
    $("next").onclick=()=>cycle(1);
    $("back").onclick=()=>cycle(-1);
    $("focus").onclick=()=>{mode.wide=false;update();};
    $("full").onclick=()=>{mode.wide=true;update();};
    $("jump").onclick=()=>{
      mode.wide=false;update();
      if (map.getBoundingClientRect().top<0) $("plot").scrollIntoView({block:"center"});
    };
    map.addEventListener("pointerdown",event=>{
      const r=map.getBoundingClientRect(), {minX,minY,maxX,maxY}=bounds;
      point(minX+Math.floor((maxX-minX)*(event.clientX-r.left)/r.width),
            maxY-1-Math.floor((maxY-minY)*(event.clientY-r.top)/r.height));
    });
    for(const id of ["x","y"]) {
      const apply=()=>{
        const a=$("x").valueAsNumber,b=$("y").valueAsNumber;
        if(!Number.isFinite(a) || !Number.isFinite(b)) return point(x,y);
        if(a<bounds.minX || a>=bounds.maxX || b<bounds.minY || b>=bounds.maxY){
          mode.wide=true;update();
        }
        point(a,b);
      };
      $(id).onchange=apply;
      $(id).onkeydown=e=>{if(e.key==="Enter")apply();};
    }
    $("check").onclick=verify;
    $("download").onclick=()=>{
      const a=document.createElement("a");
      a.download="evidence-check.json";
      a.href=URL.createObjectURL(new Blob([JSON.stringify(receipt,null,2)+"\n"],{type:"application/json"}));
      a.click();
      setTimeout(()=>URL.revokeObjectURL(a.href),1000);
    };
    new ResizeObserver(plot).observe(map);
    update();
  }
  try { init(); } catch(error) { fail(error); }
})();
