"use strict";
const ui = id => document.getElementById(id);
const lab = openInstrument(JSON.parse(ui("instrument").textContent));
const number = v => v.toLocaleString("en-US");
const signed = v => v<0?"−"+Math.abs(v):v>0?"+"+v:"0";
const write = (id,text) => {ui(id).textContent=text;};
const modes = {trained:"Learned value",frequency:"Success frequency",simple:"Simplicity"};
const questions = ["A alone","One other signal","A and one other","Two others","A and two others","Three others"];
let mode="trained", trace=[], selected=null, index=0, optionGroup="";

function routingPicture(obs,rival,scores) {
  const teal="#006b59",rust="#a23e1d",ink="#182f34",quiet="#597274";
  const where = [..."ABCD"].map((_,i)=>(obs.route>>(i*2))&3);
  const X=i=>58+i*116;
  const text=(x,y,tone,s,caption,weight=500)=>
    `<text x="${x}" y="${y}" text-anchor="middle" fill="${tone}" font-family="Arial, sans-serif" font-size="${s}" font-weight="${weight}">${caption}</text>`;
  const desc=where.map((j,i)=>`${"ABCD"[i]} lands at site ${j+1}`).join(", ");
  let svg=`<svg xmlns="http://www.w3.org/2000/svg" width="464" height="210" viewBox="0 0 464 210" role="img" aria-labelledby="seven-title seven-desc"><title id="seven-title">Routing the four signals</title><desc id="seven-desc">${desc}.</desc>`;
  svg+='<rect width="464" height="210" fill="#fffefa"/>';
  const pins=[0,0,0,0];
  const starts=where.map(dest=>X(dest)+12*(pins[dest]++-(lab.count(obs.receivers[dest])-1)/2));
  for(const i of [3,2,1,0]){
    const to=starts[i],from=X(i),color=i===0?teal:"#6e8c8b";
    const path=`M${from} 46C${from} 78 ${to} 73 ${to} 107`;
    svg+=`<path d="${path}" fill="none" stroke="#fffefa" stroke-width="9"/><path d="${path}" fill="none" stroke="${color}" stroke-width="${i===0?4:2.5}"/>`;
    svg+=`<path d="M${to-5} 101h10l-5 8z" fill="${color}"/>`;
  }
  for(let i=0;i<4;i++){
    const x=X(i),a=i===obs.marked,b=i===rival,id=obs.readings[i];
    const tone=a?teal:b?rust:id?ink:quiet;
    svg+=`<circle cx="${x}" cy="24" r="20" stroke="${i===0?teal:"#9fb4b1"}" stroke-width="1.4" fill="${i===0?teal:"#f3f6f1"}"/>`;
    svg+=text(x,30,i===0?"white":ink,18,"ABCD"[i],700);
    svg+=`<rect x="${x-52}" y="110" width="104" height="94" rx="7" fill="${a?"#e3f3ea":b?"#faede4":"#f5f6f2"}" stroke="${a||b?tone:"#c5d3ce"}" stroke-width="${a||b?1.7:1}"/>`;
    svg+=text(x,131,tone,14,"Site "+(i+1),600);
    svg+=text(x,156,tone,19,lab.symbol(id),700);
    svg+=text(x,185,tone,15,id?"Score "+signed(scores[id]):"No score",500);
  }
  return svg+"</svg>";
}

function dotPicture(live,after) {
  const desc=`${lab.count(live)} groups remain possible and ${lab.count(after)} survive the selected reply.`;
  let svg=`<svg xmlns="http://www.w3.org/2000/svg" width="300" height="90" viewBox="0 0 300 90" role="img" aria-labelledby="groups-title groups-desc"><title id="groups-title">Groups of possible comparisons</title><desc id="groups-desc">${desc}</desc><rect width="300" height="90" fill="#112f32"/>`;
  for(let i=0;i<75;i++){
    const x=10+(i%15)*20,y=9+Math.floor(i/15)*18,bit=1n<<BigInt(i);
    if (after&bit) svg+=`<circle cx="${x}" cy="${y}" r="5.7" fill="#b4f7d1"/>`;
    else if(live&bit) svg+=`<circle cx="${x}" cy="${y}" r="5" stroke="#ffaf80" fill="none" stroke-width="1.65"/>`;
    else svg+=`<circle cx="${x}" cy="${y}" r="2.2" fill="#658482"/>`;
  }
  return svg+"</svg>";
}

function explainScores(obs,other,v) {
  const a=obs.readings[obs.marked],b=other<0?0:obs.readings[other];
  const td=(id,i,cls)=>lab.flags[id][i]?`<td class="${cls}">${signed(v.w[i])}</td>`:'<td class="miss">—</td>';
  ui("terms").innerHTML=questions.map((text,i)=>
    `<tr><th scope="row">${text}</th><td>${signed(v.w[i])}</td>${td(a,i,"a")}${td(b,i,"b")}</tr>`).join("");
  write("markedLabel",lab.symbol(a));
  write("otherLabel",b?lab.symbol(b):"Rival");
  write("markedScore",signed(v.scores[a]));
  write("otherScore",b?signed(v.scores[b]):"—");
  function origin(id,tone){
    const choices=lab.groups[id].map(lab.names);
    return `<p><b class="${tone}">${lab.symbol(id)}</b> can come from ${choices.length===1?choices[0]:choices.slice(0,-1).join(", ")+" or "+choices.at(-1)}.</p>`;
  }
  ui("causes").innerHTML=origin(a,"a")+(b?origin(b,"b"):"<p>All other sites are quiet.</p>")+
    "<p>Letters together mean signals that landed on the same site.</p>";
}

function start(variant) {
  mode=variant;
  trace=[{state:lab.full,reply:null}];
  ui("policy").value=mode;
  selected=null;
  index=lab.examples.get(lab.source.order[0]).index;
  paint();
}
function paint() {
  const trial=trace.length,state=trace.at(-1).state,verdict=lab.inspect(mode,state);
  const solved=verdict.failed.length===0;
  if(!solved && !verdict.failed.includes(selected)) selected=verdict.failed[0];
  const obs=solved?lab.histories[index]:lab.example(selected);
  const other=solved?lab.rival(obs,verdict.scores):1;
  const a=obs.readings[obs.marked],b=other>=0?obs.readings[other]:0;
  const margin=verdict.scores[a]-verdict.scores[b];
  const following=solved?state:lab.advance(mode,state,selected);
  const before=lab.count(state),after=lab.count(following);
  write("trial","Proposal "+trial+" of at most 7");
  write("progressText",solved?"Certified":verdict.failed.length+" failed comparison"+(verdict.failed.length===1?"":"s"));
  ui("progress").innerHTML=Array.from({length:7},(_,j)=>
    `<i class="${j<trial-1||(solved&&j===trial-1)?"done":j===trial-1?"now":""}"></i>`).join("");
  if(solved) {
    write("outcome","All 2,812 histories pass.");
    write("explain",`${modes[mode]} found a rule in ${trial} proposals. It correctly locates A in all 2,752 distinct observations.`);
  } else {
    write("outcome",margin===0?"A tie at "+signed(verdict.scores[a])+".":"The rival leads by "+Math.abs(margin)+".");
    write("explain",`Site ${obs.marked+1} received A. Its reading ${lab.symbol(a)} should score higher than ${lab.symbol(b)} at site ${other+1}.`);
  }
  ui("instrumentView").innerHTML=routingPicture(obs,other,verdict.scores);
  const partners=lab.names(obs.receivers[obs.marked]).slice(1);
  const landed=partners?"A lands with "+[...partners].join(" and "):"A lands alone";
  write("story",`${landed} at site ${obs.marked+1}. ${other>=0?"Site "+(other+1)+" is the rival in this comparison.":"The other sites are quiet."}`);
  write("hits",`${number(verdict.correct)} / 2,812`);
  ui("accuracy").value=verdict.correct;
  ui("count").innerHTML=solved?`<span>${before}</span>`:`${before} <span>→ ${after}</span>`;
  ui("dots").innerHTML=dotPicture(state,following);
  write("reduction",solved?"The rule satisfies all 69 required comparisons. You can now test any history.":`This correction removes ${before-after} of the ${before} remaining groups. The green dots survive.`);
  ui("asking").hidden=solved;
  ui("checked").hidden=!solved;
  if(!solved){
    if(optionGroup!==verdict.w.join("/")) ui("reply").innerHTML=verdict.failed.map(k=>{
      const [a0,b0]=lab.example(k).readings;
      const lead=verdict.scores[b0]-verdict.scores[a0];
      return `<option value="${k}">${lab.symbol(a0)} vs ${lab.symbol(b0)} · ${lead?"behind by "+lead:"tie"}</option>`;
    }).join("");
    optionGroup=verdict.w.join("/");
    ui("reply").value=String(selected);
    write("replyTip",verdict.failed.length===1?"This is the only failed comparison.":"The first option follows the recorded order. A different choice can change the search.");
  } else {
    ui("history").value=String(index+1);
    write("historyNo",number(index+1)+" / 2,812");
  }
  ui("back").disabled=trial===1;
  ui("reset").disabled=trial===1 && selected===verdict.failed[0];
  ui("finish").hidden=solved;
  write("advance",solved?"Next history":"Send correction");
  explainScores(obs,other,verdict);
}
function advance() {
  const here=trace.at(-1);
  if(lab.inspect(mode,here.state).failed.length===0){
    index=(index+1)%lab.histories.length;
    return;
  }
  here.reply=selected;
  trace.push({state:lab.advance(mode,here.state,selected),reply:null});
  selected=null;
  const next=lab.inspect(mode,trace.at(-1).state).failed;
  if(next.length) selected=next[0];
}
ui("policy").addEventListener("change",e=>start(e.target.value));
ui("reply").addEventListener("change",e=>{selected=Number(e.target.value);paint();});
ui("history").addEventListener("input",e=>{index=Number(e.target.value)-1;paint();});
ui("advance").addEventListener("click",()=>{advance();paint();});
ui("back").addEventListener("click",()=>{
  if(trace.length>1){trace.pop();selected=trace.at(-1).reply;paint();}
});
ui("reset").addEventListener("click",()=>start(mode));
ui("finish").addEventListener("click",()=>{
  while(trace.length<7 && lab.inspect(mode,trace.at(-1).state).failed.length) advance();
  paint();
  ui("advance").focus();
});
start("trained");
