// The dynamic program is recomputed locally. There is no lookup of experiment results.
(function (root) {
  "use strict";
  function require(ok, message) { if (!ok) throw new Error(message); }
  const validWord = (x, b) => Number.isInteger(x) && 0 <= x && x < 2 ** b;
  const bits = width => width <= 1 ? 0 : Math.ceil(Math.log2(width));
  function check(n, b, t) {
    require(Number.isInteger(n) && n >= 1 && n <= 64, "Use 1 to 64 samples.");
    require(Number.isInteger(b) && b >= 1 && b <= 24, "Use 1 to 24 input bits.");
    require(Number.isInteger(t) && 0 <= t && t <= n, "Choose a valid split.");
  }
  function best(input, b) {
    check(input.length, b, 0);
    require(input.every(x => validWord(x, b)), "A sample does not fit the chosen width.");
    const costs = Array.from({length:b}, (_,k) =>
      input.length * (k+1) + input.reduce((q,x) => q + Math.floor(x / 2 ** k), 0));
    const length = Math.min(...costs);
    return {k:costs.indexOf(length), length, costs};
  }
  function state(n, b, input, joint) {
    const t = input.length;
    check(n, b, t);
    require(input.every(x => validWord(x, b)), "Out-of-range sample.");
    const Q = Array.from({length:b+1}, (_,j) => input.reduce((s,x) => s+(x>>>j), 0));
    const r = Q.slice(0, b).map((q,i) => q-Q[i+1]);
    const start = r.findIndex(x => x<=n);
    const end = r.findIndex((x,i) => x+(n-t)*2**(b-1-i)<=n);
    const q = Q.slice(start, end+1);
    if (!joint) {
      let delta = Math.min(q.at(-1), q[0]-(start ? n+1-t : 0));
      for (let i=1;i<q.length;i++) delta = Math.min(delta, t-q[i-1]+2*q[i]);
      for (let i=0;i<q.length;i++) q[i] -= delta;
    }
    return {start, end, q};
  }
  function layer(n, b, t, joint) {
    check(n, b, t);
    const width = 2*n+1, edge = n+1-t;
    const minimum = j => n-(n-t)*2**(b-1-j);
    const cap = j => j===b-1 ? t : 2*minimum(j);
    const first = (j,q) => Math.max(q*2, q+minimum(j-1)+1);
    const last = q => Math.min(q*2+t,q+n);
    const canEnd = (j,q,free) => (j===0 || q>=edge) && (free || j>0 && q===edge);
    const table = [];
    let size = 0;
    let starts = new Float64Array(width+1), tight = starts.slice();
    for (let j=0;j<b;j++) {
      const all = new Float64Array(width), constrained = new Float64Array(width);
      for (let x=0;x<width;x++) {
        let f = Number(j===0 || x>=edge), g = Number(j>0 && x===edge);
        if (j>0) {
          const a=first(j,x), hi=last(x);
          if (a<=hi) {
            f += starts[hi+1]-starts[a];
            g += tight[hi+1]-tight[a];
            if (hi===2*x+t) g += starts[hi+1]-starts[hi]-tight[hi+1]+tight[hi];
          }
        }
        all[x]=f;
        constrained[x]=g;
        if (x<=cap(j)) size += (joint || x===0) ? f : g;
      }
      table.push([constrained,all]);
      for (let x=0;x<width;x++) {
        starts[x+1]=starts[x]+all[x];
        tight[x+1]=tight[x]+constrained[x];
      }
    }
    require(Number.isSafeInteger(size) && size>0, "Count exceeds exact range.");
    function* next(j,q,free) {
      if (j===null) {
        for (let h=0;h<b;h++) {
          for (let top=0;top<=cap(h);top++) {
            const f=joint || top===0;
            yield [h,top,f,table[h][+f][top]];
          }
        }
      } else {
        if (canEnd(j,q,free)) yield [-1,0,true,1];
        if (j>0) {
          for (let x=first(j,q);x<=last(q);x++) {
            const f=free || x===2*q+t;
            yield [j-1,x,f,table[j-1][+f][x]];
          }
        }
      }
    }
    function rank(value) {
      let id=0, j=null, v=0, flag=false;
      for (let i=value.end;i>=value.start-1;i--) {
        const stop=i<value.start;
        let found=false;
        for (const [k,x,f,count] of next(j,v,flag)) {
          if (stop ? k===-1 : k===i && x===value.q[i-value.start]) {
            require(count>0, "Empty branch.");
            j=k; v=x; flag=f; found=true;
            break;
          }
          id+=count;
        }
        require(found, "Unreachable state.");
      }
      require(id<size, "State overflow.");
      return id;
    }
    function unrank(id) {
      require(Number.isInteger(id) && 0<=id && id<size, "State ID outside this layer.");
      const q=[];
      let j=null, v=0, flag=false;
      for (;;) {
        let found=false;
        for (const [k,x,f,count] of next(j,v,flag)) {
          if (id>=count) { id-=count; continue; }
          if (k<0) return {start:j,end:j+q.length-1,q:q.reverse()};
          q.push(x);
          j=k; v=x; flag=f; found=true; break;
        }
        require(found,"Unassigned state ID.");
      }
    }
    function example(id) {
      const z=unrank(id);
      const {start:l,end:h,q}=z;
      const columns=Array(b).fill(0);
      const top=q.at(-1);
      if (h===b-1) columns[h]=top;
      else { columns[h]=top%2; columns[h+1]=Math.floor(top/2); }
      for (let j=l;j<h;j++) columns[j]=q[j-l]-2*q[j-l+1];
      if (l>0) columns[l-1]=Math.max(0,n+1-q[0]);
      const seq=Array.from({length:t},(_,i)=>columns.reduce((x,c,j)=>x+(i<c?2**j:0),0));
      require(rank(state(n,b,seq,joint))===id,"Inverse failed.");
      return seq;
    }
    return {n,b,t,joint,size,rank,unrank,example};
  }
  function profile(n,b,joint) {
    const counts=Array.from({length:n},(_,t)=>layer(n,b,t,joint).size);
    const peak=Math.max(...counts);
    return {n,b,joint,counts,peak,position:counts.indexOf(peak),bits:bits(peak)};
  }
  function witness(book,ordinal) {
    const {n,b,t,joint,size}=book;
    const width=bits(size);
    require(width>0, "No bit to discard.");
    const gap=2**(width-1);
    const base=ordinal%(size-gap);
    const ids=[base,base+gap];
    const heads=ids.map(book.example);
    const tail=Array(n-t).fill(0);
    let at=null;
    for (let j=b-2;j>=0;j--) {
      const m=2**(b-1-j);
      const scores=heads.map(h=>{
        const x=h.reduce((s,v)=>s+Math.floor((v+2**j)/2**(j+1)),0);
        return Math.max(n-m*(n-t),Math.min(n+1,x));
      });
      if (scores[0]===scores[1]) continue;
      let due=n+1-Math.max(...scores);
      for (let k=0;k<tail.length;k++) {
        const d=Math.min(m,due);
        tail[k]=d===0 ? 0:(2*d-1)*2**j;
        due-=d;
      }
      require(!due,"Invalid continuation.");
      at=j; break;
    }
    const answers=heads.map(h=>best(h.concat(tail),b));
    require(answers[0].k!==answers[1].k || joint && answers[0].length!==answers[1].length,
            "The states were not distinguished.");
    return {n,b,t,joint,width,size,ids,heads,tail,answers,at,shared:base};
  }
  function run(values,b,split) {
    const n=values.length;
    check(n,b,split);
    const head=values.slice(0,split);
    const book=layer(n,b,split,true);
    const id=book.rank(state(n,b,head,true));
    const substitute=book.example(id);
    const result=best(values,b);
    const checkResult=best(substitute.concat(values.slice(split)),b);
    require(result.k===checkResult.k && result.length===checkResult.length,"Result changed.");
    return {id,head,substitute,result,checkResult,size:book.size};
  }
  root.RiceLab=Object.freeze({bits,layer,profile,best,state,witness,run});
})(globalThis);
