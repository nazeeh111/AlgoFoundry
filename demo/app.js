(function () {
  "use strict";
  const byId=id=>document.getElementById(id);
  const text=(id,s)=>{byId(id).textContent=String(s)};
  const listen=(id,event,f)=>byId(id).addEventListener(event,f);
  const click=(id,f)=>listen(id,"click",f);
  const press=(id,on)=>byId(id).setAttribute("aria-pressed",String(on));
  const num=n=>n.toLocaleString("en-US");
  const intro=["start","dense","sparse","echo"];
  const names={start:"Initial",dense:"After dense",sparse:"After sparse",echo:"Trained",minimum:"Minimum",direct:"Direct"};
  const examples={japan:"Japan",aegean:"Aegean Sea",norway:"Norway",britain:"British Isles",indonesia:"Indonesia",baltic:"Baltic Sea",gulf:"Gulf of Mexico",adriatic:"Adriatic Sea","pores-000":"Small grid","bonds-000":"Broken links"};
  const {examples:presets,policies,obstruction}=experiment;
  const tables={};
  const ink="#13171d",blue="#1d5fbf";
  function save(name,object) {
    const a=document.createElement("a");
    const url=URL.createObjectURL(new Blob([JSON.stringify(object,null,2)+"\n"],{type:"application/json"}));
    a.href=url;a.download=name;a.click();setTimeout(()=>URL.revokeObjectURL(url),1000);
  }
  function fail(e){
    stop();
    byId("error").hidden=false;
    text("error","Unable to verify this calculation. "+e.message);
    for(const id of ["download","challenge-save"])byId(id).disabled=true;
  }
  let phase="echo",mode="schedule",spec,grid,cert,runs,step=0,timer=null,cursor=0;
  let observed=false,manual=null;
  const svg=byId("map");
  const spacing=20,margin=17;
  const X=i=>margin+(i%grid.w)*spacing;
  const Y=i=>margin+Math.floor(i/grid.w)*spacing;
  const line=(i,j,color,width,extra="")=>'<path d="M'+X(i)+' '+Y(i)+' L'+X(j)+' '+Y(j)+'" fill="none" stroke="'+color+'" stroke-width="'+width+'" stroke-linecap="round" '+extra+'/>';
  const circle=(i,r,f,s,sw)=>'<circle cx="'+X(i)+'" cy="'+Y(i)+'" r="'+r+'" fill="'+f+'" stroke="'+s+'" stroke-width="'+sw+'"/>';
  const rect=(x,y,w,h,fill,extra="")=>'<rect x="'+x+'" y="'+y+'" width="'+w+'" height="'+h+'" fill="'+fill+'" '+extra+'/>';
  function currentSteps(){return mode==="schedule"?runs[phase].chosen:mode==="optimum"?cert.chosen:cert.matching}
  function stop(){
    if(timer!==null)clearInterval(timer);
    timer=null;text("play","Replay");
  }
  function setMode(id){
    stop();mode=id;step=currentSteps().length;draw();numbers();
  }
  function draw(){
    const {faces,inputs,outputs,links,w,h}=grid;
    const proof=mode==="matching",max=currentSteps().length;
    step=Math.max(0,Math.min(step,max));
    ["schedule","optimum","matching"].forEach(id=>press(id,id===mode));
    svg.setAttribute("viewBox","0 0 "+((w-1)*spacing+2*margin)+" "+((h-1)*spacing+2*margin));
    const count=w*h;
    let html="";
    for(let i=0;i<count;i++){
      if(!grid.live.has(i))html+=rect(X(i)-10,Y(i)-10,20.15,20.15,"#e8eaed");
      else if(!links.has(i))html+=circle(i,1.7,"#a9b1bc","none",0);
    }
    const visible=currentSteps().slice(0,step),chosen=new Set(proof?[]:visible);
    if(proof){
      for(const i of faces.keys())html+=rect(X(i)+.9,Y(i)+.9,18.2,18.2,"#e1ecfb");
    } else {
      for(const i of chosen)html+=rect(X(i),Y(i),spacing,spacing,"#dceafe");
    }
    for(const i of inputs)for(const j of links.get(i))html+=line(i,j,"#b5c0cc",.85);
    if(proof) {
      for(const [u,v] of visible){
        html+='<path d="M'+(X(u)+10)+' '+(Y(u)+10)+'L'+(X(v)+10)+' '+(Y(v)+10)+'" fill="none" stroke="'+blue+'" stroke-width="6" stroke-linecap="round"/>';
      }
      for(const i of cert.cover)html+=rect(X(i)+7,Y(i)+7,6,6,ink);
      for(const i of cert.chosen)html+='<circle cx="'+(X(i)+10)+'" cy="'+(Y(i)+10)+'" r="3.2" fill="white" stroke="'+ink+'" stroke-width="1.4"/>';
    } else {
      const used=new Set();
      for(const i of chosen){
        const [a,b]=faces.get(i).pair;
        used.add(a);used.add(b);
        html+=line(a,b,blue,2.5);
      }
      for(const i of inputs)html+=circle(i,3.1,used.has(i)?blue:ink,"none",0);
      for(const i of outputs)html+=circle(i,2.7,"white",ink,1.4);
      if(step>0&&step<max){
        const i=visible.at(-1);
        html+=rect(X(i)-1,Y(i)-1,22,22,"none",'stroke="'+ink+'" stroke-width="2.4" rx="2"');
      }
    }
    html+=rect(X(cursor)-8,Y(cursor)-8,16,16,"none",'class="key" stroke="'+ink+'" stroke-width="2" stroke-dasharray="3,2"');
    svg.innerHTML=html;
    byId("legend").innerHTML=proof?
      '<span><i class="diagonal"></i>Matched faces</span><span><i class="solid"></i>Cover</span><span><i></i>Reusable</span>':
      '<span><i class="solid"></i>Input</span><span><i></i>Output</span><span><i class="diagonal"></i>Shared pair</span><span><i class="land"></i>Inactive</span>';
    byId("position").max=max;byId("position").value=step;
    byId("position").disabled=max===0;byId("play").disabled=max===0;
    byId("next").disabled=step===max;byId("back").disabled=step===0;
    text("progress",step+" / "+max);
    byId("position").setAttribute("aria-valuetext",step+" of "+max+(proof?" matched pairs":" shared sums"));
    if(proof){
      text("hint","Bars pair adjacent squares. The dark cover touches every conflict. Replay reveals the matching.");
    } else if(step>0&&step<max){
      const i=visible.at(-1),[x,y]=grid.xy(i);
      text("hint","Step "+step+" shares the pair in column "+(x+1)+", row "+(y+1)+". Counts at right describe the complete plan.");
    } else text("hint","Click a site to add or remove it. Use arrows and Space on the focused grid.");
  }
  function numbers(){
    const direct=grid.direct,chosen=mode==="schedule"?phase:"minimum";
    const datum={direct,minimum:cert.cost,...Object.fromEntries(intro.map(k=>[k,runs[k].cost]))};
    const cost=datum[chosen],saved=direct-cost,left=cost-cert.cost;
    text("cost",num(cost));text("scoretitle",names[chosen]+(chosen==="minimum"?" cost":" program"));
    text("verdict",saved?num(saved)+" saved · "+(left?num(left)+" above minimum":"Minimum reached"):
      direct?"No reuse in this plan":"No additions needed");
    for(const id of ["direct",...intro,"minimum"]){
      const el=byId("score-"+id);
      el.querySelector("b").textContent=num(datum[id]);
      el.querySelector("i span").style.width=(100*datum[id]/Math.max(1,direct))+"%";
      if(id!=="direct")el.setAttribute("aria-pressed",String(id===chosen));
    }
    text("identity","All "+num(grid.outputs.length)+" outputs use exactly their requested inputs.");
    text("gap",num(grid.faces.size)+" complete squares − "+num(cert.matching.length)+" matched pairs = "+num(cert.chosen.length)+" possible savings.");
    text("bound","Each of the "+num(cert.matching.length)+" disjoint pairs of neighboring squares blocks at least one choice. The exact plan finds "+num(cert.chosen.length)+" compatible squares, meeting that bound.");
  }
  function solve(){
    try{
      stop();grid=Foundry.build(spec);cert=Foundry.certify(grid);
      Foundry.program(grid,cert.chosen);
      runs={};
      for(const id of intro){
        runs[id]=Foundry.plan(grid,tables[id]);
        Foundry.program(grid,runs[id].chosen);
        if(runs[id].cost<cert.cost)throw Error("Invalid lower bound");
      }
      byId("error").hidden=true;byId("download").disabled=false;
      setMode(mode);
    }catch(e){fail(e)}
  }
  function reset(){
    const p=presets[Number(byId("example").value)];
    spec={name:p.name,width:p.width,height:p.height,sites:p.sites.slice(),order:p.order.slice(),source:p.source,blocked:p.blocked.map(e=>e.slice())};
    cursor=spec.sites[Math.floor(spec.sites.length/2)]||0;
    solve();
  }
  function toggle(i){
    cursor=i;
    const live=new Set(spec.sites);
    if(live.has(i))live.delete(i);else live.add(i);
    spec.sites=[...live].sort((a,b)=>a-b);
    solve();
  }
  function buildRows(){
    for(const key of ["direct",...intro,"minimum"]){
      const item=document.createElement(key==="direct"?"div":"button");
      item.id="score-"+key;item.className="score";
      item.innerHTML="<span>"+names[key]+"</span><i><span></span></i><b></b>";
      if(key!=="direct")item.addEventListener("click",()=>{
        if(key!=="minimum")phase=key;
        setMode(key==="minimum"?"optimum":"schedule");
      });
      byId("scores").append(item);
    }
  }
  const obs=obstruction;
  let exactChoices,baseRun,bitRun,challengeDownload;
  function graph(){
    try{
      const selected=observed?bitRun:baseRun,first=manual??selected[0].i;
      const active=manual===null?selected.map(x=>x.i):
        obs.adjacency.map((_,j)=>j).filter(j=>exactChoices.witnesses[first]>>j&1);
      const circuit=Challenge.circuit(obs.problem,obs.faces,active), cost=circuit.adds.length;
      const loss=cost-(obs.direct-exactChoices.maximum);
      const positions=Challenge.points(obs.adjacency);
      let html="";
      for(const [i,j] of Challenge.links(obs.adjacency)){
        html+='<path d="M'+positions[i].join(" ")+'L'+positions[j].join(" ")+'" stroke="#a1aab5" stroke-width="2" fill="none"/>';
      }
      positions.forEach(([x,y],i)=>{
        const used=active.includes(i);
        html+='<g transform="translate('+x+' '+y+')" data-node="'+i+'" tabindex="0" role="button" aria-label="Choose '+(i+1)+' first">';
        if(first===i)html+='<circle r="24" fill="none" stroke="'+ink+'" stroke-width="2"/>';
        html+='<circle r="18" stroke="'+(used?blue:ink)+'" stroke-width="1.8" fill="'+(used?blue:"white")+'"/><text y="5" fill="'+(used?"white":ink)+'">'+(i+1)+'</text></g>';
      });
      byId("graph").innerHTML=html;
      text("challenge-cost",cost);
      text("challenge-label",manual!==null?"Best after your move":observed?"With cycle bit":"Trained program");
      text("challenge-verdict",active.length+" shared sums · "+(loss?loss+" above minimum":"Minimum reached"));
      text("explanation",manual!==null?"You picked "+(first+1)+". The remaining choices now come from exhaustive search.":
        observed?"The rule sees which triangle has one junction and starts with "+(first+1)+".":
        "The trained model picks "+(first+1)+" first. Its local score ties with other choices.");
      text("forced","Selecting "+(first+1)+" first permits at most "+exactChoices.forced[first]+
          " savings. "+(exactChoices.forced[first]===exactChoices.maximum?"An optimal finish is possible.":"An optimal finish is impossible."));
      text("raw-cost",obs.direct-baseRun.length);text("bit-cost",obs.direct-bitRun.length);text("best-cost",obs.direct-exactChoices.maximum);
      press("anonymous",!observed&&manual===null);press("observer",observed&&manual===null);
      text("try-bit",observed&&manual===null?"Remove the bit":"Add the cycle bit");
      challengeDownload={...obs,chosenFirst:first,choices:active,circuit};
    }catch(e){fail(e)}
  }
  const teaching=[],cached=new Map();
  const diagrams=[
    [[178,57],[264,57],[350,57]],
    Array.from({length:7},(_,i)=>[60+68*i,57]),
    [[110,69],[69,28],[69,110],[28,69],[157,69],[204,69],[267,69],[204,16],[267,16],[313,69],[359,69],[405,69],[446,28],[446,110],[487,69]]
  ];
  function setupLessons(){
    const titles=["Short path","Long path","Linked cycles"];
    experiment.teachers.forEach((taps,i)=>{
      const q=Teaching.problem(taps),layout=diagrams[i];
      teaching.push(q);
      if(layout.length!==q.adj.length)throw Error("Check filter drawing");
      const label=document.createElement("label");label.className="lesson";
      const id="lesson-"+i;
      let draw="";
      for(const [u,v] of Challenge.links(q.adj)){
        draw+='<line x1="'+layout[u][0]+'" y1="'+layout[u][1]+'" x2="'+layout[v][0]+'" y2="'+layout[v][1]+'" stroke="#9098a2" stroke-width="2.25"/>';
      }
      layout.forEach(([x,y],j)=>{
        const ok=q.rows[j].safe;
        draw+='<circle cx="'+x+'" cy="'+y+'" r="11" stroke-width="2.4" stroke="'+(ok?blue:ink)+'" fill="'+(ok?blue:"white")+'"><title>Choice '+(j+1)+' saves up to '+q.forced[j]+'</title></circle>';
      });
      label.innerHTML='<span class="lesson-control"><input type="checkbox" checked id="'+id+'"><span>'+titles[i]+'<small>'+taps.length+' taps · save '+q.best+'</small></span></span>'+
        '<svg role="img" aria-label="'+q.adj.length+' choices, '+q.rows.filter(v=>v.safe).length+' safe to start" viewBox="0 0 522 129">'+draw+'</svg>';
      byId("lesson-rows").append(label);
      listen(id,"change",refreshFit);
    });
    const change=value=>{for(let i=0;i<3;i++)byId("lesson-"+i).checked=value;refreshFit()};
    click("all-lessons",()=>change(true));click("no-lessons",()=>change(false));
    listen("capacity","change",refreshFit);
    click("lesson-save",()=>save("three-filters.json",lessonResult));
  }
  let lessonResult;
  function refreshFit(){
    const range=Number(byId("capacity").value);
    if(!cached.has(range))cached.set(range,Teaching.analyze(teaching,range));
    let mask=0;
    for(let i=0;i<3;i++){
      const box=byId("lesson-"+i);
      if(box.checked)mask|=1<<i;
      box.closest("label").classList.toggle("omitted",!box.checked);
    }
    const fits=cached.get(range), r=fits[mask];
    const pct=100*r.universal/r.count;
    text("fits",num(r.count));text("universal",num(r.universal));
    text("overfit",num(r.count-r.universal));text("tested",num(fits[0].count));
    text("pass-rate",pct===100?"Every perfect fit transfers.":(pct<1?pct.toFixed(2):pct.toFixed(1))+"% of perfect fits transfer.");
    byId("ratio-bar").firstElementChild.style.width=pct+"%";
    const obs=["No cycle observation","Cycle membership","Odd cycle length","No degree-two vertices","One degree-two vertex","Multiple degree-two vertices","No junctions","One junction on the cycle","Multiple junctions"];
    const terms=[];
    r.first.w.forEach((v,i)=>{
      if(!v)return;
      terms.push((v<0?"−":terms.length?"+":"")+(Math.abs(v)===1?"":Math.abs(v))+["d","s","bd","bs"][i]);
    });
    text("formula",terms.join(" ")||"0");
    text("fit-rule",obs[r.first.obs]+". "+(r.first.exact?"Certified for all sizes.":"A counterexample exists."));
    const explanation=mask===7
      ?range===3?"At this range, 491 settings fit these three examples. Adding the other 222 filters rules out only one more. The shortest fit transfers."
       :"Both paths constrain the degree weights. Only the cycle with one junction separates the safe choices in the linked example."
      :mask===0?"Choose a lesson. Each one tests which first moves a rule would allow, including ties."
       :pct===100?"At this smaller weight range, even this subset determines only universally safe priorities.":!(mask&4)?"The paths teach a preference for fewer conflicts. Neither can distinguish a terminal cycle from an interior one."
       :"Without both paths, some rules still allow unsafe choices on trees. Use all three lessons to compare.";
    text("lesson-caption",explanation);
    lessonResult={range,weights:r.first,bit:obs[r.first.obs],counts:r,examples:teaching.filter((q,i)=>mask>>i&1)};
  }
  let growthStage=1, snapshot;
  const growthTabs=["growth-base","growth-one","growth-full"];
  function growthView(){
    const k=Number(byId("growth-k").value), mode=byId("growth-view").value;
    const entry=experiment.growth[growthStage], model=entry.selected;
    const g=Growth.run(k,model), scoring=mode==="top", first=g.probes[scoring?"loop":mode];
    const {visited,outside,bit}=Growth.probe(g.adj,first,model.program);
    const winners=new Set(scoring?g.top:visited), adverse=new Set(scoring?g.unsafe:outside);
    const orange="#a13b12", muted="#758394", radius=Math.min(10.5,152/(2*k+1));
    const lines=[],dots=[];
    for(const [i,[x,y]] of g.xy.entries()){
      for(const j of g.adj[i]){
        if(j<=i)continue;
        const [u,v]=g.xy[j];
        const path=!scoring&&winners.has(i)&&winners.has(j);
        lines.push('<line x1="'+x+'" y1="'+y+'" x2="'+u+'" y2="'+v+'" stroke="'+(path?blue:"#c5cbd2")+'" stroke-width="'+(path?4:2)+'"/>');
      }
      const live=winners.has(i), danger=adverse.has(i), selected=!scoring&&i===first;
      const r=radius*(danger?1.05:live?1:.79);
      const color=danger?orange:live?blue:muted;
      dots.push('<g transform="translate('+x+' '+y+')"><title>Choice '+(i+1)+', score '+g.scores[i]+
        (g.forbidden[i]?', unsafe':', safe')+'</title>'+
        (selected?'<circle r="'+(radius+3.5)+'" stroke="'+ink+'" stroke-width="2.25" fill="none"/>':'')+
        (danger?'<path d="M0 -'+r+' L'+r+' 0 0 '+r+' -'+r+' 0 Z" fill="'+orange+'" stroke="'+orange+'" stroke-width="1.4"/>'
          :'<circle r="'+r+'" fill="'+(live?blue:"white")+'" stroke="'+color+'" stroke-width="'+(live?1:1.5)+'"/>')+'</g>');
    }
    const svg=byId("growth-graph");
    svg.innerHTML=lines.join("")+dots.join("");
    svg.setAttribute("aria-label",scoring?g.unsafe.length+" unsafe choices among "+g.top.length+" tied winners.":
      "The highlighted "+mode+" probe reaches "+visited.length+" vertices with "+outside.length+" outside neighbors.");
    byId("growth-key").hidden=!scoring;byId("probe-key").hidden=scoring;
    byId("smaller").disabled=k===1;byId("larger").disabled=k===16;
    growthTabs.forEach((id,i)=>press(id,i===growthStage));
    text("growth-index","U("+k+")");text("growth-size",g.adj.length+" choices");
    text("growth-unsafe",g.unsafe.length);text("growth-total","of "+g.top.length+" tied winners");
    text("growth-result",g.unsafe.length?"A tie can lose one addition.":growthStage===2?
      "Every winning move is safe at every size.":"Safe here. Try a scale of 9 or more.");
    text("growth-rule",["Prefer leaves","Stop after eight rounds","Continue until stable"][growthStage]);
    text("growth-rule-text",growthStage===0?
      "The initial fit uses local degrees and a leaf bonus. No leaf occurs in these graphs.":
      "Start at a degree-two choice. Expand through neighbors of that degree. Give a bonus for exactly one outside neighbor.");
    text("growth-fits",entry.remaining);text("growth-max",g.optimum);text("growth-exact",growthStage===2?"Yes":"No");
    text("growth-hint","Each spoke and loop has "+(2*k+1)+" edges. "+(k>9?"This size was outside the query pool.":"Sizes 1 through 9 were available for training."));
    text("growth-inspect",scoring?"Try the same weights":"Probe on a "+mode);
    text("growth-detail",scoring?(growthStage===0?"Choose After U(5) to see the new observation.":
      "The last two programs share all four weights. Compare them at size 9, then look at what each probe reaches."):
      growthStage===0?"This program only probes leaves. The outlined choice has two neighbors.":
      visited.length+" reached, "+outside.length+" outside. "+(bit?"Both ends return to the same junction, so the bonus applies.":
      mode==="loop"?"The probe stopped before it could see the return. No bonus.":"The two ends lead to distinct choices. No bonus."));
    text("growth-toggle",scoring?"Inspect a loop →":mode==="loop"?"Compare a spoke →":"See all choices →");
    snapshot={model,k,adjacency:g.adj,scores:g.scores,maximizers:g.top,unsafeMaximizers:g.unsafe,
        maximumSavings:g.optimum,numbering:"Zero-based indices",view:mode};
    if(!scoring)Object.assign(snapshot,{root:first,visited,outside,bit});
  }
  function setupGrowth(){
    growthTabs.forEach((id,i)=>click(id,()=>{growthStage=i;growthView()}));
    listen("growth-k","input",growthView);
    listen("growth-view","change",growthView);
    click("growth-toggle",()=>{
      const control=byId("growth-view");
      control.value={top:"loop",loop:"spoke",spoke:"top"}[control.value];growthView();
    });
    click("smaller",()=>{byId("growth-k").stepDown();growthView()});
    click("larger",()=>{byId("growth-k").stepUp();growthView()});
    click("growth-save",()=>save("growth-"+snapshot.model.id+"-U"+snapshot.k+".json",snapshot));
  }
  let twinRows=[], selectedQuery=null, reveal=false, prediction=[];
  function prepareTwins(){
    if(twinRows.length)return;
    const {filters,ids}=experiment.selector;
    twinRows=filters.map(record=>{
      const graph=SelectorLab.build(record.spec), votes=SelectorLab.votes(graph.adj,ids);
      if(!SelectorLab.check(record.program,record.taps))throw Error("Filter output failed verification");
      return {record,graph,votes,top:votes[0],outcome:SelectorLab.reveal(graph,votes)};
    });
    function profile(c){
      return c.graph.adj.map((_,i)=>c.votes.map(v=>Number(v.includes(i))).join("")).sort().join(".");
    }
    if(profile(twinRows[0])!==profile(twinRows[1]))throw Error("The two panels no longer match");
  }
  function twinDiagram(i){
    const row=twinRows[i], {adj,xy}=row.graph, focus=selectedQuery===i;
    const problem=focus?row.outcome.errors:[];
    const lines=[], nodes=[];
    for(const [j,[x,y]] of xy.entries()){
      for(const u of adj[j])if(u>j){
        lines.push('<line x1="'+x+'" y1="'+y+'" x2="'+xy[u][0]+'" y2="'+xy[u][1]+'" stroke="#a8b4be" stroke-width="2.1"/>');
      }
      const bad=problem.includes(j), wins=row.top.includes(j), junction=adj[j].length===3;
      const color=junction?ink:wins?blue:"#6b798b";
      const r=junction?7.1:wins?5.6:3.55;
      nodes.push('<g transform="translate('+x+' '+y+')">'+
        (bad?'<path d="M0 -8.8 8.8 0 0 8.8 -8.8 0 Z" fill="#a13b12"/>':
          '<circle r="'+r+'" fill="'+(junction||wins?color:"white")+'" stroke="'+color+'" stroke-width="1.55"/>')+'</g>');
    }
    byId("twin-"+i).innerHTML=lines.join("")+nodes.join("");
    press("query-"+i,focus);
    text("summary-"+i,focus?problem.length+" of 24 unsafe":selectedQuery===null?"Test this filter →":"Try instead →");
    byId("query-"+i).setAttribute("aria-label","Filter "+(i+1)+", "+(i===0?
      "both long links on the left":"one long link on each side")+
      (focus?", "+problem.length+" unsafe first choices":", run as the only test"));
  }
  function selectorView(){
    prepareTwins();
    const k=Number(byId("selector-stage").value);
    const head=experiment.selector.stages[k];
    prediction=twinRows.map(r=>SelectorLab.infer(r.graph,r.top,head,experiment.growth[2].selected));
    const tie=(prediction[0].length>0)===(prediction[1].length>0);
    const chosen=selectedQuery===null?null:twinRows[selectedQuery].outcome;
    text("selector-label",chosen?"After testing filter "+(selectedQuery+1):"Before the experiment");
    text("selector-fits",chosen?chosen.remaining:experiment.selector.ids.length);
    text("selector-outcome",chosen?
      (chosen.errors.length?"Three unsafe moves exposed. Every surviving rule is certified.":"All 24 proposals were safe. The original student rule survives and can fail elsewhere."):
      reveal&&tie?"The selector sees a tie. It has no preference at this checkpoint.":
      "Only 90 work under every tie. Which filter will leave just those 90?");
    for(let i=0;i<2;i++){twinDiagram(i);text("predicted-"+i,prediction[i].length)}
    byId("selector-measures").hidden=!reveal;
    text("predict-twins",reveal?"Hide the prediction":"Reveal the prediction →");
    text("selector-explanation",!reveal?"It predicts unsafe moves from one bit sent along each link. Its training filters are separate from this pair.":
      tie?"At this stage it treats both filters alike. Try the third answer.":"The learned messages flag a risk in filter "+(prediction[0].length?1:2)+".");
    byId("try-again").disabled=selectedQuery===null&&!reveal;
  }
  function refreshFold(){
    const asked=[1,3].filter((v,i)=>byId(i?"fold-right":"fold-left").getAttribute("aria-pressed")==="true");
    const data=experiment.fold;
    const question={adj:data.path};
    for(const [id,tag] of [["fold-old","parity-control"],["fold-new","fold"]]){
      const outcome=asked.length?SelectorLab.group(question,asked,data[tag],experiment.growth[2].selected):null;
      text(id,outcome?(outcome.answer?"Yes":"No"):"—");
    }
    text("fold-explain",asked.length===2?
      "The first model learned XOR, which cancels two warnings. The new pair taught the model to keep a warning whenever at least one move is unsafe.":
      asked.length===1?"Both models recognize the error. Include the other move to see their answers diverge.":
      "Select a move to ask the models about it.");
  }
  function setupSelector(){
    for(const id of ["fold-left","fold-right"])click(id,()=>{
      press(id,byId(id).getAttribute("aria-pressed")!=="true");refreshFold();
    });
    refreshFold();
    [0,1].forEach(i=>click("query-"+i,()=>{selectedQuery=i;selectorView()}));
    click("try-again",()=>{selectedQuery=null;reveal=false;selectorView()});
    click("predict-twins",()=>{reveal=!reveal;selectorView()});
    click("ask-selector",()=>{
      reveal=true;
      selectedQuery=(prediction[0].length>0)===(prediction[1].length>0)?null:prediction[0].length?0:1;
      selectorView();
    });
    listen("selector-stage","change",()=>{selectedQuery=null;reveal=true;selectorView()});
    click("twin-save",()=>save("selector-and-filters.json",{
      selector:experiment.selector.stages[Number(byId("selector-stage").value)],
      student:experiment.growth[0].selected, observation:experiment.growth[2].selected,
      programIds:experiment.selector.ids, filters:twinRows.map((r,i)=>({
        ...r.record,adjacency:r.graph.adj,top:r.top,predictedUnsafe:prediction[i],
        firstMoveCheck:r.outcome,selectedProgramId:experiment.selector.ids[r.outcome.winner]
      }))
    }));
  }
  function route(){
    stop();
    const active=["#limit","#lessons","#growth","#selector","#edits"].includes(location.hash)?location.hash.slice(1):"coast";
    for(const id of ["coast","limit","lessons","growth","selector","edits"]){
      byId(id).hidden=id!==active;
      if(id===active)byId(id+"-link").setAttribute("aria-current","page");
      else byId(id+"-link").removeAttribute("aria-current");
    }
    if(active==="lessons")refreshFit();
    if(active==="growth")growthView();
    if(active==="selector")selectorView();
    window.scrollTo(0,0);
  }
  try{
    for(const id of intro)tables[id]=Foundry.compile(policies[id].weights,policies[id].reference);
    presets.forEach((p,i)=>byId("example").add(new Option(examples[p.name],String(i))));
    buildRows();
    listen("example","change",reset);click("reset",reset);
    for(const id of ["schedule","matching","optimum"])click(id,()=>setMode(id));
    click("show-proof",()=>{setMode("matching");byId("maparea").scrollIntoView({block:"center"})});
    listen("position","input",e=>{stop();step=Number(e.target.value);draw()});
    click("back",()=>{stop();step--;draw()});click("next",()=>{stop();step++;draw()});
    click("play",()=>{
      if(timer!==null){stop();return}
      const n=currentSteps().length;
      if(step>=n)step=0;
      draw();text("play","Pause");
      timer=setInterval(()=>{step++;draw();if(step>=n)stop()},Math.max(65,Math.round(6000/n)));
    });
    svg.addEventListener("click",e=>{
      const pt=svg.createSVGPoint();pt.x=e.clientX;pt.y=e.clientY;
      const p=pt.matrixTransform(svg.getScreenCTM().inverse());
      const x=Math.round((p.x-margin)/spacing),y=Math.round((p.y-margin)/spacing);
      if(x>=0&&x<grid.w&&y>=0&&y<grid.h)toggle(y*grid.w+x);
    });
    svg.addEventListener("keydown",e=>{
      const d={ArrowLeft:-1,ArrowRight:1,ArrowDown:grid.w,ArrowUp:-grid.w};
      if(e.key in d){
        e.preventDefault();cursor=Math.max(0,Math.min(grid.w*grid.h-1,cursor+d[e.key]));draw();
        const [x,y]=grid.xy(cursor);
        svg.setAttribute("aria-label","Column "+(x+1)+", row "+(y+1)+", "+(grid.live.has(cursor)?"active":"inactive")+". Space to toggle.");
      }else if(e.key===" "||e.key==="Enter"){e.preventDefault();toggle(cursor)}
    });
    click("download",()=>save("grid-"+spec.name+".json",{spec,checkpoint:phase,sha256:policies[phase].sha,
        direct:grid.direct,learned:runs[phase],program:Foundry.program(grid,runs[phase].chosen),
        certificate:cert,optimalProgram:Foundry.program(grid,cert.chosen)}));
    exactChoices=Challenge.enumerate(obs.adjacency);
    baseRun=Challenge.solve(obs,tables.echo,false);bitRun=Challenge.solve(obs,tables.echo,true);
    const show=value=>{manual=null;observed=value;graph()};
    click("try-bit",()=>show(manual!==null?true:!observed));click("observer",()=>show(true));click("anonymous",()=>show(false));
    click("restore",()=>show(observed));
    const pick=e=>{
      const item=e.target.closest("[data-node]");
      if(!item)return;
      const id=Number(item.dataset.node);manual=id;graph();
      if(e.type==="keydown")byId("graph").querySelector('[data-node="'+id+'"]').focus();
    };
    listen("graph","click",pick);listen("graph","keydown",e=>{if(e.key===" "||e.key==="Enter"){e.preventDefault();pick(e)}});
    click("challenge-save",()=>save("one-missing-bit.json",challengeDownload));
    setupLessons();setupGrowth();setupSelector();setupLakes(experiment.edits,save,fail);
    setupComparison(experiment.comparison,experiment.growth[2].selected.program,fail);reset();graph();route();window.addEventListener("hashchange",route);
  }catch(e){fail(e)}
})();
