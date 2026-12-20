"use strict";
(() => {
  const $=id=>document.getElementById(id), put=(id,x)=>{$(id).textContent=String(x);};
  const data=precisionData,lab=precisionLab, num=lab.number;
  const list=[["768","Final policy"],["0","Initialization"],["512","Middle policy"],["mrv-span","Narrowest first"],["corner","Corner rule"],["tail","Misalignment"]];
  const format=(value,places=4)=>Number(value.toFixed(places)).toLocaleString("en-US",{maximumFractionDigits:places});
  const signed=x=>(x>0?"+":"")+format(x);
  let key="next",policy="768",pool={},run,site=0,mode="worst",direction=1,selected=0,changed=false;
  let clean=[],readings=[],offsets=[],measured,baseline;
  function protect(fn) {
    return event=>{
      try {
        $("error").hidden=true;
        fn(event);
      } catch(e) {
        $("error").hidden=false;
        put("error",e.message);
        $("error").scrollIntoView({block:"nearest"});
        console.error(e);
      }
    };
  }
  function button(text,onClick) {
    const el=document.createElement("button");
    el.textContent=text;
    el.addEventListener("click",protect(onClick));
    return el;
  }
  function renderChart() {
    if(!run) return;
    const root=$("chart"), {n,numerator:x,bits}=run.certificate;
    const w=Math.max(260,Math.round(root.clientWidth)),compact=w<480, derivative=key==="derivative";
    const h=compact?287:345, left=compact?35:45,right=w-(compact?14:25);
    const gap=(right-left)/(n+(key==="next"?1:0));
    const cx=i=>left+gap*(derivative?i:n-i);
    const labels=Array.from({length:n+1},(_,j)=>derivative?j:n-j);
    const future=key==="next"?[baseline,measured]:[];
    const raw=[...readings,...clean,...future];
    const low=Math.min(...raw),high=Math.max(...raw);
    const blanks=high-low;
    const step=10**Math.floor(Math.log10(Math.max(1,blanks/3)));
    const tick=([1,2,5,10].find(x=>x*step>=blanks/4)||10)*step;
    const lo=tick*Math.floor(low/tick),hi=tick*Math.ceil(high/tick);
    const y=v=>20+(hi-v)/(hi-lo||1)*(compact?103:133);
    const mid=compact?211:249, amp=compact?48:59, peak=Math.max(...x.map(Math.abs));
    const width=Math.min(30,gap*.59);
    let svg='<svg xmlns="http://www.w3.org/2000/svg" width="'+w+'" height="'+h+'" viewBox="0 0 '+w+' '+h+'" role="img" aria-label="Clean and perturbed observations above the signed filter weights. Use the sample controls below to inspect any value.">';
    const label=(px,py,text,cls="",anchor="end")=>'<text x="'+px+'" y="'+py+'" text-anchor="'+anchor+'" class="'+cls+'">'+text+'</text>';
    const line=(x1,y1,x2,y2,color,size=1,attrs="")=>'<line x1="'+x1+'" x2="'+x2+'" y1="'+y1+'" y2="'+y2+'" stroke="'+color+'" stroke-width="'+size+'" '+attrs+'/>';
    const dot=(x,y,r,fill,stroke)=>'<circle cx="'+x+'" cy="'+y+'" r="'+r+'" fill="'+fill+'" stroke="'+stroke+'" stroke-width="1.7"/>';
    const path=(values,color,dash="",size=2)=>'<polyline points="'+labels.map(i=>cx(i)+','+y(values[i])).join(" ")+'" stroke="'+color+'" stroke-width="'+size+'" stroke-linejoin="round" stroke-linecap="round" fill="none" stroke-dasharray="'+dash+'"/>';
    for(let tickValue=lo;tickValue<=hi;tickValue+=tick) {
      svg+=line(left-4,y(tickValue),right,y(tickValue),"var(--line)");
      svg+=label(left-10,y(tickValue)+4,Math.abs(tickValue)>=1000?(tickValue/1000)+"k":tickValue);
    }
    svg+='<rect x="'+(cx(site)-width*.72)+'" y="7" width="'+width*1.44+'" height="'+(h-30)+'" rx="4" fill="var(--accent)" opacity=".075"/>';
    svg+=path(clean,"var(--clean)","4 4",1.5);
    if(key==="next") {
      svg+=line(cx(0),y(clean[0]),cx(-1),y(baseline),"var(--clean)",1.5,'stroke-dasharray="3 3"');
      svg+=line(cx(0),y(readings[0]),cx(-1),y(measured),"var(--noise)",2,'stroke-dasharray="4 4"');
      svg+=dot(cx(-1),y(baseline),4,"var(--panel)","var(--clean)");
      svg+=dot(cx(-1),y(measured),5,"var(--noise)","var(--panel)");
      svg+=label(cx(-1)+5,Math.max(12,Math.min(y(baseline),y(measured))-11),"Next");
    }
    svg+=path(readings,"var(--noise)");
    svg+=label(6,compact?157:184,"Signed weights","graph-label","start");
    svg+=label(right,compact?157:184,"÷ "+2**bits);
    svg+=line(left-4,mid,right,mid,"var(--clean)");
    svg+=label(left-11,mid+4,"0");
    for(const i of labels) {
      const pos=cx(i),bar=amp*Math.abs(x[i])/peak,color=x[i]<0?"var(--negative)":"var(--accent)";
      svg+=line(pos,y(clean[i]),pos,y(readings[i]),"var(--noise)",1.5);
      svg+=dot(pos,y(clean[i]),i===site?5:3.8,"var(--panel)","var(--clean)");
      svg+=dot(pos,y(readings[i]),i===site?5:3.8,"var(--noise)","var(--panel)");
      svg+='<rect x="'+(pos-width/2)+'" y="'+(mid-(x[i]>=0?bar:0))+'" width="'+width+'" height="'+Math.max(1,bar)+'" rx="2" fill="'+color+'" opacity="'+(site===i?1:.84)+'"/>';
      if(!compact&&bar>10)svg+=label(pos,mid+(x[i]<0?bar+14:-bar-6),x[i],"","middle");
      if(!compact||n<=11||!(i%2)) svg+=label(pos,h-4,i,"","middle");
      const x0=Math.max(0,pos-gap*.48), x1=Math.min(w,pos+gap*.48);
      svg+='<g data-site="'+i+'" class="point"><title>Reading '+i+', weight '+x[i]+' / '+2**bits+'</title><rect x="'+x0+'" y="0" width="'+(x1-x0)+'" height="'+h+'" fill="transparent"/></g>';
    }
    root.innerHTML=svg+'</svg>';
    put("site","Site "+site);
    const gain=2**bits,c=readings[site]*x[site]/gain;
    $("sample-math").innerHTML="<span>"+format(readings[site])+" × "+x[site]+"/"+gain+"</span><b>= "+format(c)+"</b>";
    $("earlier").disabled=site===labels[0];
    $("later").disabled=site===labels[n];
  }
  function measure() {
    const cert=run.certificate;
    clean=lab.readings(cert);
    const a=Number($("noise").value);
    const digits=cert.noise.some(w=>w!==1);
    offsets=clean.map((_,i)=>{
      const strength=mode==="clean"?0:mode==="jitter"?((i*73+31)%201)-100:100*Math.sign(cert.numerator[i]);
      return direction*strength*cert.noise[i]*a;
    });
    readings=clean.map((v,i)=>v+offsets[i]/10000);
    const rational=clean.map((v,i)=>(v*10000+offsets[i])+"/10000");
    baseline=num(lab.measure(cert,clean));
    measured=num(lab.measure(cert,rational));
    const bound=num(run.check.cost)*a/100;
    put("observed",format(measured,5));
    put("ideal","Clean result "+format(baseline));
    put("drift",signed(measured-baseline)+" error");
    put("amount",digits?a+"%":"±"+format(a/100,2));
    put("noise-label",digits?"Fraction of each limit":"Error limit per input");
    put("min",format(baseline-bound,3));
    put("max",format(baseline+bound,3));
    $("needle").style.left=(bound?Math.max(0,Math.min(100,50+50*(measured-baseline)/bound)):50)+"%";
    $("reverse").disabled=!bound||mode==="clean";
    for(const b of document.querySelectorAll("[data-mode]")) b.setAttribute("aria-pressed",String(b.dataset.mode===mode));
    put("explain",mode==="clean"||!bound?"With no measurement error, the formula is exact on every polynomial through degree "+cert.k+".":
        mode==="jitter"?"The errors have different signs. Some cancel, so the output stays inside the allowed range.":
        "The error signs "+(direction===1?"match":"oppose")+" the weights. Every nonzero term pushes the result "+(direction===1?"up":"down")+", reaching the exact limit.");
    renderChart();
  }
  function showProof(index) {
    const {nodes}=run.check;
    const now=nodes[index],tree=$("tree");
    tree.replaceChildren();
    nodes.forEach((item,i)=>{
      const el=button(i+1,()=>{showProof(i);tree.children[i].focus({preventScroll:true});});
      el.setAttribute("aria-label","Proof step "+(i+1)+(item.children.length?", branching":", closed"));
      el.setAttribute("aria-pressed",String(i===index));
      if(item.children.length)el.classList.add("branch");
      tree.append(el);
    });
    put("path",now.path.length?now.path.map(([j,t])=>"v"+j+" = "+t).join("  →  "):"Start with all integer coefficients free.");
    put("fraction",now.bounds[0]+" ≤ v"+now.j+" ≤ "+now.bounds[1]);
    put("rounded",now.lo>now.hi?"No integer fits.":now.lo===now.hi?"Only "+now.lo+" remains.":"Integers "+now.lo+" to "+now.hi+" remain.");
    put("reason",now.children.length?"Follow "+(now.children.length===1?"step ":"steps ")+now.children.map(j=>j+1).join(", ")+" for "+(now.children.length===1?"the remaining value.":"the possible values, in order."):"The lower bound rounds up to "+now.lo+" and the upper bound rounds down to "+now.hi+". This branch is closed.");
  }
  function updateProof() {
    const cert=run.certificate,c=run.check;
    put("bits",run.bits+" fractional bits");
    put("denominator",(2**run.bits).toLocaleString("en-US"));
    put("excess",format(num(c.excess)*100,3)+"%");
    const depth=1<<(run.bits-1);
    put("proof-heading","Why a denominator of "+depth+" fails");
    put("proof-mark","✓ Verified in this browser");
    put("proof-text","The real optimum is "+c.minimum+". The allowed bound is "+c.limit+" with one percent slack. No formula over "+depth+" meets that bound and all "+c.moments+" polynomial conditions.");
    $("tests").replaceChildren();
    for(const text of ["The real formula and its lower bound agree at "+c.minimum+".",
      "All "+c.moments+" moments match through degree "+cert.k+".",
      "The noise bound "+c.cost+" is within the limit.",
      "All "+c.nodes.length+" proof steps at "+(run.bits-1)+" fractional bits close."]) {
      const item=document.createElement("li");
      item.textContent=text;
      $("tests").append(item);
    }
    put("formula","("+run.x.join(", ")+") / "+2**run.bits);
    put("data-order",(cert.future.length?"Site 0 is the newest reading. Each following entry is one step older.":"Site 0 comes first. The sample spacing is one.")+
       " Absolute input limits at full scale are "+cert.noise.join(", ")+".");
    showProof(0);
  }
  function overview() {
    const left=$("policies"),peak=Math.max(...Object.values(pool).map(p=>p.expense));
    left.replaceChildren();
    for(const [name,label] of list) {
      const el=button("",()=>{
        policy=name;
        useTrial();
        $("policies").querySelector('[aria-pressed="true"]').focus({preventScroll:true});
      });
      el.className="method";
      el.dataset.policy=name;
      el.setAttribute("aria-pressed",String(policy===name));
      el.innerHTML="<span>"+label+'</span><i><b style="width:'+100*pool[name].expense/peak+'%"></b></i><span class="score">'+pool[name].expense+"</span>";
      left.append(el);
    }
    const best=Math.min(pool["mrv-span"].expense,pool.corner.expense,pool.tail.expense);
    const delta=pool["768"].expense-best;
    put("verdict","The final policy "+(delta===0?"ties the best fixed rule shown.":(delta>0?"uses ":"saves ")+Math.abs(delta)+(delta>0?" extra units":" units")+" against the best fixed rule shown.")+
           " All six return "+run.bits+" fractional bits.");
  }
  function detail() {
    const event=pool[policy].trace[selected], current=run.trace[selected];
    const steps=pool[policy].trace.length;
    $("decision").max=steps;
    $("decision").value=String(selected+1);
    $("back").disabled=selected===0;
    $("next").disabled=selected===steps-1;
    put("at-step","Decision "+(selected+1)+" of "+steps);
    put("step-context",event.points+" points · gain "+event.gain);
    put("score-title",data.models[policy]?"Model score":"Tie score");
    const table=$("decisions");
    table.replaceChildren();
    for(const choice of event.actions) {
      const active=choice.j===current.axis;
      const b=button("",()=>{
        const target=choice.j;
        const trial=target===event.axis?pool[policy]:lab.result(data,key,policy,{step:selected,axis:target});
        changed=target!==event.axis;
        run=trial;
        sync();
        $("decisions").querySelector('[aria-pressed="true"]').focus({preventScroll:true});
      });
      b.className="choice";
      b.dataset.axis=choice.j;
      b.setAttribute("aria-pressed",String(active));
      const value=Math.abs(choice.score)>999?choice.score.toExponential(2):format(choice.score,3);
      b.innerHTML="<span>v"+choice.j+(active?" ✓":"")+"</span><span>"+choice.lo+
       (choice.lo===choice.hi?"":" … "+choice.hi)+"</span><span>"+value+"</span>";
      table.append(b);
    }
    const shift=run.expense-pool[policy].expense;
    let message=data.models[policy]?"The highest score wins.":"The shortest integer range wins, then the highest tie score.";
    if(key==="stress"&&selected===22&&policy==="768")message="The middle checkpoint chose v1. Try it in place of v6, keeping every later choice with the final policy.";
    else message+=" Select another row to replace one decision and rerun the rest.";
    put("challenge",message);
    put("replay-result",changed?run.expense.toLocaleString("en-US")+" units · "+(shift===0?"same work":Math.abs(shift)+(shift<0?" fewer":" more"))+" · proof valid":
        run.work.sections+" slices + "+run.work.blends+" interpolations");
    $("undo").hidden=!changed;
  }
  function sync() { measure();updateProof();detail(); }
  function useTrial(position=0) {
    selected=position;
    run=pool[policy];
    changed=false;
    overview();
    sync();
  }
  function pattern(patternName) {
    mode=patternName;
    if(mode!=="clean"&&$("noise").value==="0")$("noise").value="100";
    measure();
  }
  function chooseCase(next,regression=false) {
    key=next;
    $("example").value=key;
    const settings={
      next:["How far can a forecast drift?","A small error in each reading can add up. Try the worst possible combination.","Next reading"],
      derivative:["How precisely can we differentiate?","Take an eighth derivative from 16 integer samples. The clean answer is one at unit spacing.","Eighth derivative"],
      block:["How much can a three-step sum drift?","Use 11 observations to predict a sum. Watch how the individual errors combine.","Next three readings, summed"],
      stress:["When did more training hurt?","Each reading has a different error limit. Compare the same search at 512 and 768 updates.","Next three readings, summed"]
    }[key];
    ["heading","dek","output-title"].forEach((k,i)=>put(k,settings[i]));
    put("plot-label",key==="derivative"?"Input samples":(data.cases[key].spec.n+1)+" readings · newest at right");
    site=key==="derivative"?2:1;
    policy="768";
    mode="worst";direction=1;$("noise").value="100";
    pool={};
    for(const [name] of list)pool[name]=lab.result(data,key,name);
    useTrial(regression?22:0);
  }
  function main() {
    for(const [id,{title}] of Object.entries(data.cases)) $("example").add(new Option(title,id));
    $("example").addEventListener("change",protect(e=>chooseCase(e.target.value)));
    $("inspect").addEventListener("click",()=>{
      const panel=$("proof");
      panel.hidden=!panel.hidden;
      $("inspect").setAttribute("aria-expanded",String(!panel.hidden));
      put("inspect",panel.hidden?"Try one bit less":"Hide proof");
      if(!panel.hidden)panel.scrollIntoView({block:"nearest"});
    });
    for(const b of document.querySelectorAll("[data-mode]"))b.addEventListener("click",protect(()=>pattern(b.dataset.mode)));
    $("noise").addEventListener("input",protect(()=>{if(mode==="clean")mode="worst";measure();}));
    $("reverse").addEventListener("click",protect(()=>{direction*=-1;measure();}));
    $("reset").addEventListener("click",protect(()=>{direction=1;$("noise").value="100";pattern("worst");}));
    $("chart").addEventListener("click",e=>{
      const v=e.target.closest("[data-site]");
      if(v){site=Number(v.dataset.site);renderChart();}
    });
    for(const [id,step] of [["earlier",-1],["later",1]])$(id).addEventListener("click",()=>{
      site+=(key==="derivative"?1:-1)*step;
      renderChart();
    });
    function advance(i) {
      selected=i;
      if(changed){changed=false;run=pool[policy];sync();}
      else detail();
    }
    $("decision").addEventListener("input",protect(e=>advance(Number(e.target.value)-1)));
    $("back").addEventListener("click",protect(()=>advance(selected-1)));
    $("next").addEventListener("click",protect(()=>advance(selected+1)));
    $("undo").addEventListener("click",protect(()=>advance(selected)));
    $("regression").addEventListener("click",protect(()=>{
      chooseCase("stress",true);
      $("search").scrollIntoView({block:"start"});
      $("decisions").querySelector('[data-axis="1"]').focus({preventScroll:true});
    }));
    $("download").addEventListener("click",protect(()=>{
      lab.verify(run.certificate,data.cases[key].spec);
      const link=document.createElement("a");
      const file=new Blob([JSON.stringify(run.certificate)+"\n"],{type:"application/json"});
      link.href=URL.createObjectURL(file);
      link.download=key+"-"+run.bits+"-bits.json";
      link.click();
      setTimeout(()=>URL.revokeObjectURL(link.href),2000);
    }));
    const stage=location.hash==="#regression"?"stress":location.hash.slice(1);
    chooseCase(Object.hasOwn(data.cases,stage)?stage:"next",location.hash==="#regression");
    if(location.hash==="#regression")$("search").scrollIntoView({block:"start"});
    new ResizeObserver(renderChart).observe($("chart"));
  }
  protect(main)();
})();
