// Each displayed answer is computed in this page. Labels are held out
// of prediction and used for a separate comparison after reconstruction.
((root) => {
  "use strict";
  const insist = (ok, msg) => { if (!ok) throw Error(msg); };
  const sum = row => row.reduce((a, b) => a + b, 0n);
  const pair = (x,y) => x.map((v,i) => v*y[i]);
  const addEdge = (host,x) => host.map(row => sum(row.map(i => x[i])));
  const unit = host => host.map(() => 1n);
  function program(n) {
    const ops = ["Start with one edge"];
    for (let j=0;j<n;j++) {
      ops.push("Join two copies");
      for (let k=0;k<4;k++) ops.push("Add a new root");
    }
    ops.push("Join two copies");
    return ops;
  }
  function solvedTree(m, step) {
    const ops = program(m);
    insist(step>=0 && step<ops.length,"Step out of range");
    let p=[-1,0];
    for (let i=1;i<=step;i++) {
      if (ops[i]==="Join two copies") {
        const offset=p.length-1;
        p=p.concat(p.slice(1).map(a=>a===0?0:a+offset));
      } else p=[-1,...p.map(a=>a+1)];
    }
    return p;
  }
  function testTree(m,step,mode="witness") {
    const p=solvedTree(m,step);
    if(mode==="path") return p.map((_,i)=>i-1);
    if(mode==="star") return p.map((_,i)=>i?0:-1);
    insist(mode==="witness","Unknown experiment");
    return p;
  }
  function mapped(host,p) {
    const rows=new Array(p.length);
    for(let i=p.length-1;i>0;i--) {
      const v=p[i];
      const x=addEdge(host,rows[i] || unit(host));
      rows[v]=rows[v]?pair(rows[v],x):x;
      rows[i]=null;
    }
    return sum(rows[0] || unit(host));
  }
  function replay(g) {
    return g.hosts.map(host => {
      const rows=[];
      for(const op of g.nodes) {
        const [i,j]=op.operands;
        rows.push(i===undefined?unit(host):j===undefined?addEdge(host,rows[i]):pair(rows[i],rows[j]));
      }
      return sum(rows.at(-1));
    });
  }
  function verifyGraph(g) {
    const a=replay(g);
    const p=solvedTree(g.m,program(g.m).length-1);
    insist(g.expected===p.length && g.nodes.at(-1).edges+1===p.length,"Stored sizes disagree");
    insist((a[1]-a[0])===(1n<<BigInt(g.gap)),"Unexpected count difference");
    for(let t=0;t<2;t++) insist(a[t]===mapped(g.hosts[t],p),"Different answer after expansion");
    return a;
  }
  function transform(row) {
    const [p1,p2,p3,p4,p5,p6,h,j]=row.map(BigInt);
    return [p3-2n*p2+p1,p4-2n*p3+p2,p5-2n*p4+p3,p6-2n*p5+p4,
            h-3n*p3+3n*p2-p1,j-p2+3n*p3-2n*p4-h];
  }
  function terms(row,degree,start=0) {
    if(!degree) return [1n];
    const out=[];
    for(let i=start;i<row.length;i++)
      for(const x of terms(row,degree-1,i)) out.push(row[i]*x);
    return out;
  }
  function feature(raw) {
    const row=raw.map(BigInt);
    const x=transform(row.slice(0,8));
    const goal=row[8]-row[4]-2n*row[7]+2n*row[3]+row[6]-row[2];
    return [...terms(x,3),...terms(x,2).map(v=>-goal*v)];
  }
  const abs = v=>v<0n?-v:v;
  function gcd(a,b) {
    while(b!==0n) [a,b]=[b,a%b];
    return abs(a);
  }
  function exact(a,b) {
    insist(b!==0n && a%b===0n,"Inexact elimination step");
    return a/b;
  }
  function train(profiles) {
    // Fraction-free Gaussian elimination on one equation per experience.
    // Leave the unknown coefficient free, then scale the null vector
    // until it has integer entries with a common divisor of one.
    const rows=profiles.slice(0,76).map(feature);
    const q=rows[0].length;
    const pivots=[];
    let previous=1n;
    for(let j=0;j<q && pivots.length<rows.length;j++) {
      const i=pivots.length;
      let k=i;
      while(k<rows.length && rows[k][j]===0n) k++;
      if(k===rows.length) continue;
      [rows[i],rows[k]]=[rows[k],rows[i]];
      const pivot=rows[i][j];
      for(let r=i+1;r<rows.length;r++) {
        const a=rows[r][j];
        for(let c=j+1;c<q;c++) rows[r][c]=exact(pivot*rows[r][c]-a*rows[i][c],previous);
        rows[r][j]=0n;
      }
      previous=pivot;
      pivots.push(j);
    }
    insist(q===77 && pivots.length===76,"Eight-score relation is not yet unique");
    const v=Array(q).fill(0n);
    v[v.findIndex((_,i)=>!pivots.includes(i))]=previous;
    for(let i=pivots.length-1;i>=0;i--) {
      const j=pivots[i];
      v[j]=exact(-sum(pair(rows[i],v)),rows[i][j]);
    }
    let divisor=v.reduce(gcd,0n);
    if(v.find(x=>x!==0n)<0n) divisor*=-1n;
    const weights=v.map(x=>x/divisor);
    for(const r of profiles) insist(sum(pair(feature(r),weights))===0n,"Training equation failed");
    return weights;
  }
  function infer(w,x) {
    const numer=terms(x,3),denom=terms(x,2);
    return exact(sum(pair(w.slice(0,numer.length),numer)),sum(pair(w.slice(numer.length),denom)));
  }
  function forecast(w,observed) {
    insist(observed.length===8,"Supply exactly eight ordinary scores");
    const v=observed.map(BigInt);
    const x=transform(v);
    const y=infer(w,x);
    const z=infer(w,[...x.slice(0,4),x[5],y]);
    const ninth=y+v[4]+2n*v[7]-2n*v[3]-v[6]+v[2];
    const tenth=z+3n*ninth-3n*v[7]+v[6];
    return {values:[ninth,tenth],features:x,intermediate:[y,z]};
  }
  const api={program,solvedTree,testTree,mapped,replay,verifyGraph,feature,train,forecast};
  if(typeof module!=="undefined") module.exports=api;
  else root.probes=api;
})(globalThis);
