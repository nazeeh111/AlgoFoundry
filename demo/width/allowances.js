"use strict";
(()=>{
  const $=id=>document.getElementById(id);
  const set=(id,v)=>{$(id).textContent=v;};
  const floor=9996n*10n**16n,ceil=10n**20n;
  const fmt=x=>x.toLocaleString("en-US");
  let report=null;
  let near=false;
  const section=$("tolerance");
  const percent=WidthContrast.percent;
  function makePlot(answer) {
    const plot=$("available");
    const fragment=document.createDocumentFragment();
    const states=new Map(report.stops.map((s,i)=>[s.depth,i]));
    for(let depth=102;depth<=121;depth++) {
      const enabled=states.has(depth);
      const mark=document.createElement(enabled?"button":"span");
      mark.className="bit-step";
      const selected=depth===answer;
      mark.textContent=depth;
      if (enabled) {
        const i=states.get(depth);
        mark.setAttribute("aria-label","Choose "+depth+" bits, "+report.stops[i].allowance+"% allowance");
        mark.setAttribute("aria-pressed",selected);
        mark.addEventListener("click",()=>{
          choose(i);
          plot.querySelector('[aria-pressed="true"]').focus({preventScroll:true});
        });
      } else {
        mark.setAttribute("aria-label",depth+" bits never minimal");
      }
      fragment.appendChild(mark);
    }
    plot.replaceChildren(fragment);
  }
  function show(units,fromSlider=false) {
    const option=percent(units);
    const {depth:result,interval}=WidthContrast.locate(report,units);
    const idx=report.stops.findIndex(s=>s.depth===result);
    set("control-message","");
    set("tight-depth",result??"–");
    set("tight-ratio",result===null?"The allowance intersects the proof interval. No exact depth is displayed.":
       result===102?"The smallest denominator in this range.":
       fmt(2n**BigInt(result-102))+" times the denominator at 1% excess.");
    set("relative-cap",option+"%");
    if(!fromSlider) $("tier").value=idx<0?0:idx;
    const exact=idx>=0 && units===report.stops[idx].units;
    $("tier").setAttribute("aria-valuetext",exact?option+" percent, "+result+" bits":"Custom allowance");
    set("tier-label",exact?"Setting "+(idx+1)+" of "+report.stops.length:"Custom input");
    if(fromSlider)$("cap").value=option;
    for(const el of section.querySelectorAll("[data-cap]"))el.setAttribute("aria-pressed",units===BigInt(el.dataset.cap));
    if(result===null) {
      set("bracket","The checked interval is "+percent(interval[0])+"% to "+percent(interval[1])+"%. Choose a setting outside that interval.");
    }else{
      const previous=report.levels[result-102];
      set("bracket",result===102?"Every filter at 101 bits has at least "+percent(previous.bounds[0])+"% excess.":
          "At "+(result-1)+" bits the best filter has at least "+percent(previous.bounds[0])+"% excess.");
    }
    makePlot(result);
  }
  function choose(index) {
    if(!report)return;
    $("tier").value=index;
    show(report.stops[index].units,true);
  }
  function apply(){
    const units=WidthContrast.input($("cap").value);
    if(units===null) {
      set("control-message","Enter 0.9996 to 1, with up to 20 decimal places.");
      return;
    }
    show(units);
  }
  function fail(message){
    section.setAttribute("aria-busy","false");
    set("fixed-status","Check failed");
    set("control-message",message);
  }
  function ready(r) {
    if(!r || r.width!==281474976713251n || r.stops.length!==11 || r.stops[0].units!==ceil ||
       r.stops.at(-1).units!==floor) return fail("The recovered thresholds disagree with the study.");
    report=r;
    section.setAttribute("aria-busy","false");
    set("fixed-status","All 20 depths checked locally");
    for(const el of section.querySelectorAll("input,button"))el.disabled=false;
    $("tier").max=r.stops.length-1;
    $("tier").oninput=()=>choose(Number($("tier").value));
    $("cap-select").onsubmit=e=>{e.preventDefault();apply();};
    for(const el of section.querySelectorAll("[data-cap]")){
      el.onclick=()=>choose(r.stops.findIndex(t=>t.units===BigInt(el.dataset.cap)));
    }
    $("fixed-download").onclick=()=>{
      const a=document.createElement("a");
      a.href=URL.createObjectURL(new Blob([WidthRecord],{type:"application/json"}));
      a.download="staircase.json";
      document.body.appendChild(a);
      a.click();a.remove();
      setTimeout(()=>URL.revokeObjectURL(a.href),10000);
    };
    choose(10);
  }
  function prepare() {
    if(near)return;
    near=true;
    set("fixed-status","Checking the signed inequalities…");
    function local(){
      try {ready(WidthContrast.audit(WidthRecord));}
      catch(e){fail(e.message);}
    }
    if(location.protocol==="file:" || !globalThis.Worker) return setTimeout(local,10);
    try{
      const worker=new Worker("contrast-worker.js");
      worker.onmessage=({data})=>{
        worker.terminate();
        if(data.error)fail(data.error);
        else ready(data.report);
      };
      worker.onerror=e=>{e.preventDefault();worker.terminate();local();};
      worker.postMessage(WidthRecord);
    }catch(e){local();}
  }
  if(globalThis.IntersectionObserver){
    const observer=new IntersectionObserver(entries=>{
      if(entries.some(e=>e.isIntersecting)){observer.disconnect();prepare();}
    },{rootMargin:"400px"});
    observer.observe(section);
  }else prepare();
})();
