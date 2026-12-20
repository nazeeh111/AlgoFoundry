"use strict";
const EditLab=(()=>{
  const operations=[[0,0,0],[0,0,1],[0,1,0],[0,1,1],[1,0,1],[1,1,1]];
  const widths=[6,4,2,2];
  const edge=(a,b)=>a<b?a+"-"+b:b+"-"+a;
  function check(ok,what){if(!ok)throw Error(what)}
  function graph(lake){
    const n=lake.faces.length;
    const g=Array.from({length:n},()=>[]);
    for(let i=0;i<n;i++)for(let j=i+1;j<n;j++){
      if(lake.faces[i].filter(v=>lake.faces[j].includes(v)).length===2){
        g[i].push(j);g[j].push(i);
      }
    }
    check(JSON.stringify(g)===JSON.stringify(lake.adjacency),"Mismatched face graph");
    return g;
  }
  function decode(head){
    const rows=head.logits;
    check(head.architecture==="AF-edits-1"&&rows.length===widths.length,"Wrong charge program");
    const code=rows.map((r,i)=>{
      check(r.length===widths[i]&&r.every(Number.isFinite),"Invalid weights");
      return r.indexOf(Math.max(...r));
    });
    check(code.every((v,i)=>v===head.code[i]),"Charge checkpoint does not decode");
    return code;
  }
  function circuit(g,matched){
    const n=g.length;
    const terms=g.map((row,i)=>new Set([i,...row]));
    const ops=[],values=g.map((_,i)=>1n<<BigInt(i));
    function add(x,y){
      check((values[x]&values[y])===0n,"An input would be counted twice");
      values.push(values[x]|values[y]);
      ops.push([x,y,0,0,0]);
      return n+ops.length-1;
    }
    for(const [u,v] of matched){
      const k=add(u,v);
      for(const i of [u,v]){
        check(terms[i].delete(u)&&terms[i].delete(v),"Missing pair");
        terms[i].add(k);
      }
    }
    const out=terms.map((set,i)=>{
      const xs=[...set].sort((a,b)=>a-b);
      const id=xs.reduce(add);
      check(values[id]===g[i].reduce((t,v)=>t|(1n<<BigInt(v)),1n<<BigInt(i)),"Wrong triangle sum");
      return [id,0,0,0];
    });
    return {task:"joint",inputs:n,ops,out};
  }
  function solve(lake,forbidden,head){
    const g=graph(lake),keys=[...new Set(forbidden)];
    const edges=g.flatMap((row,u)=>row.filter(v=>v>u).map(v=>[u,v]));
    check(edges.length===g.length-1&&keys.every(k=>edges.some(([u,v])=>edge(u,v)===k)),"Invalid restriction");
    const allowed=edges.filter(([u,v])=>!keys.includes(edge(u,v)));
    const order=[0],parent=new Map([[0,-1]]);
    for(const u of order)for(const v of g[u]){
      if(!parent.has(v)){parent.set(v,u);order.push(v)}
    }
    check(order.length===g.length,"Disconnected face graph");
    const code=decode(head),op=operations[code[0]],unary=[code[1]>>1,code[1]&1];
    const neutral=op[0]===0&&op[1]===1?0:op[1]===0&&op[2]===1?1:0;
    const bits=[],paid=[],matched=[],cover=[];
    for(let i=order.length-1;i>=0;i--){
      const u=order[i];
      const children=g[u].filter(v=>v!==parent.get(u)&&!keys.includes(edge(u,v)));
      const inputs=children.map(v=>bits[v]);
      const z=inputs.length?inputs.reduce((a,b)=>op[a+b]):neutral;
      bits[u]=unary[z];
      paid[u]=code[2+bits[u]];
      if(paid[u]){
        const v=children.find(v=>!paid[v]);
        check(v!==undefined,"No witness for a claimed saving");
        matched.push([Math.min(u,v),Math.max(u,v)]);
        cover.push(u);
      }
    }
    matched.sort((a,b)=>a[0]-b[0]||a[1]-b[1]);cover.sort((a,b)=>a-b);
    check(new Set(matched.flat()).size===2*matched.length&&matched.length===cover.length,"Conflicting savings");
    check(allowed.every(([u,v])=>cover.includes(u)||cover.includes(v)),"Upper bound failed");
    const program=circuit(g,matched),direct=edges.length*2;
    check(program.ops.length===direct-matched.length,"Incorrect addition count");
    return {code,bits,allowed,matched,cover,edges,forbidden:keys,direct,minimum:program.ops.length,program};
  }
  return {solve,graph,edge,decode};
})();
if(typeof module!=="undefined"&&module.exports)module.exports=EditLab;
