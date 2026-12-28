/* All diagrams and probe prices are calculated locally from the same finite set. */
(() => {
  "use strict";
  const $ = name => document.getElementById(name);
  const text = (key,value) => { $(key).textContent=value; };
  const n = x => x.toLocaleString("en-US");
  const dim = p => n(p.width)+" × "+n(p.height);
  const same = (x,y) => x.a===y.a && x.b===y.b;
  const press = (key,b) => $(key).setAttribute("aria-pressed",String(b));
  const point = (x,y) => x+"-"+y;
  const svgNS = "http://www.w3.org/2000/svg";
  let s, strict=true, level=1, focusProbe=0;
  const labels = {left:"Wider",right:"Taller"};
  const tip = "Point at a tile or use the arrow keys inside a diagram.";
  function plot(side,layout) {
    const host=$(side+"-plot"), {width,height,padding,entries}=layout;
    const {markup,scaled,ox,oy,tileW,tileH,cols,atX,atY}=tileFigure(s,side,layout);
    host.classList.toggle("scaled",scaled);
    const canvas=document.createElementNS(svgNS,"svg");
    set(canvas,{viewBox:"0 0 462 268",tabindex:0,role:"img",
      "aria-label":labels[side]+" first. "+n(entries)+" tiles of "+dim(layout)+", "+
        n(padding)+" padding slots. Arrow keys move between tiles."});
    canvas.innerHTML=markup;
    host.replaceChildren(canvas);
    let a=0,b=0;
    const cursor=canvas.querySelector(".cursor");
    function mark(i,j) {
      a=Math.max(0,Math.min(cols.length-1,i));
      b=Math.max(0,Math.min(cols[a]-1,j));
      const mass=TileLab.occupied(s.runs,width,height,a*width,b*height);
      set(cursor,{x:atX(a*width),y:atY((b+1)*height),width:tileW,height:tileH,visibility:"visible"});
      text("detail",labels[side]+" · tile ("+a+", "+b+") · "+n(mass)+" occupied, "+
        n(width*height-mass)+" padding");
    }
    function hide() {
      cursor.setAttribute("visibility","hidden");
      text("detail",tip);
    }
    function inspect(event) {
      const p=new DOMPoint(event.clientX,event.clientY).matrixTransform(canvas.getScreenCTM().inverse());
      const i=Math.floor((p.x-ox)/tileW),j=Math.floor((oy-p.y)/tileH);
      if(i>=0 && i<cols.length && j>=0 && j<cols[i]) mark(i,j);
      else hide();
    }
    canvas.addEventListener("pointermove",inspect);
    canvas.addEventListener("pointerdown",inspect);
    canvas.addEventListener("pointerleave",e=>{if(e.pointerType==="mouse") hide();});
    canvas.addEventListener("blur",hide);
    canvas.addEventListener("focus",()=>mark(a,b));
    canvas.addEventListener("keydown",e=>{
      const move={ArrowLeft:[-1,0],ArrowRight:[1,0],ArrowDown:[0,-1],ArrowUp:[0,1]}[e.key];
      if(move){ e.preventDefault();mark(a+move[0],b+move[1]); }
    });
    text(side+"-count",n(entries));
    text(side+"-dim",dim(layout)+" tile");
    text(side+"-usage",n(layout.slots)+" / "+n(s.capacity)+" slots");
    $(side+"-full").style.width=100*s.points/s.capacity+"%";
    $(side+"-extra").style.width=100*padding/s.capacity+"%";
  }

  function drawRoute() {
    const end=s.best.b, last=level===end;
    const left=s.greedy, right=s.route[level];
    plot("left",left);plot("right",right);
    text("detail",tip);
    text("occupied",n(s.points)+" cells");
    text("left-step",strict?"Greedy · unique choice":"Greedy · width wins tie");
    text("right-step",last?"Exact optimum":"Doubling "+level+" of "+end);
    text("advance",last?"First move":"Next step →");
    $("previous").disabled=level===1;
    for(const btn of $("route").children) btn.setAttribute("aria-pressed",String(Number(btn.value)===level));
    if(level===1) {
      const difference=right.entries-left.entries;
      text("gap",difference?"1":"Tie");
      text("gap-caption",difference?"entry saved":"on entry count");
      text("verdict",difference?"Wider looks better on the first move.":"Either first move looks equally good.");
      text("why","Now try growing the wider tile. Going to 4 × 1 needs "+n(s.stuck[0].slots)+
        " slots. Even 2 × 2 needs "+n(s.stuck[1].slots)+". Both exceed "+n(s.capacity)+".");
    } else {
      const ratio=left.entries/right.entries;
      let display=ratio.toLocaleString("en-US",{maximumFractionDigits:3});
      if(Number(ratio.toFixed(3))!==ratio) display="≈"+display;
      text("gap",display+"×");
      text("gap-caption","as many entries");
      text("verdict",last?"Wider gets stuck. Taller reaches the optimum.":"Only the taller route can keep growing.");
      const lead=strict?"The first move saved one entry. ":"Breaking the tie in favor of width was costly. ";
      text("why",lead+"The wider layout now needs "+n(left.entries-right.entries)+
        " more than the "+dim(right)+" layout. Both hold the same "+n(s.points)+" cells.");
    }
  }

  function select(p,focus=false) {
    const grid=$("grid");
    const old=grid.querySelector('[aria-pressed="true"]');
    if(old){old.tabIndex=-1;old.setAttribute("aria-pressed","false");}
    const chosen=$("q-"+point(p.a,p.b));
    chosen.tabIndex=0;chosen.setAttribute("aria-pressed","true");
    if(focus) chosen.focus({preventScroll:true});
    focusProbe=s.boundary.findIndex(x=>same(x,p));
    const best=same(s.best,p);
    const last=focusProbe===s.boundary.length-1;
    const over=Math.abs(s.capacity-p.slots);
    text("probe",focusProbe<0?"Extra check":("Probe "+(focusProbe+1)+" / "+s.boundary.length));
    text("fit",best?"Best layout":p.fits?"Fits":"Over budget");
    $("fit").dataset.fit=p.fits?"yes":"no";
    text("pair",dim(p));
    text("entries",n(p.entries));
    text("area",n(p.width*p.height));
    text("slots",n(p.slots));
    text("balance-name",p.fits?"Slots left":"Excess slots");
    text("balance",n(over));
    const msg=p.fits?"It fits. No shorter tile at this width can improve the entry count.":
      "It costs too much. Every wider tile at this height is also over budget.";
    text("consequence",msg+(last?" The walk ends here.":focusProbe<0?" The walk skips this pair.":
      p.fits?" Try twice the width.":" Halve the height."));
    text("next-probe",focusProbe<0?"Start walk →":last?"Restart ↻":"Next probe →");
    $("prev-probe").disabled=focusProbe<=0;
    $("best").disabled=best;
  }

  function drawGrid() {
    const host=$("grid"), fragment=document.createDocumentFragment();
    const size=s.bits+1;
    host.style.setProperty("--edge",size);
    host.style.setProperty("--type",size>14?"10px":"12px");
    host.style.setProperty("--small",size>=14?"8px":"10px");
    const label=v=>{ const node=document.createElement("span");node.textContent=v;fragment.append(node); };
    for(const p of s.all) {
      if(p.a===0) label(p.b);
      const index=s.boundary.findIndex(x=>same(x,p));
      const btn=document.createElement("button");
      btn.id="q-"+point(p.a,p.b);
      btn.className=(index>=0?"probe ":"")+(p.fits?"ok":"fail");
      btn.title=dim(p)+" · "+n(p.slots)+" slots";
      btn.tabIndex=-1;
      btn.setAttribute("aria-label",btn.title+(p.fits?", fits":", over budget")+
        (index<0?"":", probe "+(index+1)));
      btn.setAttribute("aria-pressed","false");
      btn.textContent=index>=0?index+1:"";
      btn.onclick=()=>select(p);
      btn.onkeydown=e=>{
        const move={ArrowLeft:[-1,0],ArrowRight:[1,0],ArrowUp:[0,1],ArrowDown:[0,-1]}[e.key];
        if(move) {
          e.preventDefault();
          const q=s.all.find(q=>q.a===p.a+move[0] && q.b===p.b+move[1]);
          if(q) select(q,true);
        }
      };
      fragment.append(btn);
    }
    label("");
    for(let k=0;k<size;k++) label(k);
    host.replaceChildren(fragment);
    select(s.best);
    text("proof-count","The boundary walk tests "+s.boundary.length+" of "+n(s.all.length)+
      " size pairs. We separately checked them all. Exactly "+s.feasible.length+" fit. None uses fewer than "+
      n(s.best.entries)+" entries.");
  }

  function refresh() {
    s=TileLab.scenario(Number($("bits").value),strict);
    level=s.best.b;
    press("strict",strict);press("tie",!strict);
    $("less").disabled=s.bits===5;$("more").disabled=s.bits===17;
    text("budget",n(s.capacity));
    $("bits").setAttribute("aria-valuetext",n(s.capacity)+" slots");
    const buttons=[];
    for(let j=1;j<s.route.length;j++) {
      const btn=document.createElement("button");
      btn.textContent=dim(s.route[j]);
      btn.value=j;
      btn.onclick=()=>{level=j;drawRoute();};
      buttons.push(btn);
    }
    $("route").replaceChildren(...buttons);
    drawRoute();drawGrid();
  }

  function moveTo(bits) {
    $("bits").value=bits;
    refresh();
  }
  $("bits").oninput=refresh;
  $("less").onclick=()=>moveTo(s.bits-1);
  $("more").onclick=()=>moveTo(s.bits+1);
  $("strict").onclick=()=>{strict=true;refresh();};
  $("tie").onclick=()=>{strict=false;refresh();};
  $("large").onclick=()=>{strict=false;moveTo(15);};
  $("advance").onclick=()=>{level=level===s.best.b?1:level+1;drawRoute();};
  $("previous").onclick=()=>{level=Math.max(1,level-1);drawRoute();};
  $("best").onclick=()=>select(s.best);
  $("prev-probe").onclick=()=>select(s.boundary[Math.max(0,focusProbe-1)]);
  $("next-probe").onclick=()=>select(s.boundary[(focusProbe+1)%s.boundary.length]);
  $("save").onclick=()=>{
    const blob=new Blob([JSON.stringify(s,null,2)+"\n"],{type:"application/json"});
    const link=document.createElement("a");
    link.download="tiles-"+s.capacity+(strict?"-unique":"-tie")+".json";
    link.href=URL.createObjectURL(blob);
    link.click();
    setTimeout(()=>URL.revokeObjectURL(link.href),10000);
  };
  try { refresh(); }
  catch(e) { $("fault").hidden=false;text("fault","The local check failed. "+e.message); throw e; }
})();
