/* Independent browser calculation on integer scores. The exported facts
   contain measured prices and prefix observations, no precomputed minima. */
(function (root) {
  "use strict";
  const Q = 65535, UNIT = 1000000;
  function check(test, reason) {
    if (!test) throw Error(reason);
  }
  const path = id => id.toString(2).slice(1);
  const at = (pair, x) => (Q - x) * pair[0] + x * pair[1];
  const bit = (id, depth, j) => id >> (depth - 1 - j) & 1;

  function task(raw, index) {
    const prefix = new Map();
    for (const [i, a, b] of raw.prefixes) {
      check(!prefix.has(i) && [a,b].every(n => Number.isInteger(n) && Math.abs(n) <= UNIT),
            "Invalid feature");
      prefix.set(i, [a,b]);
    }
    const seen = new Map(), success = new Set();
    const cap = BigInt(raw.cap);
    for (const [id, price] of raw.trials) {
      check(!seen.has(id) && path(id).length === raw.depth, "Unexpected path");
      seen.set(id, price);
      if (BigInt(price) <= cap) success.add(id);
    }
    return {index, prefix, seen, success, name: raw.task, h: raw.depth, cap, extra: raw.extra};
  }

  // Intersect with (Q-x) a + x b >= threshold, closed integer endpoints.
  function clip(range, a, b, threshold) {
    const d = b-a, e = threshold-Q*a;
    if (d > 0) range[0] = Math.max(range[0], Math.ceil(e/d));
    else if (d < 0) range[1] = Math.min(range[1], Math.floor(e/d));
    else if (e > 0) range[0] = Q+1;
    return range[0] <= range[1];
  }

  function interval(t, id, flip) {
    const range = [0,Q];
    let p = 1;
    for (let j = 0; j < t.h; j++) {
      const c = bit(id, t.h, j), a = t.prefix.get(p)[0];
      const one = c !== Number(j === flip);
      if (!clip(range, one ? a : -a, one ? UNIT : -UNIT, one ? 1 : 0)) return null;
      p = 2*p+c;
    }
    return range;
  }

  function priorities(t, id) {
    const scores = [];
    let p = 1;
    for (let j = 0; j < t.h; j++) {
      const c = bit(id,t.h,j), s = 1-2*c, f = t.prefix.get(p);
      scores.push([s*f[0],s*f[1]]);
      p = 2*p+c;
    }
    return scores;
  }

  function compile(t) {
    const terms = [];
    for (const p of t.seen.keys()) {
      const a = interval(t,p,-1);
      if (!a) continue;
      const failed = !t.success.has(p);
      terms.push([a[0], a[1]+1, 0, Q+1, Number(failed), Number(!failed), p, 0]);
      if (!failed) continue;
      const rows = priorities(t,p);
      for (const q of t.seen.keys()) {
        if (q === p) continue;
        let j = 0;
        while (bit(p,t.h,j) === bit(q,t.h,j)) j++;
        const u = interval(t,q,j);
        if (!u || u[0]>a[1] || u[1]<a[0]) continue;
        const y = [0,Q];
        const wins = rows.every(([b,c],k) =>
          clip(y,rows[j][0]-b,rows[j][1]-c,Number(k<j)));
        if (wins) terms.push([Math.max(u[0],a[0]),Math.min(u[1],a[1])+1,
          y[0],y[1]+1,Number(!t.success.has(q)),1,p,q]);
      }
    }
    return terms;
  }

  function walk(t,x,y,forceRetry) {
    function follow(flip) {
      let id=1;
      for (let k=0;k<t.h;k++) {
        const f=t.prefix.get(id);
        if (!f) return null;
        const choice=at([f[0],UNIT],x)>0;
        id=2*id+Number(choice!==(k===flip));
      }
      return id;
    }
    const p=follow(-1);
    if (p==null || (!forceRetry && t.success.has(p))) return [p];
    const rows=priorities(t,p);
    let j=0;
    for (let k=1;k<rows.length;k++) if (at(rows[k],y)>at(rows[j],y)) j=k;
    return [p,follow(j)];
  }

  function indexGrid(data) {
    const tasks=data.cases.map(task);
    const cuts=[new Set([0,Q+1]),new Set([0,Q+1])];
    tasks.forEach(t => {
      t.terms=compile(t);
      for (const [a,b,c,d] of t.terms) {
        cuts[0].add(a).add(b);
        cuts[1].add(c).add(d);
      }
    });
    const [X,Y]=cuts.map(group => Array.from(group).sort((a,b)=>a-b));
    const map=v => new Map(v.map((x,i)=>[x,i]));
    const xi=map(X),yi=map(Y);
    for (const t of tasks) {
      t.cells=t.terms.map(([a,b,c,d,z,k,p,q]) => [xi.get(a),xi.get(b),yi.get(c),yi.get(d),z,k,p,q]);
    }
    const W=X.length,H=Y.length,n=W*H;
    function integrate(d) {
      for (let i=0;i<W-1;i++) {
        let current=0;
        for (let a=i*H;a<(i+1)*H-1;a++) {
          current+=d[a];
          d[a]=current+(i ? d[a-H]:0);
        }
      }
      return d;
    }
    function add(v,a,b,c,d,k) {
      v[a*H+c]+=k; v[b*H+c]-=k; v[a*H+d]-=k; v[b*H+d]+=k;
    }
    function field(excluded=-1,hide=-1,id=-1) {
      const cost=new Int16Array(n), resolved=new Int16Array(n);
      for (const t of tasks) for (const [a,b,c,d,z,k,u,v] of t.cells) {
        if (t.index===hide && (u===id || v===id)) continue;
        if (t.index!==excluded && z) add(cost,a,b,c,d,z);
        if (k) add(resolved,a,b,c,d,k);
      }
      return {cost:integrate(cost),resolved:integrate(resolved)};
    }
    function cell(i) {
      const u=Math.floor(i/H), v=i%H;
      return {x:X[u],endX:X[u+1]-1,y:Y[v],endY:Y[v+1]-1,
        count:(X[u+1]-X[u])*(Y[v+1]-Y[v])};
    }
    function location(x,y) {
      function locate(v,k) {
        let a=0,b=v.length-1;
        while (b>a+1) {
          const m=(a+b)>>1;
          if (v[m]<=k) a=m; else b=m;
        }
        return a;
      }
      return locate(X,x)*H+locate(Y,y);
    }
    function summarize(f) {
      let least=Infinity, winners=[];
      for (let i=0;i<W-1;i++) for(let j=0;j<H-1;j++) {
        const k=i*H+j,z=f.cost[k];
        if (z<least) { least=z; winners=[]; }
        if (z===least) winners.push(k);
      }
      let unresolved=0,count=0;
      for (const k of winners) {
        const size=cell(k).count;
        if (f.resolved[k]!==tasks.length) unresolved+=size;
        count+=size;
      }
      return {least,winners,first:cell(winners[0]),count,unresolved};
    }
    function audit() {
      const base=field(),full=summarize(base);
      const near=[];
      for (let i=0;i<W-1;i++) for (let j=0;j<H-1;j++) {
        const k=i*H+j;
        if (base.cost[k]<=full.least+2) near.push([i,j,k]);
      }
      const live=new Set(full.winners);
      const minima=[];
      let labels=0;
      for (const t of tasks) {
        labels+=t.seen.size;
        let least=Infinity, winners=[];
        for (const [i,j,k] of near) {
          let z=base.cost[k];
          for (const [a,b,c,d,loss] of t.cells) {
            if (a<=i && i<b && c<=j && j<d) z-=loss;
          }
          if (z<least) { least=z; winners=[]; }
          if (z===least) winners.push(k);
        }
        minima.push(least);
        for (const k of winners) live.add(k);
      }
      const required=tasks.map(()=>new Set());
      let pairs=0;
      for(const k of live) {
        check(base.resolved[k]===tasks.length,"Unresolved winner");
        const {x,y,count}=cell(k);
        pairs+=count;
        for (const t of tasks) {
          for (const p of walk(t,x,y,false)) {
            check(t.seen.has(p),"Unrecorded winning path");
            required[t.index].add(p);
          }
        }
      }
      const union=required.reduce((v,s)=>v+s.size,0);
      let demand=0, surplus=0, auditLabels=0;
      for(const [x,y,i,w] of data.rivals) {
        check(!live.has(location(x,y)) && Number.isInteger(w) && w>0,"Invalid challenger");
        demand+=w*(minima[i]+1);
      }
      for(const t of tasks) {
        const known=new Set(t.success);
        for (const [p,price] of t.extra) {
          check(!t.seen.has(p) && !known.has(p) && BigInt(price)<=t.cap,"Invalid audit input");
          known.add(p); auditLabels++;
        }
        const optional=new Map(),terms=new Map();
        function mask(p) {
          check(p!==null,"Missing direction");
          if (required[t.index].has(p)) return 0;
          if (!optional.has(p)) optional.set(p,1<<optional.size);
          check(optional.size<=20,"Unexpected subset count");
          return optional.get(p);
        }
        const reward=(m,w)=>terms.set(m,(terms.get(m)||0)+w);
        for(const [x,y,i,w] of data.rivals) {
          if(i===t.index) continue;
          const [p,q]=walk(t,x,y,true);
          if(known.has(p)) continue;
          reward(mask(p),w);
          if(!known.has(q)) reward(mask(p)|mask(q),w);
        }
        let peak=0;
        for(let s=0;s<(1<<optional.size);s++) {
          let value=0;
          for(let m=s;m;m&=m-1) value-=data.price;
          for(const [m,w] of terms) if((s&m)===m) value+=w;
          peak=Math.max(peak,value);
        }
        surplus+=peak;
      }
      const more=Math.ceil((demand-surplus)/data.price);
      check(union+more===labels,"No matching lower bound");
      return {labels,fullLoss:full.least,fullCount:full.count,pairs,fits:tasks.length+1,
              union,demand,surplus,more,auditLabels,price:data.price,minima};
    }
    return {tasks,X,Y,H,W,field,summarize,cell,location,audit};
  }

  root.evidenceEngine={indexGrid,walk,path};
})(globalThis);
