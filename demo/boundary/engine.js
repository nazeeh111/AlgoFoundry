/* Integer measurement compiler and direct simulator for the boundary experiment. */
"use strict";
globalThis.Boundary = (() => {
  const sizes = [17,20,26,29,35,44];
  const periods = [3,4,5,7,11,13,17,19,23,29,31,37,41,43,47,53,59];
  const names = ["A","B","C"];
  const mod = (v,p) => ((v%p)+p)%p;
  const radial = (v,p) => Math.min(mod(v,p), mod(-v,p));
  const good = (u,p) => Math.min(radial(u,p),radial(2*u,p))>2;
  const scaled = (v,p) => Math.floor((256*v+Math.floor(p/2))/p);
  const count = v => v.reduce((a,x)=>a+Number(x!==0),0);
  const tests = (...xs) => xs.map(x=>x?256:0);
  function ensure(b,msg){if(!b)throw Error(msg);}
  function coefficients(n){
    const rows=[[1n]];
    for(let i=0;i<n;i++){
      const a=rows[i].concat([0n,0n]), b=[a[0]+a[1]];
      for(let j=1;j<=i+1;j++)b.push(a[j-1]+2n*a[j]+a[j+1]);
      rows.push(b);
    }
    return rows;
  }
  function asResidues(row,p){return row.map(x=>Number(x%BigInt(p)));}
  function descriptor(n,j,p,tail,z,base){
    const lag=n-j, a=z[j], s=count(z), m=radial(a,p);
    let u=0;
    if(a!==0){u=1;while((u*a+1)%p)u++;}
    const hit=good(u,p);
    const left=count(z.slice(0,j+1)),right=count(z.slice(lag));
    let common=0,same=0,fit=0;
    for(let i=0;i<=j;i++)if(z[i]&&z[i+lag]){
      common++;
      if(z[i]===z[i+lag])same++;
      if((u*z[i]+z[i+lag])%p===0)fit++;
    }
    const floor=tail+Number(!hit), predicted=tail+left+right-common-fit;
    if(floor>=base)return null;
    const r=scaled;
    return [r(j,n),r(lag,n),r(p,n),Math.min(768,r(p,lag)),
      ...tests(lag%p===0,j%p===0,n%p===0,lag===p,lag===1,j===0,j===1,lag===p-1,
               lag===p+1,n%p===p-1,j%p===1,p>n,lag===2*p,a===0,hit),
      r(m,p),r(radial(u,p),p),...tests(m===1,m===2),
      r(s,base),r(s-base,n),r(s,n+1),r(tail,base),r(floor,base),256*(base-floor),
      r(left,j+1),r(right,j+1),r(common,left+1),r(common,right+1),
      r(fit,common+1),256*fit,r(same,common+1),
      ...tests(same===common,hit&&fit===common,common===left&&common===right,
               fit===left&&fit===right),r(predicted-base,base),
      ...tests(hit&&predicted<base,hit&&predicted===floor,s===base,tail===1,floor===1),
      r(s-tail,s)];
  }
  function make(p,t,u,vector){
    const taps=[];
    vector.forEach((value,i)=>{if(value)taps.push([i,value]);});
    return {reads:taps.length,p,t,u,taps};
  }
  function design(rows,stage,override=null){
    const weights=globalThis.BoundaryWeights[stage], n=rows.length-1, terminal=rows[n];
    ensure(Array.isArray(weights)&&weights.length===47, "Unknown checkpoint");
    const facts=periods.map(p=>({p,z:asResidues(terminal,p)}));
    let first=null;
    for(const {p,z} of facts)if(!first||count(z)<first.reads)first=make(p,-1,1,z);
    const proposals=[];
    for(const {p,z} of facts){
      if(p<11)continue;
      let tail=0;
      for(let j=n-1;j>=0;j--){
        if(z[j+1])tail++;
        if(tail>=first.reads)break;
        const x=descriptor(n,j,p,tail,z,first.reads);
        if(!x)continue;
        ensure(x.length===47,"Wrong feature count");
        const value=x.reduce((s,f,i)=>s+f*weights[i],0);
        ensure(Number.isSafeInteger(value),"Lost integer precision");
        proposals.push({p,j,value});
      }
    }
    proposals.sort((a,b)=>b.value-a.value||a.p-b.p||b.j-a.j);
    const suggestion=proposals.length?proposals[0].j:null;
    const opened=override===null?suggestion:override;
    let result=first;
    if(opened!==null){
      ensure(Number.isInteger(opened)&&opened>=0&&opened<n,"Invalid calibration time");
      const earlier=rows[opened];
      for(const {p,z} of facts)if(p>=11){
        const b=asResidues(earlier,p);
        for(let u=1;u<p;u++)if(good(u,p)){
          const a=z.map((v,j)=>(u*v+(b[j]||0))%p);
          if(count(a)<result.reads)result=make(p,opened,u,a);
        }
      }
    }
    return {first,program:result,suggestion,opened};
  }
  function signals(n,seed){
    let state=seed*5077+333;
    return Array.from({length:n+1},()=>{
      state=(Math.imul(state,1664525)+1013904223)>>>0;
      const active=(state>>>12)%3;
      const amplitude=[1,-1,-2,2][state>>>30];
      const v=[0n,0n,0n];v[active]=BigInt(amplitude);
      return v;
    });
  }
  function initial(rows,truth){
    const z=[];
    for(let i=0;i<rows.length;i++){
      const slot=truth[i].slice();
      for(let j=0;j<i;j++)for(let c=0;c<3;c++)slot[c]-=rows[i][j]*z[j][c];
      z.push(slot);
    }
    return z;
  }
  function run(z){
    const grid=[z];
    while(grid[grid.length-1].length>1){
      const prev=grid[grid.length-1], next=[];
      for(let j=0;j<prev.length-1;j++){
        const value=[];
        for(let c=0;c<3;c++)value.push((j?prev[j-1][c]:-prev[0][c])+2n*prev[j][c]+prev[j+1][c]);
        next.push(value);
      }
      grid.push(next);
    }
    return grid;
  }
  function execute(program,read){
    const sum=[0n,0n,0n];
    for(const [i,a] of program.taps){
      const y=read(i);
      for(let c=0;c<3;c++)sum[c]+=BigInt(a)*y[c];
    }
    const residues=sum.map(v=>Number(v%BigInt(program.p))).map(v=>mod(v,program.p));
    const scores=residues.map(v=>radial(v,program.p));
    const maximum=Math.max(...scores);
    ensure(scores.filter(s=>s===maximum).length===1&&maximum>0,"Observation violates the promise");
    return {sum,residues,scores,winner:scores.indexOf(maximum)};
  }
  function experiment(n,seed,stage,override=null){
    ensure(sizes.includes(n)&&Number.isInteger(seed)&&seed>0,"Unknown example");
    const rows=coefficients(n), truth=signals(n,seed), z=initial(rows,truth);
    const selected=design(rows,stage,override), paid=[];
    const out=execute(selected.program,i=>{paid.push(i);return z[i];});
    const grid=run(z);
    ensure(grid.every((r,i)=>r[0].every((x,c)=>x===truth[i][c])),"Boundary dynamics failed");
    ensure(out.winner===truth[n].findIndex(v=>v!==0n),"Wrong active channel");
    return {n,seed,stage,...selected,...out,paid,grid};
  }
  return {sizes,names,coefficients,design,signals,initial,execute,run,experiment};
})();
