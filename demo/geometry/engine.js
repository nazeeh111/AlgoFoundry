"use strict";
(function(root){
  // Integer numerators throughout. Display rounding never affects a decision.
  const unit=32768;
  function check(flag,msg){ if(!flag) throw new Error(msg); }
  const abs=x=>x<0n?-x:x;
  const sum=xs=>xs.reduce((a,b)=>a+b,0n);
  function gcd(a,b){
    a=abs(a);b=abs(b);
    while(b)[a,b]=[b,a%b];
    return a;
  }
  function vector(z,d){
    const common=z.reduce(gcd,d);
    return {z:z.map(x=>x/common),d:d/common};
  }
  function fraction(text){
    const [n,d=1n]=text.split("/").map(BigInt);
    check(d>0n,"Denominator");
    return [n,d];
  }
  function nearest(a,d){
    let left=a/d;
    if(a<0n && a%d!==0n) left--;
    const r=2n*(a-d*left);
    return left+BigInt(r>d||(r===d && left%2n!==0n));
  }
  function isqrt(n){
    check(n>=0n,"Negative variance");
    if(n<2n) return n;
    let u=1n<<BigInt(Math.ceil(n.toString(2).length/2));
    for(;;){
      const v=(u+n/u)/2n;
      if(v>=u)return u;
      u=v;
    }
  }
  const integer=x=>{const t=Number(x);check(Number.isSafeInteger(t),"Display overflow");return t;};
  const shift=(v,{axis,p,c},q)=>{
    const delta=q*v.d-v.z[axis];
    return vector(v.z.map((x,i)=>p*x+c[i]*delta),v.d*p);
  };
  function build(item){
    const s=item.matrix.length,n=item.target.length,g=1n<<BigInt(item.bits);
    const H=item.matrix.map(r=>r.map(BigInt)),t=item.target.map(BigInt);
    const w=item.weights.map(BigInt),y=item.dual.map(BigInt),base=item.real.map(BigInt);
    const origin=base.slice(n),den=BigInt(item.den);
    const mean=item.centroid.map(BigInt),scale=BigInt(item.scale);
    const [r,rd]=fraction(item.price),[b,d]=fraction(item.budget),[t0,t1]=fraction(item.tolerance);
    const cap=b*g/d;
    check(r*BigInt(t0+t1)*d===b*rd*t1&&r>0n,"Inconsistent tolerance");
    check(t.length===n&&den>0n&&scale>0n&&w.length===n+s&&y.length===w.length&&
          base.length===w.length&&mean.length===s&&H.every(row=>row.length===n),"Problem dimensions");
    function row(z,gain){
      return t.map((v,i)=>v*gain-sum(H.map((vec,j)=>vec[i]*z[j]))).concat(z);
    }
    const norm=x=>sum(x.map((v,i)=>abs(v)*w[i]));
    check(w.every((v,i)=>v>0n&&abs(y[i])<=den*v),"Dual bound");
    check(H.every((q,j)=>sum(q.map((v,i)=>v*y[i]))===y[n+j]),"Dual response");
    check(sum(t.map((v,i)=>v*y[i]))*rd===den*r,"Dual objective");
    check(row(origin,den).every((v,i)=>v===base[i])&&norm(base)*rd===den*r,"Real optimum");
    const a=item.spread.map(v=>isqrt(BigInt(v)*(1000000n*g)**2n/BigInt(item.varianceScale)));
    const moment=sum(a);
    const features={largest:Math.max(...a.map(integer)),smallest:Math.min(...a.map(integer)),
      mean:integer(moment/BigInt(s)),
      spread:integer(isqrt(BigInt(s)*sum(a.map(v=>v*v))-moment*moment)/BigInt(s))};
    const steps={};
    for(const [kind,schedule] of Object.entries(item.schedules)){
      const used=new Set();
      steps[kind]=schedule.map(([axis,p,col])=>{
        const c=col.map(BigInt);
        check(Number.isInteger(axis)&&axis>=0&&axis<s&&!used.has(axis)&&BigInt(p)>0n&&
          c.length===s&&c[axis]===BigInt(p)&&[...used].every(i=>c[i]===0n),"Invalid projection");
        used.add(axis);
        return {axis,p:BigInt(p),c};
      });
      check(used.size===s,"Missing pivot");
    }
    function pick(weights){
      check(weights.unit===unit,"Incompatible scale");
      const name=weights.feature;
      check(!name||Object.hasOwn(features,name),"Unknown feature");
      const [geometry,tick]=!name||features[name]<=weights.threshold?weights.low:weights.high;
      return {geometry,tick};
    }
    function initial(tick){
      check(Number.isInteger(tick)&&tick>=0&&tick<=2*unit,"Outside tick range");
      const u=BigInt(unit),j=BigInt(tick);
      return vector(origin.map((x,k)=>g*((u-j)*x*scale+j*mean[k]*den)),den*scale*u);
    }
    function expand(v,step){
      const x=v.z[step.axis],q=nearest(x,v.d);
      return [q,q+(x>=v.d*q?1n:-1n)].map(choice=>shift(v,step,choice));
    }
    function complete(v,step){
      return shift(v,step,nearest(v.z[step.axis],v.d));
    }
    function submit(state,path){
      const z=state.z.map(u=>{check(u%state.d===0n,"Unfinished filter");return u/state.d;});
      const x=row(z,g),cost=norm(x);
      // Verify each clean basis response directly, then choose both
      // signs of the bounded noise to attain the worst-case deviation.
      check(t.every((v,i)=>x[i]+sum(z.map((u,j)=>H[j][i]*u))===g*v),"Response mismatch");
      const noise=x.map((v,i)=>v<0n?-w[i]:v>0n?w[i]:0n);
      check(sum(noise.map((e,i)=>x[i]*e))===cost&&cost*rd>=g*r,"Noise mismatch");
      return {path,coords:z.map(integer),row:x.map(integer),price:integer(cost),
              limit:integer(cap),passed:cost<=cap};
    }
    function solve({geometry,tick}){
      const schedule=steps[geometry];
      check(Array.isArray(schedule),"Unknown geometry");
      let beam=[{path:"",state:initial(tick)}],expanded=0;
      const trail=[];
      for(let j=0;j<s-1;j++){
        const options=[];
        for(const parent of beam){
          expanded++;
          const kids=expand(parent.state,schedule[j]);
          for(const [digit,state] of kids.entries()){
            const path=parent.path+digit;
            const result=complete(state,schedule[j+1]);
            // Forecast 1/4 of the current point and 3/4 of the next projection.
            const divisor=4n*state.d*result.d;
            const point=state.z.map((x,i)=>x*result.d+3n*result.z[i]*state.d);
            const estimate=norm(row(point,g*divisor));
            options.push({path,estimate,divisor,state,result});
          }
        }
        options.sort((a,b)=>{
          const delta=a.estimate*b.divisor-b.estimate*a.divisor;
          return delta<0n?-1:delta>0n?1:a.path<b.path?-1:a.path>b.path?1:0;
        });
        beam=options.slice(0,2);
        const axis=schedule[j].axis;
        trail.push({axis,choices:options.map((q,i)=>({path:q.path,kept:i<2,
          value:integer(q.state.z[axis]/q.state.d),
          estimate:integer(nearest(q.estimate*10000n,q.divisor))/10000}))});
      }
      const trials=[];
      for(const q of beam){
        const entry=submit(q.result,q.path);
        trials.push(entry);
        if(entry.passed) break;
      }
      check(expanded===2*s-3,"Expansion budget");
      return {geometry,tick,features,order:schedule.map(q=>q.axis),expanded,trials,trail};
    }
    function enumerate({geometry,tick}){
      // Separate diagnostic. No call from solve and no cached prices.
      const schedule=steps[geometry],results=[];
      check(Array.isArray(schedule),"Unknown geometry");
      function visit(j,state,path){
        if(j===s-1){
          results.push(submit(complete(state,schedule[j]),path));
          return;
        }
        expand(state,schedule[j]).forEach((p,i)=>visit(j+1,p,path+i));
      }
      visit(0,initial(tick),"");
      return results;
    }
    return {features,limit:integer(cap),gain:integer(g),solve,enumerate,pick};
  }
  const api={build,unit};
  if(typeof module!=="undefined" && module.exports) module.exports=api;
  else root.GeometryEngine=api;
})(globalThis);
