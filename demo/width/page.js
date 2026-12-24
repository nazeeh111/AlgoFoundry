"use strict";

(() => {
  const get = id => document.getElementById(id);
  const fmt = n => n.toLocaleString("en-US");
  const plural = (n, noun, many=noun+"s") => fmt(n) + " " + (n===1 ? noun : many);
  const min = 4, max = 2051, home = 1537;
  const height = n => parseInt(WidthHeights[n-min], 36);
  const clip = (n,lo,hi) => Math.max(lo, Math.min(n,hi));
  const points = ["left","middle","right"];
  const graph = get("chart");
  let n = home, last, timer, worker, revision = 0, coordinates;
  const set = (id,value) => { get(id).textContent = value; };

  function chart() {
    const width = Math.max(200, graph.clientWidth);
    const tall = graph.clientHeight;
    const length = width < 430 ? 17 : 33;
    const start = clip(n - (length-1)/2, min, max-length+1);
    const data = Array.from({length}, (_,i) => height(start+i));
    const low = Math.min(...data), high = Math.max(...data);
    const step = Math.max(1, Math.ceil((high-low+1)/5));
    const bottom = Math.max(0, Math.floor((low-1)/step)*step);
    const top = Math.ceil((high+1)/step)*step;
    const l = 30, r = width - 20, base = tall - 27;
    const x = i => l+(r-l)*i/(length-1);
    const y = h => base - (base-14)*(h-bottom)/(top-bottom);
    const coords = data.map((h,i) => x(i)+","+y(h));
    coordinates = {start,width,l,r,length};
    const items = [];
    for (let h=bottom; h<=top; h+=step) {
      items.push(`<path d="M${l} ${y(h)} H${r}" stroke="#e3eae9"/>
        <text x="${l-9}" y="${y(h)+4}" text-anchor="end">${h}</text>`);
    }
    const chosen = n-start, tick = width < 300 ? 8 : (width < 580 ? length-1 : (length-1)/4);
    for (let i=0; i<length; i++) {
      if (i===chosen || (!(i%tick) && Math.abs(x(i)-x(chosen))>45)) {
        items.push(`<text x="${x(i)}" y="${tall-6}" text-anchor="middle"
          class="${i===chosen ? 'hot' : ''}">${fmt(start+i)}</text>`);
      }
    }
    items.push(`<path d="M${l},${base} L${coords.join(" L")} L${r},${base} Z" fill="url(#fill)"/>
      <path d="M${x(chosen)} 14 V${base}" stroke="#419287" stroke-dasharray="3,3"/>
      <path d="M${coords.join(" L")}" stroke="#426c76" stroke-width="1.8" stroke-linejoin="round" fill="none"/>`);
    data.forEach((h,i) => {
      const active=i===chosen;
      items.push(`<circle cx="${x(i)}" cy="${y(h)}" r="${active ? 6.8 : 3.2}" fill="${active ? '#006d63' : '#426c76'}" stroke="white" stroke-width="${active ? 2 : 1}"/>`);
    });
    data.forEach((h,i) => {
      const dx=(r-l)/(length-1);
      items.push(`<rect class="hit" data-index="${i}" x="${x(i)-dx/2}" y="0" width="${dx}" height="${tall}" fill="transparent">
        <title>${fmt(start+i)} readings · ${plural(h,"bit")}</title></rect>`);
    });
    graph.innerHTML = `<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 ${width} ${tall}" aria-hidden="true">
      <defs><linearGradient id="fill" x1="0" y1="0" x2="0" y2="1">
      <stop offset="0%" stop-color="#70b5ac" stop-opacity=".36"/>
      <stop offset="100%" stop-color="#70b5ac" stop-opacity=".02"/></linearGradient></defs>
      ${items.join("")}</svg>`;
    graph.setAttribute("aria-label", "Minimum precision from "+fmt(start)+" to "+fmt(start+length-1)+
      " readings. Range "+low+" to "+high+" bits. Selected "+fmt(n)+" readings, "+plural(data[chosen],"bit")+".");
  }

  function neighbors() {
    const center = clip(n, min+1, max-1);
    points.forEach((id,i) => {
      const j=center+i-1, item=get(id);
      item.innerHTML=`<span>${fmt(j)} readings</span><b>${plural(height(j),"bit")}</b>`;
      item.setAttribute("aria-pressed", j===n);
      item.onclick=() => choose(j);
    });
    const diffs = [n-1,n+1].filter(j=>j>=min && j<=max).map(j => height(j)-height(n));
    if (diffs.length===2 && diffs[0]===diffs[1]) {
      const d=diffs[0];
      if (!d) return "Both neighboring widths use the same denominator.";
      return d>0 ? `Both neighbors need a denominator ${fmt(2**d)} times as large.`
        : `This denominator is ${fmt(2**(-d))} times as large as either neighbor’s.`;
    }
    const j = n===max ? n-1 : n+1, d=height(j)-height(n);
    return `${j>n?'Adding':'Removing'} one reading ${!d?'leaves the depth unchanged':
      (d>0?'raises':'lowers')+' the depth by '+plural(Math.abs(d),'bit')}.`;
  }

  function prove(show) {
    get("evidence").hidden=!show;
    get("prove").setAttribute("aria-expanded",show);
    set("prove", show ? "Hide proof" : "Try one bit less");
  }
  function fail(err) {
    set("status","Check failed");
    set("depth","–");
    set("error","No result certified. "+err.message);
    get("error").hidden=false;
    get("result").setAttribute("aria-busy",false);
  }
  function present(result, token) {
    if (token!==revision) return;
    const {certificate:c,audit:a,work} = result;
    if (c.width!==n || height(n)!==c.bits || !c.bits) {
      fail(Error("The solved depth does not agree with the chart."));
      return;
    }
    last=c;
    set("depth",c.bits);
    set("status","Verified for "+fmt(n)+" readings");
    set("gain",fmt(BigInt(a.gain)));
    set("noise",a.excessPPB>0 && a.excessPPB<1000 ? "< 0.0001%" :
      (a.excessPPB/1e7).toFixed(4).replace(/\.?0+$/,"")+"%");
    set("proof-title","Why "+plural(c.bits-1,"bit")+" cannot work");
    const limits=a.visited.filter(x=>x.stop).map(x=>Number(x.v)).sort((x,y)=>x-y);
    const inside=a.rows-2;
    const out=`At denominator ${fmt(BigInt(a.gain)/2n)}, even the best real second coefficient fails when the first integer is ${fmt(limits[0])} or ${fmt(limits[1])}. Convexity rules out everything farther away. `;
    set("exclusion",out+(inside===0?"There are no integers between them.":
      `For the remaining ${plural(inside,"row")}, the checker tested ${plural(a.integers,"integer pair")} at the weighted median. None passed.`));
    set("pair","("+c.integer.join(", ")+")");
    set("real","("+c.real.join(", ")+")");
    set("calculation",`The pair encodes all ${fmt(n)} coefficients. The solver used ${plural(work.queries,"rank query","rank queries")} and checked ${plural(work.tests,"candidate pair")}. A separate calculation expanded the filter, verified the real optimum at zero coefficients ${a.inactive.join(" and ")} and sorted the breakpoints for ${plural(a.rows,"row")}.`);
    set("command","python3 -I verification/missing.py width-"+n+".json");
    get("prove").disabled=false;
    get("download").disabled=false;
    get("result").setAttribute("aria-busy",false);
  }

  function compute(token) {
    const fallback = () => {
      if (token!==revision) return;
      try { present(WidthSolver.solve(n),token); } catch(e) { fail(e); }
    };
    if (location.protocol==="file:" || !globalThis.Worker) return fallback();
    try {
      if (!worker) {
        worker=new Worker("worker.js");
        worker.onmessage=({data}) => {
          if (data.token!==revision) return;
          if (data.error) fail(Error(data.error));
          else present(data.result,data.token);
        };
      }
      worker.onerror=e => {
        e.preventDefault();
        worker?.terminate();
        worker=null;
        fallback();
      };
      worker.postMessage({n,token});
    } catch(e) { fallback(); }
  }

  function choose(j) {
    if (!Number.isInteger(j) || j<min || j>max) return;
    n=j;
    last=null;
    const token = ++revision;
    clearTimeout(timer);
    get("count").value=n;
    get("width").value=n;
    get("back").disabled=n===min;
    get("forward").disabled=n===max;
    get("error").hidden=true;
    get("result").setAttribute("aria-busy",true);
    get("prove").disabled=true;
    get("download").disabled=true;
    prove(false);
    set("degree",fmt(n-3));
    set("comparison",neighbors());
    set("status","Checking "+fmt(n)+" readings…");
    for (const id of ["gain","noise","depth"]) set(id,"–");
    for (const el of document.querySelectorAll("[data-n]")) {
      el.setAttribute("aria-pressed", Number(el.dataset.n)===n);
    }
    chart();
    timer=setTimeout(()=>compute(token),55);
  }

  function law() {
    const r=Number(get("power").value);
    set("power-value",r);
    set("exponent",r);
    const bits=Array.from({length:9}, (_,i)=>WidthSolver.windowDepth(r,i-4));
    const peak=Math.max(...bits), low=bits.indexOf(Math.min(...bits));
    const distance=low-4, where=3n*(1n<<BigInt(r))+4n+BigInt(distance);
    get("period").innerHTML=bits.map((h,i) => `<div class="pole">
      <div class="barfield"><div style="height:${h*78/peak}%" class="barvalue${i===low?' low':''}"><b>${h}</b></div></div>
      <span>${i>4?'+':''}${i-4}</span></div>`).join("");
    get("period").setAttribute("aria-label","Bits for offsets −4 to +4 are "+bits.join(", ")+".");
    set("dip",`At ${fmt(where)} readings the minimum is ${bits[low]} bits. Both neighbors need ${bits[low-1]} bits.`);
  }

  get("power").oninput=law;
  get("home").onclick=()=>choose(home);
  get("back").onclick=()=>choose(n-1);
  get("forward").onclick=()=>choose(n+1);
  get("choose").onsubmit=e=>{e.preventDefault(); choose(get("count").valueAsNumber);};
  get("count").onchange=()=>choose(get("count").valueAsNumber);
  get("width").oninput=e=>choose(Number(e.target.value));
  document.querySelectorAll("[data-n]").forEach(el=>el.onclick=()=>choose(Number(el.dataset.n)));
  graph.onclick=e=>{
    const {width,l,r,length,start}=coordinates;
    const rect=graph.getBoundingClientRect();
    const pos=(e.clientX-rect.left)*width/rect.width;
    choose(start+clip(Math.round((pos-l)*(length-1)/(r-l)),0,length-1));
  };
  get("prove").onclick=()=>{
    prove(get("evidence").hidden);
    if (!get("evidence").hidden) get("evidence").scrollIntoView({block:"nearest"});
  };
  get("download").onclick=()=>{
    if (!last || last.width!==n) return;
    const link=document.createElement("a");
    link.download="width-"+n+".json";
    link.href=URL.createObjectURL(new Blob([JSON.stringify(last,null,2)+"\n"],{type:"application/json"}));
    document.body.appendChild(link);
    link.click();
    link.remove();
    setTimeout(()=>URL.revokeObjectURL(link.href),10000);
  };
  if (globalThis.ResizeObserver) new ResizeObserver(chart).observe(graph);
  else window.addEventListener("resize",chart);
  choose(home);
  law();
})();
