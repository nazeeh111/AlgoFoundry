/* Exact reconstruction at site one. Only array subscripts and display
 * conversions use Number. Every sign and threshold test uses BigInt. */
((host) => {
  "use strict";
  function check(ok, message) { if (!ok) throw new Error(message); }
  function abs(x) { return x < 0n ? -x : x; }
  function gcd(a, b) {
    a=abs(a); b=abs(b);
    while (b) [a,b]=[b,a%b];
    return a;
  }
  function floor(a,b) {
    check(b>0n,"Invalid divisor");
    return a/b-(a%b<0n?1n:0n);
  }
  function frac(a,b=1n) {
    check(b!==0n,"Invalid fraction");
    const d=gcd(a,b)*(b<0n?-1n:1n);
    return [a/d,b/d];
  }
  const show=([a,b]) => b===1n?String(a):String(a)+"/"+String(b);
  const compare=([a,b],[c,d]) => a*d<b*c?-1:a*d===b*c?0:1;
  const add=([a,b],[c,d]) => frac(a*d+c*b,b*d);
  const times=([a,b],k) => frac(a*k,b);
  const midpoint=([a,b],[c,d]) => frac(a*d+c*b,2n*b*d);
  const read=s => {
    check(typeof s==="string" && /^-?\d+(\/[1-9]\d*)?$/.test(s),"Invalid rational string");
    const [x,y]=s.split("/");
    return frac(BigInt(x),BigInt(y||1));
  };
  function closest([x,y],maxDen) {
    if (y<=maxDen) return [x,y];
    const sign=x<0n?-1n:1n;
    let a=abs(x), b=y, i=0n,j=1n,k=1n,l=0n;
    while (b) {
      const r=a/b;
      if (j+r*l>maxDen) break;
      [a,b]=[b,a%b];
      [i,j,k,l]=[k,l,r*k+i,r*l+j];
    }
    const c=(maxDen-j)/l;
    const first=[sign*(i+c*k),j+c*l], second=[sign*k,l];
    return abs(first[0]*y-x*first[1])*l<abs(second[0]*y-x*l)*first[1]?first:second;
  }
  function first(lo,hi,predicate) {
    hi++;
    while (lo<hi) {
      const mid=Math.floor((lo+hi)/2);
      if (predicate(mid)) hi=mid;
      else lo=mid+1;
    }
    return lo;
  }
  function width(n) {
    check(Number.isInteger(n) && n>=4 && n<=2051,"Choose an integer from 4 through 2,051.");
  }

  class Design {
    constructor(n) {
      width(n);
      this.n=n;
      this.N=BigInt(n);
      const prefix=[0n];
      let b=1n;
      for (let i=0;i<n-1;i++) {
        prefix.push(prefix[i]+b);
        b=b*BigInt(n-2-i)/BigInt(i+1);
      }
      this.total=prefix[n-1];
      check(this.total===1n<<BigInt(n-2),"Pascal row failed");
      prefix.push(this.total,this.total);
      this.prefix=prefix;
      this.all=this.stats(2,n);
      this.queries=0;
      this.priceCalls=0;
      this.rows=0;
    }
    stats(l,r) {
      if (l>r) return [0n,0n,0n];
      const p=this.prefix, D=p[r-1]-p[l-2], A=p[r]-p[l-1];
      return [D,A,(this.N-2n)*A-p[r+1]+p[l]];
    }
    signed(l,r) { return this.stats(l,r).map((v,i)=>2n*v-this.all[i]); }
    turn([a,b],C) {
      const z=-C*b-this.N*a;
      if (z<=0n) return this.n;
      const m=2n+(2n*C*b)/z;
      return m>=this.N?this.n:Number(m);
    }
    range([a,b],C,j) {
      const i=BigInt(j), v=-C*i*b-this.N*a*(i-1n);
      if (v<=0n) return [j,this.n];
      const r=1n+C*i*b/v, t=r>=this.N?this.n:Number(r);
      return t<j?[t+1,j]:[j,t];
    }
    at([a,b],C,j) {
      const i=BigInt(j);
      return frac((this.N-i)*(C*i*b+(this.N-1n)*(i-1n)*a),i*(i-1n)*b);
    }
    median(v,C) {
      const m=this.turn(v,C);
      const full=j=>{
        this.queries++;
        const [a,b]=this.range(v,C,j);
        return 2n*(this.prefix[b-1]-this.prefix[a-2])>=this.total;
      };
      const a=m-first(0,m-2,t=>full(m-t));
      const b=first(m+1,this.n,full);
      if (a<2) { check(b<=this.n,"No weighted median"); return b; }
      if (b>this.n) return a;
      return compare(this.at(v,C,a),this.at(v,C,b))<0?a:b;
    }
    profile(v,C=1n) {
      this.rows++;
      const j=this.median(v,C), i=BigInt(j);
      const w=this.at(v,C,j);
      const [d,a,b]=this.signed(...this.range(v,C,j));
      const slope=(v[0]<0n?-1n:1n)*i+d*(this.N-1n)*(this.N-i)-b*i;
      const cost=add(times(w,d),frac(abs(v[0])-a*C*v[1]-b*v[0],v[1]));
      return {cost,w,slope};
    }
    price(x,y,C) {
      this.priceCalls++;
      const v=[x,1n], m=this.turn(v,C);
      const above=i=>{
        this.queries++;
        return compare(this.at(v,C,i),[y,1n])>0;
      };
      const left=first(2,m,i=>!above(i));
      const right=first(m+1,this.n,above)-1;
      const [d,a,b]=this.signed(left,right);
      return abs(x)+d*y-a*C-b*x;
    }
    real() {
      let lo=[-2n,1n], hi=[1n,1n];
      const maxDen=this.N**3n;
      while ((hi[0]*lo[1]-lo[0]*hi[1])*maxDen**2n>=hi[1]*lo[1]) {
        const m=midpoint(lo,hi);
        if (this.profile(m).slope<0n) lo=m;
        else hi=m;
      }
      const v=closest(midpoint(lo,hi),maxDen), r=this.profile(v);
      check(compare(lo,v)<0 && compare(v,hi)<=0 && r.slope>=0n && this.profile(lo).slope<0n,
            "Real optimum was not isolated");
      return {v,w:r.w,cost:r.cost};
    }
    solve() {
      const {v,w,cost}=this.real();
      for (let a=0;a<=2*this.n+10;a++) {
        const C=1n<<BigInt(a), x=floor(v[0]*C,v[1]);
        const cap=frac(101n*C*cost[0],100n*cost[1]);
        for (const [start,d] of [[x,-1n],[x+1n,1n]]) {
          for (let j=start; ; j+=d) {
            const row=this.profile([j,1n],C);
            if (compare(row.cost,cap)>0) break;
            const q=floor(...row.w);
            for (const t of [q,q+1n]) {
              const total=this.price(j,t,C);
              if (total*cap[1]<=cap[0]) {
                check([j,t].every(z=>Number.isSafeInteger(Number(z))),"Cannot serialize exact pair");
                return {width:this.n,bits:a,real:[show(v),show(w)],integer:[Number(j),Number(t)]};
              }
            }
          }
        }
      }
      throw new Error("No feasible gain in the proved range");
    }
  }

  function verify(cert) {
    // Independent of the interval rank formula. Expand the two free
    // directions, test the real dual and sort all breakpoints directly.
    const {width:n,bits,real,integer}=cert;
    width(n);
    check(Number.isInteger(bits) && bits>=0 && bits<=2*n+10,"Invalid depth");
    check(integer.length===2 && integer.every(Number.isSafeInteger),"Integer pair required");
    check(real.length===2,"Real pair required");
    const [v,w]=real.map(read);
    const p=[1n], rows=[];
    for (let j=1;j<n-1;j++) p.push(-p[j-1]*BigInt(n-1-j)/BigInt(j));
    for (let j=0;j<=n;j++) {
      const c=p[j-1]||0n, b=p[j-2]||0n, a=(p[j]||0n)+BigInt(n-2)*c;
      if (j===1) check(a===0n && c===1n && b===0n,"Invalid moment chart");
      else rows.push([a,c,b]);
    }
    const denominator=v[1]*w[1], h=v[0]*w[1], u=w[0]*v[1];
    let s=0n,t=0n,best=0n;
    const active=[];
    for (let j=0;j<n;j++) {
      const [a,c,b]=rows[j], val=a*h+b*u+c*denominator;
      best+=abs(val);
      if (!val) active.push(j);
      else {
        s+=(val>0n?a:-a);
        t+=(val>0n?b:-b);
      }
    }
    check(active.length===2 && best>=denominator,"Not a real vertex");
    const [a,,b]=rows[active[0]], [c,,d]=rows[active[1]];
    const det=a*d-b*c;
    check(det!==0n && abs(c*t-d*s)<=abs(det) && abs(b*s-a*t)<=abs(det),"Unproved real optimum");
    function evaluate(x,C,y,z=1n) {
      let price=0n;
      for (const [l,m,r] of rows) price+=abs((l*x+m*C)*z+r*y);
      return price;
    }
    function fits(price,C,z=1n) { return price*denominator*100n<=best*C*z*101n; }
    const C=1n<<BigInt(bits), cost=evaluate(BigInt(integer[0]),C,BigInt(integer[1]));
    check(fits(cost,C),"Formula too noisy");
    const report={rows:0,integers:0,visited:[],gain:String(C),
      excessPPB:Number(1000000000n*(cost*denominator-C*best)/(C*best)),
      inactive:active.map(j=>j===0?0:j+1)};
    if (bits>0) {
      const previous=C/2n, left=floor(h*previous,denominator);
      for (const [start,step] of [[left,-1n],[left+1n,1n]]) {
        for (let j=start; ; j+=step) {
          report.rows++;
          const roots=[];
          let weight=0n;
          for (const [a,c,d] of rows) if (d) {
            const x=-a*j-c*previous;
            roots.push([d>0n?x:-x,abs(d)]);
            weight+=abs(d);
          }
          roots.sort(compare);
          const [y,z]=roots.find(([,d])=>(weight-=2n*d)<=0n);
          const price=evaluate(j,previous,y,z);
          const stop=!fits(price,previous,z);
          report.visited.push({v:j.toString(),stop});
          if (stop) break;
          const q=floor(y,z);
          for (const k of new Set([q,-floor(-y,z)])) {
            report.integers++;
            check(!fits(evaluate(j,previous,k),previous),"A smaller gain works");
          }
        }
      }
    }
    return report;
  }

  function solve(n) {
    const engine=new Design(n);
    const certificate=engine.solve();
    return {certificate,audit:verify(certificate),work:{rows:engine.rows,queries:engine.queries,
             tests:engine.priceCalls}};
  }

  function windowDepth(r,offset) {
    check(Number.isInteger(r) && r>=20 && r<=128 && Number.isInteger(offset) &&
          Math.abs(offset)<=4,"Local law is restricted to the displayed window");
    const m=Math.floor(r/2), b=((offset-(r%2?-3:3))%9+9)%9;
    if (!b) return 2*r+2;
    if (b%3===0) return Math.ceil(5*r/2)+4;
    const t=({1:0,8:0,2:1,7:1,4:2,5:2})[b];
    return 2*r+m+3+(((-m-t)%3+3)%3);
  }

  const api={verify,solve,windowDepth};
  if (typeof module!=="undefined" && module.exports) module.exports=api;
  else host.WidthSolver=Object.freeze(api);
})(globalThis);
