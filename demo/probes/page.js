(() => {
  "use strict";
  const get=id=>document.getElementById(id);
  const api=window.probes, data=window.probeData;
  const fmt=number=>number.toLocaleString("en-US");
  const num=(id,value)=>{get(id).textContent=value;};
  const blue="#195e9f", ink="#172f3f", rust="#ae491f", soft="#8199a8";
  const point=(x,y,r,color=ink,stroke="white",width=.75)=>
    `<circle cx="${x}" cy="${y}" r="${r}" fill="${color}" stroke="${stroke}" stroke-width="${width}"/>`;
  const line=(p,width=1.65,color=soft)=>
    `<path d="${p}" fill="none" stroke="${color}" stroke-linejoin="round" stroke-linecap="round" stroke-width="${width}"/>`;
  function figure(id,w,h,title,desc,content) {
    return `<svg viewBox="0 0 ${w} ${h}" role="img" aria-labelledby="${id}-title ${id}-desc"><title id="${id}-title">${title}</title><desc id="${id}-desc">${desc}</desc>${content}</svg>`;
  }
  function network(id,host,m,side) {
    const layout=[2,...Array(m).fill([4,2,2,4]).flat(),2];
    const width=820, h=108, pts=[];
    const stride=(width-32)/(layout.length-1);
    layout.forEach((n,k)=>{
      const ys=n===2?[27,81]:[11,43,65,97];
      ys.forEach(y=>pts.push([16+k*stride,y]));
    });
    const color=side===0?blue:rust;
    const radius=m<5?5.4:4;
    const offset=host.length-2;
    let content="";
    const endX=pts[offset-1][0]-radius-4;
    content+=`<rect x="${endX}" width="${width-endX-3}" height="${h-2}" y="1" rx="8" fill="${side===0?"#ebf4fb":"#fdefe9"}"/>`;
    for(let i=0;i<host.length;i++) for(const j of host[i]) {
      if(i>=j) continue;
      const focus=j>=offset && (i===offset-3 || i===offset-2);
      content+=line(`M${pts[i].join(",")}L${pts[j].join(",")}`,focus?2.9:1.6,focus?color:soft);
    }
    pts.forEach(([x,y],i)=>{content+=point(x,y,radius,i>=offset-4?color:ink);});
    return figure(id,width,h,"Network "+(side===0?"A":"B"),
      `The same ${host.length} vertices end in ${side===0?"crossed":"aligned"} pairs on the right.`,content);
  }
  function treeImage(p,mode) {
    const n=p.length,W=820,H=246;
    let diagram="";
    if(mode==="path") {
      const cols=Math.min(43,Math.max(2,Math.ceil(Math.sqrt(n*3.1))));
      const rows=Math.ceil(n/cols);
      const dx=Math.min(72,(W-44)/(cols-1)),dy=rows===1?0:Math.min(45,(H-30)/(rows-1));
      const nodes=p.map((_,i)=>{
        const y=Math.floor(i/cols);
        return [W/2+((y%2?cols-1-i%cols:i%cols)-(cols-1)/2)*dx,H/2+(y-(rows-1)/2)*dy];
      });
      diagram+=line("M"+nodes.map(x=>x.join(",")).join("L"),n>320?1.25:2);
      nodes.forEach(([x,y],i)=>{diagram+=point(x,y,n>600?1.75:n>200?3:4.8,i?ink:blue);});
    } else if(mode==="star") {
      const r=H*.437;
      const shown=Math.min(96,n-1);
      for(let j=0;j<shown;j++) {
        const a=2*Math.PI*j/shown;
        const x=W/2+Math.cos(a)*r*2,y=H/2+Math.sin(a)*r;
        diagram+=line(`M${W/2},${H/2}L${x},${y}`,1.45);
        diagram+=point(x,y,4);
      }
      diagram+=point(W/2,H/2,8,blue);
    } else {
      const kids=p.map(()=>[]),depth=[0],xs=[];
      for(let i=1;i<n;i++) {
        kids[p[i]].push(i);
        depth[i]=1+depth[p[i]];
      }
      let leaves=0;
      function place(i) {
        const children=kids[i];
        children.forEach(place);
        xs[i]=children.length?(xs[children[0]]+xs[children.at(-1)])/2:leaves++;
      }
      place(0);
      const max=Math.max(...depth);
      const ys=depth.map(d=>H/2+(d-max/2)*Math.min(46,(H-26)/max));
      const x=xs.map(z=>W/2+(z-(leaves-1)/2)*Math.min(125,(W-28)/Math.max(1,leaves-1)));
      const r=Math.min(5.4,(H-20)/max*.315,185/leaves);
      let branches="";
      kids.forEach((group,i)=>{
        for(const j of group) branches+=`M${x[i]},${ys[i]}V${(ys[i]+ys[j])/2}H${x[j]}V${ys[j]}`;
      });
      diagram+=line(branches,Math.min(2,r*.88),soft);
      p.forEach((_,i)=>{
        const important=kids[i].length>1 || !i;
        diagram+=point(x[i],ys[i],r*(important?1.37:1),important?blue:ink,"white",Math.min(r*.18,.9));
      });
    }
    return figure("experiment",W,H,"Input tree with "+fmt(n)+" vertices",
      mode==="witness"?"Repeated branching separates the networks at the last step.":mode==="star"?
      "All leaves connect to a single vertex.": "A single path folds back and forth.",diagram);
  }
  function smallTree(index) {
    const nodes=[],edges=[];
    if(index<6) {
      for(let j=0;j<=index;j++) {
        nodes.push([80+(j-index/2)*Math.min(28,132/Math.max(1,index)),43]);
        if(j) edges.push([j-1,j]);
      }
    } else {
      nodes.push([80,44]);
      const lengths=[[1,1,1],[1,1,2],[1,2,2],[2,2,2]][index-6];
      [[-28,17],[28,17],[0,-18]].forEach(([dx,dy],i)=>{
        let parent=0;
        for(let k=1;k<=lengths[i];k++){
          nodes.push([80+dx*k,44+dy*k]);
          edges.push([parent,nodes.length-1]);
          parent=nodes.length-1;
        }
      });
    }
    let out=edges.map(([i,j])=>line("M"+nodes[i].join(",")+"L"+nodes[j].join(","),2)).join("");
    out+=nodes.map(([x,y],j)=>point(x,y,5.9,j===0&&index>=6?blue:ink)).join("");
    return `<svg aria-hidden="true" viewBox="0 0 160 87">${out}</svg>`;
  }
  function exactCount(x){
    const s=String(x);
    return s.length<=15?fmt(x):s.slice(0,5)+"…"+s.slice(-8);
  }
  let mode="witness",weights=null,show=false,current;
  function currentGraph(){return data.graphs[get("size").selectedIndex];}
  function changeGraph() {
    const g=currentGraph();
    const ops=api.program(g.m);
    get("step").max=ops.length-1;
    get("step").value=ops.length-1;
    mode="witness";
    get("network-a").innerHTML=network("net-a",g.hosts[0],g.m,0);
    get("network-b").innerHTML=network("net-b",g.hosts[1],g.m,1);
    api.verifyGraph(g);
    num("module-count",g.m+" repeated section"+(g.m===1?"":"s"));
    num("compression",`The saved test uses ${g.nodes.length} expressions. Expanding the final one gives ${fmt(g.expected)} vertices. A different algorithm, color refinement, separates this pair in ${g.history.length} rounds.`);
    render();
  }
  function render(){
    const g=currentGraph(),step=+get("step").value;
    const ops=api.program(g.m),p=api.testTree(g.m,step,mode);
    const values=g.hosts.map(h=>api.mapped(h,p));
    const diff=values[1]-values[0];
    if((diff!==0n)!==(p.length===g.expected&&mode==="witness")) throw Error("Unexpected difference");
    current={sections:g.m,networks:g.hosts,parent:p,tree:mode,counts:values.map(String),
      difference:String(diff),minimumOrder:g.expected,search:g.nodes};
    document.querySelectorAll("[data-mode]").forEach(b=>b.setAttribute("aria-pressed",String(b.dataset.mode===mode)));
    num("tree-name",fmt(p.length)+" vertices in the test");
    get("tree").innerHTML=treeImage(p,mode);
    get("step").setAttribute("aria-valuetext",`${p.length} vertices, step ${step+1} of ${ops.length}`);
    num("step-label",`${step+1} / ${ops.length}`);
    get("back").disabled=step===0;
    get("ahead").disabled=step===ops.length-1;
    num("pattern-note",mode==="witness"?ops[step]+". Blue marks the root and branch points.":
      mode==="path"?"A single chain with the same number of vertices.":p.length>97?"First 96 spokes shown. All "+fmt(p.length-1)+" are counted.":"All leaves meet the same vertex.");
    num("status",diff?"The counts differ":"Both networks give the same count");
    get("gap").innerHTML=String(diff).length<=10?fmt(diff):"2<sup>"+g.gap+"</sup>";
    num("excess",diff?"more placements on network B":"extra placements detected");
    get("readouts").innerHTML=values.map((x,i)=>`<div><span>Network ${i?"B":"A"}</span><span>${exactCount(x)}</span></div>`).join("");
    const long=String(values[0]).length>15;
    num("number-note",long?"The middle digits are hidden. The calculation uses every digit.":"Each placement preserves every link.");
    get("complete-counts").innerHTML=values.map((v,i)=>`<small>Network ${i?"B":"A"} · ${String(v).length} digits</small><div class="exact">${v}</div>`).join("");
    num("lower",p.length<g.expected?
      `Every tree with fewer than ${fmt(g.expected)} vertices gives a tie. Try joining the last pair of branches.`:
      diff?`No tree with ${fmt(g.expected-1)} vertices or fewer works. Try a different shape of the same size.`:
      "This test has enough vertices but the wrong shape. Switch to Branch.");
    num("certificate","Checked the saved test against both networks. The proof bounds every smaller test.");
    get("before").disabled=step===ops.length-2 && mode==="witness";
    get("solve").disabled=step===ops.length-1 && mode==="witness";
  }
  function exampleName(i) {
    return i<6?(i===0?"One vertex":`Path · ${i+1} vertices`):"Arms · "+["1, 1, 1","1, 1, 2","1, 2, 2","2, 2, 2"][i-6];
  }
  function learning() {
    const task=data.cases[get("case").selectedIndex],n=+get("experience").value;
    const trained=n>=76;
    num("sample-count",n+" / 160");
    num("degrees",Math.max(1,77-n));
    num("family",task.name);
    num("task-description",task.text);
    get("observed").innerHTML=task.scores.slice(0,8).map((v,i)=>`<div class="example">${smallTree(i)}<div class="example-value">${fmt(v)}</div><span class="example-name">${exampleName(i)}</span></div>`).join("");
    if(trained && !weights){
      weights=api.train(data.profiles);
      if(weights.some((v,i)=>v!==BigInt(data.weights[i]))) throw Error("Reconstructed coefficients differ");
    }
    const prediction=trained?api.forecast(weights,task.scores.slice(0,8)).values:null;
    const result=prediction&&prediction.map((v,i)=>v===BigInt(task.scores[8+i]));
    get("targets").innerHTML=[8,9].map((i,j)=>{
      const bad=show && result && !result[j];
      const forecast=prediction?"Predicted "+fmt(prediction[j]):"No unique rule";
      return `<div class="example${bad?" wrong":""}"><span class="example-name">${exampleName(i)}</span>${smallTree(i)}<div class="result">${forecast}</div><span class="example-name">${show?"Actual "+fmt(task.scores[i])+(bad?" · Miss":""):"Actual hidden"}</span></div>`;
    }).join("");
    get("weight-grid").innerHTML=Array.from({length:77},(_,i)=>{
      const v=trained?weights[i]:0n;
      return `<span class="weight ${v>0n?"pos":v<0n?"neg":""}">${v>0n?"+":v<0n?"−":""}</span>`;
    }).join("");
    num("learned-relation",trained?
      "Six of 77 weights are nonzero. Blue means +1, orange means −1. The same rule predicts the ninth score and then uses that answer to predict the tenth.":
      "Each square is a coefficient in the candidate formula. More than one independent direction still fits the measured scores.");
    num("explain-fit",trained?"A single formula survives, up to a common scale.":n===75?"One more example can settle which formula to use.":"Each of the first 76 examples removes one direction.");
    num("fit-check",trained?"Refit here with exact integers. The six coefficients match the published weights and all 160 training equations.":"Move to 76 examples to run the exact fit.");
    num("answer-note",!trained?"Train on at least 76 earlier tasks. The two hidden scores are reserved for checking.":!show?"Reveal the real scores to check the predictions.":result.every(Boolean)?
      "Both predictions are exact. Try a task outside the rule’s assumptions.":"The final prediction misses by one. A seventh vertex exposes the hidden interaction.");
    num("reveal",show?"Hide answers":"Reveal answers");
    get("reveal").setAttribute("aria-pressed",String(show));
    get("add-one").disabled=n===160;
    get("counterexample").disabled=task.tag==="hardest" && show && trained;
  }
  function tabs() {
    const isLearn=location.hash==="#learn";
    for(const [id,on] of [["net",!isLearn],["learn",isLearn]]) {
      get(id==="learn"?"learn":"networks").hidden=!on;
      if(on) get(id+"-tab").setAttribute("aria-current","page");
      else get(id+"-tab").removeAttribute("aria-current");
    }
    if(isLearn) learning();
    window.scrollTo(0,0);
  }
  function protect(handler) {
    return (...args)=>{
      try { handler(...args); }
      catch(e){num("error","Calculation stopped. "+e.message);get("error").hidden=false;throw e;}
    };
  }
  function bind(id,fn,action="click"){get(id).addEventListener(action,protect(fn));}
  protect(()=>{
    for(const g of data.graphs) get("size").add(new Option(fmt(g.hosts[0].length)+" vertices",String(g.m)));
    get("size").value="3";
    for(const r of data.cases) get("case").add(new Option(r.name,r.tag));
    bind("size",changeGraph,"change");
    bind("step",render,"input");
    for(const id of ["back","ahead","before","solve"]) bind(id,()=>{
      const field=get("step");
      if(id==="before"||id==="solve"){mode="witness";field.value=+field.max-(id==="before"?1:0);}
      else field.value=+field.value+(id==="back"?-1:1);
      render();
    });
    for(const b of document.querySelectorAll("[data-mode]")) bind(b.id,()=>{mode=b.dataset.mode;render();});
    bind("save",()=>{
      const url=URL.createObjectURL(new Blob([JSON.stringify(current,null,2)],{type:"application/json"}));
      const a=document.createElement("a");
      a.href=url;a.download="tree-test-"+current.parent.length+".json";a.click();
      setTimeout(()=>URL.revokeObjectURL(url),1000);
    });
    bind("case",()=>{show=false;learning();},"change");
    bind("experience",learning,"input");
    bind("reveal",()=>{show=!show;learning();});
    for(const [id,count] of [["untrained",0],["almost",75],["add-one",-1]]) bind(id,()=>{
      const input=get("experience");
      input.value=count===-1?+input.value+1:count;
      learning();
    });
    bind("counterexample",()=>{
      get("case").value="hardest";get("experience").value=76;show=true;learning();
      get("targets").scrollIntoView({block:"center"});
    });
    window.addEventListener("hashchange",protect(tabs));
    changeGraph();
    tabs();
  })();
})();
