/* The same diagram renders the live arithmetic and the repository illustration. */
"use strict";
globalThis.SignalDrawing=(()=>{
  const {names}=SignalLab;
  const ink="#122b3a",muted="#4b6070",teal="#006b5a",red="#a33720";
  const palette=["#006d5d","#a54821","#2c5ba1"];
  const tint=["#e1f2ec","#ffebdf","#e6eefd"];
  const num=v=>String(v).replaceAll("-","−");
  const pm=v=>v>0?"+"+v:num(v);
  function label(x,y,content,size=16,color=ink,weight=550,anchor="start",extra=""){
    return `<text x="${x}" y="${y}" font-size="${size}" font-weight="${weight}" fill="${color}" text-anchor="${anchor}"${extra}>${content}</text>`;
  }
  function box(x,y,w,h,r,c,b="none",s=1){
    return `<rect x="${x}" y="${y}" width="${w}" height="${h}" rx="${r}" fill="${c}" stroke="${b}" stroke-width="${s}"/>`;
  }
  function dot(x,y,r,fill){
    return `<circle cx="${x}" cy="${y}" r="${r}" fill="${fill}"/>`;
  }
  function chart(trial){
    const {values,scores,sites,inputs,leaders,truth,correct}=trial;
    const description=`Readings ${values.map(num).join(", ")}. Scores ${scores.map(num).join(", ")}. Signal A went to ${names[truth]}. Model ${trial.result}.`;
    const y=k=>78+92*k;
    const out=[`<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 720 318" font-family="Arial, sans-serif" role="img" aria-label="${description}"><title>${description}</title>`];
    const col=(x,txt)=>label(x,22,txt,15,muted,550,"start");
    out.push(col(11,"Signal"),col(96,"Value"),col(373,"Channel"),col(477,"Reading"),col(592,"Score"));
    for(let i=0;i<3;i++){
      const shapes=y(i),goal=sites[i];
      const pos=sites.reduce((a,s,k)=>s===goal&&k<i?a+1:a,0);
      const count=sites.filter(s=>s===goal).length;
      const end=y(goal)+14*(pos-(count-1)/2);
      out.push(`<path d="M154 ${shapes} C244 ${shapes} 269 ${end} 362 ${end}" fill="none" stroke="white" stroke-width="12"/>`,
               `<path d="M154 ${shapes} C244 ${shapes} 269 ${end} 362 ${end}" fill="none" stroke="${palette[i]}" stroke-width="6" stroke-linecap="round"${i===1?' stroke-dasharray="11 7"':i===2?' stroke-dasharray="2 8"':""}/>`,
               dot(361,end,5,palette[i]));
      out.push(box(8,shapes-31,147,62,11,tint[i]),dot(33,shapes,17,palette[i]),
               label(33,shapes+6,"ABC"[i],18,"#fff",700,"middle"),
               label(139,shapes+6,pm(inputs[i]),23,palette[i],700,"end"));
      if(i===0)out.push(label(59,shapes+5,"find",14,teal,650));
    }
    for(let j=0;j<3;j++){
      const k=y(j),lead=leaders.includes(j),ok=lead&&correct;
      const border=ok?teal:lead?red:"#ccdadf";
      out.push(box(371,k-36,338,72,10,ok?"#e7f6ef":lead?"#fef0e9":"#f6f8fa",border,lead?2:1),
        label(414,k+8,names[j],24,ink,650,"middle"),label(505,k+9,num(values[j]),26,ink,550,"middle"),
        label(614,k+9,num(scores[j]),26,lead?border:ink,700,"middle"));
      if(lead){
        out.push(dot(677,k,16,border));
        if(ok)out.push(`<path d="M669 ${k}l5 5 10-11" fill="none" stroke="#fff" stroke-width="3" stroke-linejoin="round" stroke-linecap="round"/>`);
        else out.push(label(677,k+6,leaders.length===1?"×":"=",20,"#fff",700,"middle"));
      }
      if(j===truth)out.push(dot(384,k,4.5,teal));
    }
    out.push("</svg>");
    return out.join("");
  }
  function preview(){
    const all=SignalLab.train(),{sites,signs}=SignalLab.blank(1);
    const trial=SignalLab.run(1,sites,signs,all.restored.w);
    const failed=SignalLab.run(1,sites,signs,all.no_replay.w);
    const out=['<svg xmlns="http://www.w3.org/2000/svg" width="1100" height="478" viewBox="0 0 1100 478" font-family="Arial, sans-serif" role="img" aria-label="All three signals reach channel II. One replayed example drops the score of silence from minus four to minus six."><title>What changes when a lesson is replayed?</title>',
      box(1,1,1098,476,16,"#ffffff","#cfddde",2),
      label(32,53,"Where did signal A go?",31,ink,700),
      label(33,85,"58 steps    /    Two sites read    /    Modulo 29",17,muted,500),
      '<g transform="translate(25 109)">',chart(trial).replace('viewBox=','width="720" height="318" viewBox='),"</g>",
      label(33,451,"The three signed contributions add to −2 on channel II.",17,muted,500),
      box(767,16,317,446,12,"#122f39"),
      label(794,61,"Replay one lesson",25,"white",650),
      label(794,105,"3 − 1 − 1 = 1",27,"#9fe6d1",600),
      label(794,146,"Quiet channels lose two points.",16,"#d8e7e9",500),
      '<path d="M794 175h261" stroke="#557179"/>',
      label(883,210,"Before",15,"#d6e4e7",550,"middle"),
      label(1000,210,"After",15,"#d6e4e7",550,"middle")];
    for(let i=0;i<3;i++){
      const yy=248+i*41;
      out.push(label(797,yy,names[i],18,"#fff",600),
        label(883,yy,num(failed.scores[i]),22,i===1?"#cfdadd":"#ffbc98",650,"middle"),
        label(940,yy,"→",18,"#c6d8dc",400,"middle"),
        label(1000,yy,num(trial.scores[i]),22,i===1?"#9fe6d1":"#cfdadd",650,"middle"));
    }
    out.push('<path d="M794 356h261" stroke="#557179"/>',
      label(794,395,"Channel II wins",24,"white",700),
      label(794,428,"Confirmed by direct simulation",16,"#bce9dc",500),"</svg>");
    return out.join("")+"\n";
  }
  return {num,pm,chart,preview};
})();
