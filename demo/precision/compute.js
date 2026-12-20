"use strict";

// Only scoring and visual display use floating point. Every projection,
// intersection, numerator and certificate inequality is an integer ratio.
const precisionLab = (() => {
  function check(ok,why) { if(!ok) throw new Error(why); }
  const abs = x => x<0n ? -x : x;
  const sign = x => x<0n ? -1n : x>0n ? 1n : 0n;
  function gcd(a,b) {
    a=abs(a); b=abs(b);
    while(b) [a,b]=[b,a%b];
    return a;
  }
  function safe(x) {
    const n=Number(x);
    check(Number.isSafeInteger(n),"Integer outside the portable range");
    return n;
  }
  function floor(p,d) {
    check(d>0n,"Invalid denominator");
    return p>=0n?p/d:-((-p+d-1n)/d);
  }
  const ceil = (p,d) => -floor(-p,d);
  function ratio(p,d=1n) {
    check(d!==0n,"Zero denominator");
    const v=gcd(p,d)*sign(d);
    return [p/v,d/v];
  }
  const add = ([a,b],[c,d]) => ratio(a*d+b*c,b*d);
  const sub = ([a,b],[c,d]) => ratio(a*d-b*c,b*d);
  const mul = ([a,b],[c,d]) => ratio(a*c,b*d);
  const equal = ([a,b],[c,d]) => a*d===b*c;
  const read = x => ratio(...String(x).split("/").map(BigInt));
  const fmt = ([a,b]) => b===1n ? String(a) : String(a)+"/"+b;
  const display = ([a,b]) => Number(a)/Number(b);
  const range = n => Array.from({length:n},(_,i)=>i);
  const int = v => {check(Number.isSafeInteger(v),"Expected integer");return BigInt(v);};
  const total = a => a.reduce((s,v)=>s+v,0n);
  function dot(a,b) {
    check(a.length===b.length,"Wrong vector length");
    return total(a.map((x,j)=>x*b[j]));
  }
  const nearest = x => {
    const k=Math.floor(x);
    return x-k===.5 ? k+(k%2!==0?1:0) : Math.round(x);
  };
  // Round an exact relative coordinate to 53 significant bits.
  function scaled(p,d) {
    if(!p) return 0;
    const x=abs(p);
    let power=x.toString(2).length-d.toString(2).length;
    if((power<0 ? x<<BigInt(-power) : x)<(power<0 ? d : d<<BigInt(power))) --power;
    const shift=52-power;
    const a=shift<0?x:x<<BigInt(shift), b=shift<0?d<<BigInt(-shift):d;
    let q=a/b;
    const r=(a%b)*2n;
    if(r>b || (r===b && q%2n)) ++q;
    return Number(sign(p)*q)*2**(-shift);
  }
  function sum(values) {
    let a=0,b=0;
    for(const x of values) {
      const v=a+x;
      b+=Math.abs(a)>=Math.abs(x)?(a-v)+x:(x-v)+a;
      a=v;
    }
    return a+b;
  }
  function step(a,sgn) {
    return [...a,0n].map((v,i)=>v+(i?sgn*a[i-1]:0n));
  }
  function binom(n,k) {
    if(k<0 || k>n) return 0n;
    let x=1n;
    for(let i=1;i<=k;i++) x=x*BigInt(n+1-i)/BigInt(i);
    return x;
  }
  function chart(spec) {
    const {n,k,future}=spec, s=n-k;
    const origin=range(n+1).map(()=>0n);
    for(let j=0;j<=k;j++) {
      const w=future.length ? total(future.map(t=>binom(t+j-1,j))) : BigInt(j===k);
      for(let i=0;i<=j;i++) origin[i]+=(i%2?-1n:1n)*w*binom(j,i);
    }
    let p=[1n];
    for(let j=0;j<=k;j++) p=step(p,-1n);
    const columns=range(s).map(j=>{
      const h=Math.floor((s-1-j)/2);
      const row=range(n+1).map(i=>(h%2?-1n:1n)*(p[i-h]||0n));
      p=step(p,1n);
      return row;
    });
    return {origin,columns};
  }
  const pop = mask => {let size=0;while(mask){mask&=mask-1;size++;}return size;};
  function point(v,n) {
    const g=v.reduce(gcd,0n);
    const row=v.map(x=>x/g);
    let pos=0,neg=0;
    row.slice(-n-1).forEach((x,i)=>{if(x>0n)pos|=1<<i; if(x<0n)neg|=1<<i;});
    return {row,pos,neg};
  }
  function compare(a,b) {
    for(let i=0;i<a.row.length;i++) if(a.row[i]!==b.row[i]) return a.row[i]<b.row[i]?-1:1;
    return 0;
  }
  function cut(points,j,t,gain,spec,depth,work) {
    const positive=[],negative=[],set=new Map();
    for(const p of points) {
      const d=gain*p.row[j+1]-t*p.row[0];
      if(!d) set.set(p.row.join(","),p);
      else (d>0n?positive:negative).push([abs(d),p]);
    }
    work.pairs+=positive.length*negative.length;
    for(const [a,v] of positive) for(const [b,w] of negative) {
      if((v.pos&w.neg)||(v.neg&w.pos)||pop(v.pos|v.neg|w.pos|w.neg)>spec.k+depth+3) continue;
      const p=point(v.row.map((x,i)=>b*x+a*w.row[i]),spec.n);
      work.blends++;
      set.set(p.row.join(","),p);
    }
    check(set.size,"An expected section was empty");
    work.sections++;
    work.largest=Math.max(work.largest,set.size);
    return [...set.values()].sort(compare);
  }
  function options(points,free,gain,work) {
    const result=[];
    for(const j of free) {
      work.projections+=points.length;
      let left=points[0].row,right=left;
      for(const {row} of points) {
        if(row[j+1]*left[0]<left[j+1]*row[0]) left=row;
        if(row[j+1]*right[0]>right[j+1]*row[0]) right=row;
      }
      const a=ceil(left[j+1]*gain,left[0]),b=floor(right[j+1]*gain,right[0]);
      if(b<a) return [];
      const low=scaled(left[j+1]*gain-a*left[0],left[0]);
      const high=scaled(right[j+1]*gain-a*right[0],right[0]);
      result.push({j,a,b,low,high,span:high-low,width:safe(b-a+1n)});
    }
    return result;
  }
  function describe(points,axes,gain) {
    const n=points.length,smallest=Math.min(...axes.map(x=>x.width)),span=Math.min(...axes.map(x=>x.span));
    for(const a of axes) {
      const values=points.map(({row:r})=>scaled(r[a.j+1]*gain-a.a*r[0],r[0]));
      const mean=sum(values)/n, sd=Math.sqrt(sum(values.map(v=>(v-mean)**2))/n);
      const mid=(a.low+a.high)/2, t=Math.max(0,Math.min(a.width-1,Math.floor(mid+.5)));
      const left=values.filter(x=>x<t).length,right=values.filter(x=>x>t).length;
      const length=Math.max(a.span,1e-12);
      a.rarity=Math.abs(mean-nearest(mean))/Math.max(sd,1e-10);
      a.edge=Math.min(-a.low,a.high-a.width+1);
      a.features=[Math.log(a.width),Math.log(Math.max(a.span,1e-10)),Math.log(Math.max(sd,1e-10)),
        Math.abs(mean-t)/length,a.edge/length,Math.max(-a.low,a.high-a.width+1)/length,
        Math.abs(mid-t)/length,Math.abs(mid-mean)/length,4*left*right/(n*n),(n-left-right)/n,
        sd/length,Math.log1p(Math.min(1e6,a.rarity)),a.j/8,Math.abs(mid-nearest(mid)),Math.log(n)/4,
        axes.length/8,Number(a.width===smallest),Number(a.span===span)];
    }
  }
  function decide(points,axes,gain,policy,scale) {
    describe(points,axes,gain);
    const learned=typeof policy==="object";
    for(const item of axes) {
      if(learned) {
        const x=item.features.map((v,i)=>v*scale[i]);
        const h=policy.bias.map((b,i)=>Math.tanh(x.reduce((s,v,j)=>s+v*policy.matrix[j][i],0)+b));
        const value=x.reduce((s,v,i)=>s+v*policy.direct[i],0)+h.reduce((s,v,i)=>s+v*policy.out[i],0);
        check(Number.isFinite(value),"Invalid model output");
        item.score=nearest(value*1e7)/1e7;
      } else {
        check(["corner","tail","mrv-span"].includes(policy),"Unknown rule");
        item.score=policy==="corner"?-item.edge:policy==="tail"?item.rarity:-item.span;
      }
    }
    return axes.reduce((a,b)=>!learned&&a.width!==b.width ? (a.width<b.width?a:b) : (b.score>a.score?b:a));
  }
  function* labels(axis) {
    const mid=(axis.low+axis.high)/2;
    const n=axis.width,start=Math.max(0,Math.min(n-1,Math.floor(mid+.5)));
    const direction=mid>=start?1:-1;
    yield axis.a+BigInt(start);
    for(let k=1;k<=Math.max(start,n-1-start);k++) {
      for(const t of [start+direction*k,start-direction*k]) if(t>=0&&t<n) yield axis.a+BigInt(t);
    }
  }
  function solve(problem,policy,scale,override=null) {
    const {spec,vertices}=problem,s=spec.n-spec.k;
    check(s>0&&spec.n<30&&vertices.length,"Unsupported grid");
    const root=vertices.map(v=>point(v.map(BigInt),spec.n)).sort(compare);
    const {origin,columns}=chart(spec),trace=[],history=[];
    const work={visited:0,comparisons:0,sections:0,pairs:0,blends:0,largest:0,decisions:0,terminal:0,dead:0,projections:0};
    function walk(points,free,gain,coords) {
      check(work.sections<512&&work.pairs<200000&&work.blends<16384,"Trial exceeded the registered budget");
      work.visited++;
      const axes=options(points,free,gain,work);
      if(!axes.length){work.dead++;return null;}
      let axis=axes[0];
      if(axes.length>1) {
        work.decisions++;
        work.comparisons+=axes.length;
        const best=decide(points,axes,gain,policy,scale);
        axis=override?.step===trace.length?axes.find(a=>a.j===override.axis):best;
        check(axis,"This coordinate is unavailable");
        trace.push({gain:Number(gain),points:points.length,axis:axis.j,original:best.j,
          actions:axes.map(a=>({j:a.j,lo:safe(a.a),hi:safe(a.b),score:a.score}))});
      }
      const rest=free.filter(k=>k!==axis.j);
      for(const t of labels(axis)) {
        coords[axis.j]=t;
        if(!rest.length) {
          work.terminal++;
          return origin.map((v,i)=>safe(v*gain+total(columns.map((c,j)=>c[i]*coords[j]))));
        }
        const child=cut(points,axis.j,t,gain,spec,s-free.length,work);
        const answer=walk(child,rest,gain,coords);
        if(answer) return answer;
      }
      return null;
    }
    for(let bits=0;bits<=80;bits++) {
      const start=work.sections+work.blends;
      const x=walk(root,range(s),1n<<BigInt(bits),Array(s).fill(0n));
      history.push({bits,expense:work.sections+work.blends-start,feasible:!!x});
      if(x) return {bits,x,trace,work,history,expense:work.sections+work.blends};
    }
    throw new Error("Precision limit reached");
  }

  function response(spec) {
    const {k,future}=spec;
    return range(k+1).map(j=>{
      if(future.length) return total(future.map(t=>(-int(t))**BigInt(j)));
      return j===k?range(k).reduce((p,i)=>p*(-BigInt(i+1)),1n):0n;
    });
  }
  function moments(row,goal,gain) {
    for(let j=0;j<goal.length;j++) {
      const actual=total(row.map((v,i)=>v*BigInt(i)**BigInt(j)));
      check(actual===gain*goal[j],"Polynomial test failed at degree "+j);
    }
  }
  function cardinal(nodes,site,goal) {
    let p=[1n],d=1n;
    for(const j of nodes) {
      if(j===site) continue;
      p=[0n,...p].map((v,i)=>v-int(j)*(p[i]||0n));
      d*=int(site)-int(j);
    }
    return ratio(dot(p,goal),d);
  }
  function verify(record,expected) {
    const {k,n,future,noise,numerator,bits,support,dual}=record;
    check([k,n,bits].every(Number.isSafeInteger)&&k>0&&n>k&&n<30&&bits>=0&&bits<=80,"Grid or precision mismatch");
    check(noise.length===n+1&&[...future,...noise].every(x=>Number.isSafeInteger(x)&&x>0),"Invalid input bounds");
    if(expected) {
      check(n===expected.n && k===expected.k && future.join()===expected.future.join() &&
        noise.join()===(expected.noise.length?expected.noise:Array(n+1).fill(1)).join() &&
        expected.tolerance===record.tolerance,"Different filter request");
    }
    const cap=read(record.tolerance);
    check(equal(cap,[1n,100n]),"Different tolerance");
    const w=noise.map(int),goal=response(record);
    check(support.length===k+1 && support.every((v,i)=>Number.isSafeInteger(v)&&v>=0&&v<=n&&(!i||v>support[i-1])),"Invalid support");
    const g=dual.map(read);
    check(g.length===w.length&&g.every(([a,b],i)=>abs(a)<=w[i]*b),"Dual exceeds input bounds");
    let poly=g;
    for(let j=0;j<=k;j++) poly=poly.slice(1).map((x,i)=>sub(x,poly[i]));
    check(poly.every(([a])=>!a),"Dual degree is too high");
    let norm=[0n,1n],product=[0n,1n];
    for(const i of support) {
      const q=cardinal(support,i,goal);
      norm=add(norm,[abs(q[0])*w[i],q[1]]);
      product=add(product,mul(q,g[i]));
    }
    check(norm[0]>0n&&equal(norm,product)&&equal(norm,read(record.real)),"Real minimum has no matching dual");
    const gain=1n<<BigInt(bits), x=numerator.map(int);
    check(x.length===n+1,"Missing coefficient");
    moments(x,goal,gain);
    const cost=ratio(dot(w,x.map(abs)),gain);
    const limit=mul(norm,add(cap,[1n,1n]));
    check(sub(cost,limit)[0]<=0n,"Noise bound exceeded");
    const nodes=[];
    if(bits) {
      const previous=gain/2n;
      const b=range(k+1);
      const origin=range(n+1).map(i=>{
        if(i>k) return 0n;
        const [p,d]=mul(cardinal(b,i,goal),[previous,1n]);
        check(d===1n,"Invalid proof origin");
        return p;
      });
      moments(origin,goal,previous);
      // Rebuild the integer directions using binomial coefficients.
      const basis=range(n-k).map(j=>{
        const h=Math.floor((n-k-1-j)/2);
        const column=range(n+1).map(i=>total(range(j+1).map(z=>
          ((i-z)%2===0?1n:-1n)*binom(k+1,i-h-z)*binom(j,z))));
        moments(column,goal,0n);
        return column;
      });
      function visit(node,base,free,depth,path) {
        check(Array.isArray(node)&&node.length===4,"Proof step missing");
        const [j,left,right,children]=node;
        check(free.includes(j)&&Array.isArray(children),"Coordinate already fixed");
        const remaining=free.filter(z=>z!==j);
        const values=[left,right].map((bound,index)=>{
          const [den,...q]=bound.map(int);
          check(den>0n&&q.length===n+1&&q.every((x,i)=>abs(x)<=den*w[i]),"Supporting sum is invalid");
          check(remaining.every(z=>dot(q,basis[z])===0n),"Supporting sum depends on an unresolved coordinate");
          const slope=dot(q,basis[j]);
          check(index?slope>0n:slope<0n,"Invalid slope");
          return ratio(den*previous*limit[0]-dot(q,base)*limit[1],limit[1]*slope);
        });
        const lo=ceil(...values[0]),hi=floor(...values[1]);
        check(BigInt(children.length)===(hi<lo?0n:hi-lo+1n),"Missing or extra branch");
        check(remaining.length||!children.length,"An integer solution remains");
        const entry={j,lo:safe(lo),hi:safe(hi),bounds:values.map(fmt),depth,path,children:[]};
        nodes.push(entry);
        for(let i=0;i<children.length;i++) {
          const t=lo+BigInt(i);
          entry.children.push(nodes.length);
          visit(children[i],base.map((a,z)=>a+t*basis[j][z]),remaining,depth+1,[...path,[j,safe(t)]]);
        }
      }
      visit(record.proof,origin,range(n-k),0,[]);
    } else check(record.proof===null,"No preceding gain");
    return {nodes,minimum:fmt(norm),limit:fmt(limit),cost:fmt(cost),
      excess:fmt(sub(mul(cost,[norm[1],norm[0]]),[1n,1n])),moments:k+1};
  }
  function readings(spec) {
    // Polynomial with a simple next value, or an eighth-degree integer
    // polynomial with unit eighth derivative.
    if(spec.future.length) return range(spec.n+1).map(i=>100-5*i+i*i);
    return range(spec.n+1).map(i=>{
      const t=i-7;
      return safe(t<0?binom(7-t,8):binom(t,8));
    });
  }
  function measure(record,inputs) {
    check(inputs.length===record.n+1,"Input count mismatch");
    const flip=record.future.length||record.k%2===0?1n:-1n;
    const gain=1n<<BigInt(record.bits);
    const terms=inputs.map((x,i)=>mul(read(x),[flip*int(record.numerator[i]),gain]));
    return fmt(terms.reduce(add,[0n,1n]));
  }
  function result(data,key,actor,override=null) {
    const spec=data.cases[key].spec;
    const run=solve(data.cases[key],data.models[actor]||actor,data.scale,override);
    const certificate={...data.checks[key],numerator:run.x,bits:run.bits};
    return {...run,certificate,check:verify(certificate,spec)};
  }
  return {solve,result,verify,readings,measure,number:x=>display(read(x))};
})();
if(typeof module==="object")module.exports=precisionLab;
