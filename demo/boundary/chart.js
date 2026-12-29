/* A shrinking space-time grid. The drawing never feeds values back to the solver. */
"use strict";
globalThis.BoundaryChart = (() => {
  const colors=["#007968","#ba531d","#335fa5"], ink="#102f37", dim="#4a636b";
  const abs=x=>x<0n?-x:x;
  const display=z=>"("+z.join(", ").replaceAll("-","−")+")";
  const name=c=>Boundary.names[c];
  const round=x=>Number(x.toFixed(2));
  function largest(z){
    const v=z.map(abs);
    const c=v.reduce((a,b,i)=>b>v[a]?i:a,0);
    return v[c]===0n?-1:c;
  }
  function label(x,y,t,size=15,color=dim,anchor="start",weight=500){
    return `<text x="${round(x)}" y="${round(y)}" font-size="${size}" fill="${color}" text-anchor="${anchor}" font-weight="${weight}">${t}</text>`;
  }
  function rect(x,y,w,h,fill,curve=0,extras=""){
    return `<rect x="${round(x)}" y="${round(y)}" width="${round(w)}" height="${round(h)}" rx="${curve}" fill="${fill}"${extras}/>`;
  }
  function chart(s,time){
    const {n,grid,paid,opened}=s;
    const left=56, top=52, width=602,height=345,dx=width/(n+1),dy=height/(n+1);
    const x=i=>left+i*dx,y=t=>top+t*dy;
    const c=largest(grid[time][0]);
    const head=`Step ${time} of ${n}. Left edge ${display(grid[time][0])}. Read initial sites ${paid.join(", ")}.${opened===null?"":" Calibrate at step "+opened+"."}`;
    const out=[`<svg xmlns="http://www.w3.org/2000/svg" role="img" aria-label="${head}" viewBox="0 0 680 424" font-family="Geist, Arial, sans-serif"><title>${head}</title>`];
    out.push(label(paid.includes(0)?left+44:left,23,"Initial site",15,ink,"start",650));
    const ticks=n<25?5:10;
    for(let i=0;i<=n;i++){
      const read=paid.includes(i);
      if(read){
        const mid=x(i+.5);
        out.push(label(mid,30,i,15,ink,"middle",700),
          `<path d="M${round(mid-5)} 36h10l-5 7z" fill="${ink}"/>`);
      }else if(i%ticks===0&&!paid.some(k=>Math.abs(i-k)*dx<26))out.push(label(x(i+.5),43,i,13,dim,"middle"));
    }
    out.push(label(44,42,"Step",13,dim,"end"));
    const maxBits=grid.reduce((v,row)=>Math.max(v,...row.map(z=>Math.max(...z.map(y=>abs(y).toString(2).length)))),1);
    const space=dy>11?2:1.25;
    for(let t=0;t<=n;t++){
      const row=grid[t],on=t===time;
      const end=x(row.length);
      if(on)out.push(rect(5,y(t)-1,end+1,dy+2,"#153740",4));
      if(on||((t%ticks===0||t===n)&&Math.abs(t-time)*dy>14&&(t===n||Math.abs(t-n)*dy>13)))
        out.push(label(41,y(t+.5)+4.5,t,13,on?"#ffffff":dim,"end",on?700:500));
      for(let i=0;i<row.length;i++){
        const z=row[i],k=largest(z);
        const bits=k<0?0:abs(z[k]).toString(2).length;
        const shade=(i===0||on)?1:round(.53+.47*bits/maxBits);
        out.push(`<g><title>Step ${t} · Site ${i} · ${display(z)}</title>`,
          rect(x(i)+space/2,y(t)+space/2,dx-space,dy-space,k<0?"#e2e8e6":colors[k],
            dy>11?2:1,` opacity="${shade}"`),"</g>");
      }
      if(t===opened){
        const line=y(t+.5);
        out.push(`<circle cx="15" cy="${round(line)}" r="4" fill="${on?"#fff":"#183943"}"/>`);
      }
    }
    for(const i of paid)out.push(rect(x(i)+.5,top+.5,dx-1,dy-1,"none",3,' stroke="#fff" stroke-width="5"'),
      rect(x(i)+.5,top+.5,dx-1,dy-1,"none",3,' stroke="#122f35" stroke-width="2.5"'));
    out.push(label(56,418,"↑  Left edge",14,dim,"start",550));
    out.push(label(650,267,`Left edge at step ${time}`,16,dim,"end",550),
      label(650,303,display(grid[time][0]),30,ink,"end",650),
      label(650,331,"Channel "+name(c),18,colors[c],"end",680));
    for(let i=0;i<3;i++){
      const start=350+105*i;
      out.push(rect(start,376,15,15,colors[i],3),label(start+22,389,"Channel "+name(i),14,ink,"start",550));
    }
    out.push("</svg>");
    return out.join("");
  }
  function preview(){
    const s=Boundary.experiment(20,4,"final");
    const out=['<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1100 510" font-family="Arial, sans-serif" role="img" aria-label="Sites 18 and 20 predict channel A. A full simulation agrees after 20 steps."><title>Two sites predict the signal</title>',
      rect(0,0,1100,510,"#f6f9f7",15),rect(1,1,1098,508,"none",15,' stroke="#c4d7d1" stroke-width="2"'),
      label(33,43,"Direct simulation",24,ink,"start",650),
      label(686,42,"Input 04   /   20 steps",16,dim,"end"),
      '<g transform="translate(20 62)">',chart(s,s.opened).replace('viewBox=','width="680" height="424" viewBox='),"</g>",
      rect(720,16,364,478,"#113c3b",11),label(749,61,"Trained policy",18,"#b6e3d6"),
      label(749,105,`Calibrate at step ${s.opened}`,30,"white","start",650),
      label(749,145,"Read sites "+s.paid.join(" and "),21,"#fff"),
      label(749,178,"Take 4 × their difference, mod 13",17,"#c6e1db"),
      '<path d="M750 209h302" stroke="#4d716e"/>',
      label(749,246,"Distance to a multiple of 13",16,"#cae5dc")];
    for(let i=0;i<3;i++){
      const v=s.scores[i],yy=274+i*35;
      out.push(label(750,yy+13,name(i),17,"white","start",600),
        rect(780,yy,219,14,"#3b605f",3));
      if(v)out.push(rect(780,yy,219*v/6,14,["#83e2c0","#ffb078","#9bbef9"][i],3));
      out.push(label(1044,yy+13,v,18,"#fff","end",650));
    }
    out.push(label(749,415,"Channel "+name(s.winner)+" wins",27,"white","start",630),
      label(749,452,"Matches the direct simulation",17,"#b6e3d6"),"</svg>");
    return out.join("")+"\n";
  }
  return {largest,display,chart,preview};
})();
