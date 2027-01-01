"use strict";
const $ = id=>document.getElementById(id);
const put = (id,x)=>{$(id).textContent=x;};
const data=JSON.parse($("dataset").textContent), lab=laboratory(data);
let book, experiment, cursor=0, selected=0;
function change() {
  book = instrument(data, Number($("sample").value));
  experiment = lab.round(book, Number($("priority").value));
  put("setup",book.groups.length+" shared readings · "+book.required.size+" required comparisons");
  $("letters").innerHTML=book.groups.map(g=>
    "<span><em>"+([...data.base,...data.add].indexOf(g)+1)+"</em>"+symbol(g)+"</span>").join("");
  jump(0);
}
function inspect(index) {
  selected=index;
  $("focusIndex").value=String(index);
  const [,,w]=data.candidates[index];
  const item=experiment.trace[cursor], result=item.status[index];
  const tested=experiment.trace.slice(1,cursor+1).some(t=>t.q.index===index);
  const learned=data.weights[index];
  put("tile",(index+1)+" / 644");
  put("focusProgram","Program "+data.candidates[index][0]);
  put("focusWeights","("+w.join(", ")+")");
  const word=result===0?"Still open":(result>0?"Correct":"Ruled out")+(tested?" by test":" by inference");
  put("focusText",word+". This score solved "+learned+" of the 35 training tasks. "+
    (result>0?"A new lesson here would add one hit.":result<0?"No hit for this score.":"No update yet."));
  paint(item);
}
function paint(item) {
  const labels=["no","wait","yes"];
  const marks=item.status.map((v,k)=>{
    const x=2+k%46*14, y=2+Math.floor(k/46)*14;
    const id=data.candidates[k][0];
    const label=["ruled out","open","correct"][v+1];
    return '<rect data-i="'+k+'" x="'+x+'" y="'+y+'" width="11" height="11" rx="1.8" class="'+
      labels[v+1]+'"><title>Program '+id+' · '+label+"</title></rect>";
  });
  const flag=idx=>2+Math.floor(idx/46)*14;
  const a=2+selected%46*14, b=flag(selected);
  $("grid").innerHTML='<svg viewBox="0 0 645 197" role="img" aria-labelledby="mapTitle mapDesc">'+
    '<title id="mapTitle">Labels for 644 programs</title><desc id="mapDesc">'+
    'Open candidates are pale, rejected candidates are slate, correct candidates are green. '+
    'Select any tile or use the slider to read its result.</desc>'+marks.join("")+
    '<rect x="'+(a-1)+'" y="'+(b-1)+'" width="13" height="13" rx="2" fill="none" stroke="#be461e" stroke-width="2" pointer-events="none"/>'+
    '</svg>';
}
function jump(index) {
  const path=experiment.trace;
  cursor=Math.min(Math.max(index,0),path.length-1);
  const item=path[cursor], before=path[Math.max(cursor-1,0)];
  const active=item.status.filter(v=>v===0).length;
  const hit=item.status.filter(v=>v===1).length;
  const learned=before.status.filter(v=>v===0).length-active;
  const done=active===0;
  const query=cursor===0?lab.query(item.s,0):item.q;
  const d=item.d, success=d===null;
  put("meter",cursor+" / 16 calls");
  put("located",(644-active)+" labeled");
  put("correct",hit);
  put("open",active);
  put("ruled",644-active-hit);
  $("track").innerHTML=Array.from({length:16},(_,i)=>'<i class="'+
    (i<cursor?(path[i+1].d===null?"pass":"fail"):"")+'"></i>').join("");
  put("headline",done?hit+" correct "+(hit===1?"program":"programs"):!cursor?"Start with a guess":
    (success?"Accepted":"Rejected")+" · "+learned+" new "+(learned===1?"label":"labels"));
  put("reason",done?"All 644 labels recovered in "+cursor+" calls. A full sweep would test every candidate.":
    !cursor?"The learner knows which comparisons could matter. It has no access to the instrument’s hidden table.":
    success?"Success limits which comparisons can occur. Any program that passes all remaining possibilities is also correct.":
    "A failed comparison rules out every program that could never be correct on an instrument giving that reply.");
  put("testLabel",(cursor?"Tested program ":"Opening program ")+query.id);
  $("probe").innerHTML=query.w.map((x,i)=>"<span><small>"+["M1","N1","M2","N2","M3","N3"][i]+
    "</small>"+String(x).replace("-","−")+"</span>").join("");
  if(!cursor) {
    put("calculation","M means a possible marked cause. N means unmarked. The number gives the cause size.");
  } else if(success) {
    put("calculation","All "+book.required.size+" margins are positive. This program earns one training hit.");
  } else {
    const edge=book.required.get(d);
    put("calculation","Reply "+d+" · "+symbol([edge.x])+" against "+symbol([edge.y])+
      ". The score margin is "+score(query.w,delta(d))+". It must be positive.");
  }
  put("next",done?"Start again ↻":cursor?"Test next program →":"Test the opening →");
  $("finish").disabled=done;
  $("back").disabled=cursor===0;
  $("reset").disabled=cursor===0;
  put("tally","("+cursor+")");
  $("log").innerHTML=path.slice(1,cursor+1).map((t,i)=>{
    const k=t.status.filter(x=>x===0).length;
    const n=path[i].status.filter(x=>x===0).length-k;
    return "<tr><td>"+(i+1)+"</td><td>"+t.q.id+"</td><td>"+(t.d===null?"Accepted":"Rejected · "+t.d)+
      "</td><td>"+n+"</td><td>"+k+"</td></tr>";
  }).join("");
  inspect(query.index);
}
$("sample").addEventListener("change",change);
$("priority").addEventListener("change",change);
$("focusIndex").addEventListener("input",e=>inspect(Number(e.target.value)));
$("grid").addEventListener("click",e=>{
  const k=e.target.closest("[data-i]");
  if(k) inspect(Number(k.dataset.i));
});
$("next").addEventListener("click",()=>jump(cursor===experiment.trace.length-1?0:cursor+1));
$("finish").addEventListener("click",()=>jump(experiment.trace.length-1));
$("reset").addEventListener("click",()=>jump(0));
$("back").addEventListener("click",()=>jump(cursor-1));
change();
