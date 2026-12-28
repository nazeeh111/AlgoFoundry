/* Integer experiment simulator. Only example inputs and fitted weights are bundled. */
(function(root){
  "use strict";
  const C=[3,5,7,11,13,17];
  const bits=mask=>{let n=0;while(mask){n++;mask&=mask-1;}return n;};
  const range=n=>Array.from({length:n},(_,i)=>i);
  const gcd=(a,b)=>b?gcd(b,a%b):Math.abs(a);
  const dot=(x,y)=>x.reduce((s,t,i)=>s+t*y[i],0);
  const labels=(mask,d)=>range(d).filter(i=>mask&(1<<i)).map(i=>i+1);
  const positive=(ok,why)=>{if(!ok)throw Error(why);};

  // Exact for the published settings and n <= 11, including half-integer scaling.
  function weights(fitted,n,mode) {
    const model=mode==="learned"?fitted.learned:fitted.field;
    const p=mode==="normalized"?1.5:1;
    const w=[1];
    for(let i=0;i<n;i++){
      const v=[1,n,i,p,p,n*n,n*i,n*p,n*p,i*i,i*p,i*p,p*p,p*p,p*p];
      const a=dot(v,model.slice(0,15)), b=dot(v,model.slice(15));
      positive(b>0&&a>0,"Invalid transition");
      const next=w[i]*a/b;
      positive(Number.isSafeInteger(next),"Nonintegral example weights");
      w.push(next);
    }
    return w;
  }

  // Compute sensor truth independently of the model by adjacent sums.
  function difference(z) {
    let row=z.slice();
    while (row.length>1) row=row.slice(1).map((v,i)=>row[i]+v);
    return row[0];
  }
  function geometry(d,m,traces) {
    const correction=traces[0].map((_,i)=>(i%2?1:-1)-traces.reduce((s,z)=>s+z[i],0));
    const pos=[], neg=[];
    let R=1;
    for(const [i,tape] of traces.concat([correction]).entries()){
      const u=C[i]||1;
      pos.push(Math.max(0,...tape));
      neg.push(Math.max(0,...tape.map(x=>-x)));
      let remaining=pos[i]+neg[i];
      for(let b=u;remaining>0;b+=2*u) {
        if(C.every(a=>a===u||b%a!==0)){
          R=Math.max(b,R);remaining--;
        }
      }
    }
    const mult=BigInt(R);
    let q=1n;
    while(q<64n*(mult+1n)*(mult+BigInt(d)+2n))q*=2n;
    const L=q/2n;
    const P=pos.reduce((a,b)=>a+b);
    const V=L+2n*mult*BigInt(m)-2n*mult*(mult+1n)-4n*mult*BigInt(d)-BigInt(P)+mult+1n;
    function base(j,v) {
      const l=BigInt(Math.floor(R/v)), col=BigInt(v), n=BigInt(d-j);
      const odd=BigInt(v===1?P:pos[C.indexOf(v)]);
      const row=L+(4n*(mult+1n+BigInt(d))-2n*n)*l-2n*col*l*(l+1n)+odd+(V-1n)/col-l;
      return (row<<n)+1n;
    }
    return {base,R,capacity:q<<BigInt(d),target:q<<BigInt(m)};
  }
  function build(spec,fitted) {
    const [name,d,m,D,traces]=spec, k=d-m, g=geometry(d,m,traces);
    function analyze(pool,mode) {
      const j=bits(pool), n=k-j;
      if (n===0) {
        const base=g.base(j,1), diff=(pool&D)?0:-1;
        return {pool,n,j,sensor:1,base,price:base+BigInt(diff),signal:diff,direct:true};
      }
      const w=weights(fitted,n,mode), real=weights(fitted,n,"learned");
      const options=C.map((v,idx)=>{
        const raw=traces[idx].slice(0,n+1);
        const estimate=dot(raw,w), change=difference(raw);
        positive(change===dot(raw,real),"Truth disagrees with the fitted recurrence");
        const base=g.base(j,v), signal=(D&pool)?0:change;
        return {v,raw,w,real,change,estimate,base,price:base+BigInt(signal),signal};
      });
      const pick=options.reduce((x,y)=>Math.abs(y.estimate)>Math.abs(x.estimate)?y:x);
      return {pool,n,j,sensor:pick.v,options,base:pick.base,price:pick.price,signal:pick.signal};
    }
    function search(mode, override=null){
      const steps=[];
      let found=0;
      function hit(pool){
        const j=bits(pool);
        if(!pool||j>k)return Boolean(pool);
        const t=analyze(pool,mode);
        const action=(Array.isArray(override)?override:[override]).slice().reverse().find(o=>o&&(o.index===steps.length||o.size===t.j));
        if(action&&t.options){
          const o=t.options.find(x=>x.v===action.v);
          t.sensor=o.v;t.price=o.price;t.base=o.base;t.signal=o.signal;
        }
        t.found=found;
        steps.push(t);
        return t.signal===0;
      }
      const width=Math.ceil(d/m);
      for(let i=0;i<d;i+=width){
        let pool=((1<<Math.min(width,d-i))-1)<<i;
        while(bits(found)<m&&hit(pool)){
          let f=pool;
          while(bits(f)>1) {
            let left=0, right=f;
            const length=Math.floor(bits(f)/2);
            for(let j=0;j<length;j++){left|=right&-right;right&=right-1;}
            f=hit(left)?left:right;
          }
          found|=f;pool^=f;
        }
      }
      positive(bits(found)===m,"Incomplete search");
      const proposed=((1<<d)-1)^found;
      const verification=analyze(proposed,mode);
      const ok=verification.price===g.target;
      const output=ok?proposed:(1<<(k-1))-1;
      const entries=ok?g.target:g.base(k-1,1);
      positive((entries<<BigInt(bits(output)))<=g.capacity,"Invalid fallback");
      return {mode,steps,found,output,entries,ok,verification,proposed,calls:steps.length+1};
    }
    return {name,d,m,k,D,analyze,search,...g};
  }
  const api={build,weights,difference,labels,range,bits,C};
  if(typeof module==="object"&&module.exports)module.exports=api;
  else root.SensorEngine=api;
})(globalThis);
