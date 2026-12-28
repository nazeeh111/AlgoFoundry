/* Shared vector geometry for the live display and the printable example. */
(function (root) {
  "use strict";
  const library = typeof module === "object" && module.exports ? require("./engine.js") : root.TileLab;
  const round = v => Number(v.toFixed(3));
  const rect = (x,y,w,h,attrs="") => '<rect x="'+round(x)+'" y="'+round(y)+
    '" width="'+round(w)+'" height="'+round(h)+'" '+attrs+'/>';
  const set = (obj,values) => { for (const [k,v] of Object.entries(values)) obj.setAttribute(k,v); };
  function figure(s,side,layout) {
    const {width,height}=layout;
    const {stack}=library.blocks(s.runs,width,height);
    const totalX=s.bits%2 ? 2*s.m : 4*s.m, totalY=2*s.m;
    const size=Math.min(433/totalX,245/totalY);
    const ox=(462-size*totalX)/2, oy=134+size*totalY/2;
    const atX=k=>ox+k*size, atY=k=>oy-k*size;
    const tileW=size*width,tileH=size*height;
    const shade=side+"-shade", tile=side+"-tile", cell=side+"-cell";
    const line=Math.min(1.8,size*.12);
    const drawEdges=size>=2.3;
    let parts=['<defs><pattern id="'+shade+'" patternUnits="userSpaceOnUse" width="7" height="7" patternTransform="rotate(40)">',
      '<rect width="7" height="7" fill="#ffdfb7"/><rect width="2" height="7" fill="#d78c45"/></pattern>',
      '<pattern id="'+cell+'" patternUnits="userSpaceOnUse" width="'+size+'" height="'+size+'" x="'+ox+'" y="'+oy+'">',
      '<rect width="'+size+'" height="'+size+'" fill="#95dfc4" stroke="#e0faf0" stroke-width="1.15"/></pattern>',
      '<pattern id="'+tile+'" patternUnits="userSpaceOnUse" width="'+tileW+'" height="'+tileH+'" x="'+ox+'" y="'+oy+'">',
      '<rect width="'+tileW+'" height="'+tileH+'" fill="none" stroke="#175849" stroke-width="'+line+'"/></pattern></defs>'];
    const box=(left,right,count,extra="")=>rect(atX(left*width),atY(count*height),
      (right-left)*tileW,count*tileH,extra);
    for(const run of stack) parts.push(box(...run,'fill="url(#'+shade+')"'));
    let last=0;
    for(const [end,top] of s.runs) {
      parts.push(rect(atX(last),atY(top),(end-last)*size,top*size,
        'fill="'+(drawEdges?"url(#"+cell+")":"#77cbb1")+'"'));
      last=end;
    }
    const cols=[];
    for(const [i,j,h] of stack) {
      for(let a=i;a<j;a++) cols.push(h);
      if (drawEdges) {
        parts.push(box(i,j,h,'fill="url(#'+tile+')" stroke="#175849" stroke-width="'+(line*.65)+'"'));
      } else {
        // When each cell is subpixel, only draw separations that can be resolved.
        if(tileH>=3) for(let b=1;b<h;b++) {
          parts.push(rect(atX(i*width),atY(b*height),(j-i)*tileW,.75,'fill="#206b5f"'));
        }
        if(tileW>=3) for(let a=i+1;a<j;a++) {
          parts.push(rect(atX(a*width),atY(h*height),.75,h*tileH,'fill="#206b5f"'));
        }
      }
    }
    // The stepped edge outlines every occupied block, including all padding.
    let outline="M"+atX(0)+" "+oy;
    for(const [i,j,h] of stack) outline+="V"+atY(h*height)+"H"+atX(j*width);
    parts.push('<path d="'+outline+'V'+oy+'Z" stroke="#12483f" fill="none" stroke-width="1.5"/>');
    for (const [i,j,h] of stack) parts.push(box(i,j,h,'fill="transparent" data-zone=""'));
    parts.push('<rect class="cursor" visibility="hidden"/>');
    return {markup:parts.join(""),scaled:totalX>totalY,ox,oy,tileW,tileH,cols,atX,atY};
  }
  if (typeof module==="object" && module.exports) module.exports=figure;
  else root.tileFigure=figure;
})(globalThis);
