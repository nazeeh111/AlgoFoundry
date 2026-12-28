/* Deterministic SVG used by the interactive experiment and the static reference. */
(function(root) {
  "use strict";
  const ink="#123539", slate="#4c6268", green="#00735c", orange="#b54b26";
  const color=z=>z>=0?green:orange;
  const fmt=n=>n<0?"−"+(-n):n>0?"+"+n:"0";
  const sum=xs=>xs.reduce((a,b)=>a+b,0);
  const r=v=>Number(v.toFixed(2));
  function line(x,y,X,Y,tint,width=1,dash="") {
    return `<path d="M${r(x)} ${r(y)}L${r(X)} ${r(Y)}" fill="none" stroke="${tint}" stroke-width="${width}" stroke-dasharray="${dash||'none'}"/>`;
  }
  function text(x,y,word,tint=ink,size=14,align="middle",weight=500) {
    return `<text x="${r(x)}" y="${r(y)}" text-anchor="${align}" fill="${tint}" font-size="${size}" font-weight="${weight}">${word}</text>`;
  }
  function rect(x,y,w,h,tint,round=3) {
    return `<rect x="${r(x)}" y="${r(y)}" width="${r(w)}" height="${r(h)}" fill="${tint}" rx="${round}"/>`;
  }
  function spark(raw) {
    const step=140/raw.length, M=Math.max(1,...raw.map(Math.abs));
    let path=line(0,15,140,15,"#9ab4aa",.8);
    for(const [i,v] of raw.entries()){
      const height=Math.max(1.1,13*Math.abs(v)/M);
      path+=rect((i+.5)*step-Math.min(step*.34,7),v>0?15-height:15,
                 Math.min(step*.68,14),height,v?color(v):"#a1b8b1",1.2);
    }
    return `<svg aria-hidden="true" viewBox="0 0 140 30">${path}</svg>`;
  }
  function response(option,forceWidth) {
    const c=option.raw.map((x,i)=>x*option.real[i]);
    const n=c.length, W=forceWidth||Math.max(578,116+70*n);
    const inset=78, right=42, stride=(W-inset-right)/(n+1), span=stride*.64;
    const at=j=>inset+stride*(j+.5);
    const heights=[0];for(const x of c)heights.push(heights.at(-1)+x);
    const scale=Math.max(...heights.map(Math.abs),1);
    const y=z=>110-59*z/scale;
    let g=rect(0,0,W,266,"#f6f9f7",9);
    g+=line(16,110,W-12,110,"#a7bfb9",1);
    g+=text(17,28,"Change",slate,13,"start");
    g+=text(17,103,"0",slate,13,"start");
    for(let i=0;i<n;i++){
      const x=at(i), start=y(heights[i]), end=y(heights[i+1]), v=c[i];
      if(v) {
        g+=rect(x-span/2,Math.min(start,end),span,Math.max(.8,Math.abs(start-end)),color(v),2);
      } else {
        g+=line(x-span/2,start,x+span/2,start,"#96ada8",3);
      }
      const size=Math.abs(v)>9999?11:Math.abs(v)>999?12:15;
      g+=text(x,end+(v<0?19:-9),fmt(v),v?color(v):slate,size,"middle",630);
      if(i+1<n)g+=line(x+span/2,end,at(i+1)-span/2,end,slate,1.1,"3 3");
      g+=text(x,222,fmt(option.raw[i]),ink,14);
      g+=text(x,248,"×"+option.real[i],slate,13);
    }
    g+=text(17,222,"Local",slate,13,"start");
    g+=text(17,248,"Copies",slate,13,"start");
    g+=line(13,199,W-13,199,"#cddbd7");
    const center=at(n);
    g+=line(center-stride/2,20,center-stride/2,184,"#cddbd7",1.2);
    g+=text(center+5,29,"Net",slate,14);
    g+=text(center+5,104,fmt(sum(c)),ink,22,"middle",700);
    return {width:W,height:266,content:g,alt:"Contributions "+c.map(fmt).join(", ")+". Net "+fmt(sum(c))+"."};
  }
  const api={spark,response,fmt,rect,text,line,ink,slate,green,orange};
  if(typeof module==="object"&&module.exports)module.exports=api;
  else root.SensorGraph=api;
})(globalThis);
