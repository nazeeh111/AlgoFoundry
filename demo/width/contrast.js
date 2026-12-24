/* Independent exact check of a single width across a tolerance interval.
 * Read only a certificate. No transition depth, threshold or optimal
 * price is supplied. All arithmetic and comparisons below use BigInt.
 */
((host)=>{
  "use strict";
  const N=281474976713251n, SCALE=10n**22n, HIGH=10n**20n, LOW=9996n*10n**16n;
  function check(v,msg){if(!v) throw Error(msg);}
  function abs(x){return x<0n?-x:x;}
  function sign(x){return x>0n?1n:x<0n?-1n:0n;}
  function floor(x,d){return x/d-(x%d<0n?1n:0n);}
  function gcd(x,y){while(y){[x,y]=[y,x%y];}return x;}
  function pair(t){
    check(typeof t==="string" && /^-?[0-9]{1,100}\/[1-9][0-9]{0,99}$/.test(t),"Rational vertex");
    return t.split("/").map(BigInt);
  }
  function parse(raw){
    check(typeof raw==="string" && raw.length<4096,"Certificate size");
    // The archived file has compact, canonical JSON with integer fields.
    const obj=JSON.parse(raw.replace(/(-?\d+)(?=[,\]}])/g,'"$1"'));
    for(const key of ["width","precision","terms","radius","v"]) obj[key]=BigInt(obj[key]);
    for(const key of ["later","second","medians"]) obj[key]=obj[key].map(BigInt);
    return obj;
  }
  function percent(units) {
    const mantissa=(units%HIGH).toString().padStart(20,"0").replace(/0+$/,"");
    return String(units/HIGH)+(mantissa?"."+mantissa:"");
  }
  function choose(low,high) {
    for(let base=HIGH;base>=1n;base/=10n) {
      const z=((low+base-1n)/base)*base;
      if(z<=high) return z;
    }
    throw Error("No separable allowance");
  }
  class Moments {
    constructor(doc){
      const k=doc.radius,J=doc.terms-1n;
      const m=N/2n;
      check(doc.width===N && doc.precision===72n && k===126331433n && J===366n,"Problem changed");
      const R=7n*N*81n/10n;
      check(k*k<=R && R<(k+1n)**2n && k<m,"Retained band");
      this.m=m;
      this.start=m-k;
      this.end=N-this.start;
      this.cache=new Map();
      let den=1n,num=1n,d=1n;
      for(let i=1n;i<=2n*J+3n;i++)d=d*i/gcd(d,i);
      for(let j=0n;j<=J;j++){
        den*=(j+1n)*(m+2n+j);
        num*=(k-j)*(k+1n+j);
      }
      check((num<<81n)*16n*82n*11n<=den && k*(k+1n)<=(J+2n)*(m+J+3n),
            "Insufficient series");
      const co=[];
      // Clear all coefficients together, including the three primitive
      // factors. The width is odd so only one translate is required.
      for(let j=J;j>=0n;j--){
        const e=2n*j+1n;
        co.push([j,d/e,d/(e+1n),d/(e+2n)]);
        d*=-j*(m+1n+j);
      }
      this.co=co;
    }
    radial(h) {
      if(h<0n) return [0n,0n,0n];
      if(this.cache.has(h))return this.cache.get(h);
      let a=0n,b=0n,c=0n;
      // Backward evaluation factors out descending factorials. Each
      // stage multiplies a long sum by just two short endpoint factors.
      for (const [j,c0,c1,c2] of this.co) {
        if(j>h)continue;
        const u=h+j+1n,v=h-j,z=u*v;
        const p0=c0*u,p1=c1*z,p2=c2*z*(v-1n);
        a=a*z+p0;
        b=b*z+j*p0+p1;
        c=c*z+j*j*p0+(2n*j+1n)*p1+p2;
      }
      const point=[a,b,c];
      this.cache.set(h,point);
      return point;
    }
    linear(l,r){
      check(this.start<=l && l<=r && r<=this.end,"Interval bounds");
      let M=0n,X=0n,Y=0n;
      const m=this.m;
      for(const [u,v,h,s] of [[l,r<m?r:m,m,-1n],[l>m?l:m+1n,r,m+1n,1n]]) {
        if(v<u)continue;
        const i=s*(u-h),j=s*(v-h);
        const left=this.radial((i<j?i:j)-1n),right=this.radial(i>j?i:j);
        const [a,b,c]=right.map((v,k)=>v-left[k]);
        M+=a; X+=h*a+s*b; Y+=h*h*a+2n*s*h*b+c;
      }
      check(M>0n,"Mass must be positive");
      return [(N-1n)*(Y-(N+1n)*X+N*M),Y-N*X,Y-X];
    }
    price(v,gain,w){
      const A=(N-1n)*v+gain+w,B=-(N*N-1n)*v-N*gain-w,C=N*(N-1n)*v;
      const q=i=>(A*i+B)*i+C;
      let a=0n,b=0n,c=0n;
      const zeros=[];
      const slice=(l,r)=>{
        const direction=q(l)<=q(r)?1n:-1n;
        let start=l;
        for(const [limit,code] of [[0n,-direction],[1n,0n],[null,direction]]){
          let lo=start,hi=r+1n;
          if(limit===null) lo=hi;
          while(lo<hi){
            const t=(lo+hi)/2n;
            if(q(t)*direction<limit)lo=t+1n;
            else hi=t;
          }
          if(start<lo){
            if(!code){
              check(lo-start<=2n,"Quadratic has too many roots");
              for(let i=start;i<lo;i++)zeros.push(this.linear(i,i));
            }else{
              const [x,y,z]=this.linear(start,lo-1n);
              a+=code*x;b+=code*y;c+=code*z;
            }
          }
          start=lo;
        }
      };
      const mid=A?floor(-B*sign(A),2n*abs(A)):this.end;
      if(this.start<=mid && mid<this.end){slice(this.start,mid);slice(mid+1n,this.end);}
      else slice(this.start,this.end);
      const cost=a*v+b*gain+c*w;
      check(cost>0n && zeros.length<=2,"Absolute price");
      return {a,c,cost,zeros};
    }
  }
  function audit(raw){
    const d=parse(raw),M=new Moments(d);
    check(d.real.length===2 && d.medians.length===3 && d.second.length===20 && d.later.length===2,"Shape");
    const [h,g]=pair(d.real[0]),[k,t]=pair(d.real[1]);
    const den=g*t,real=M.price(h*t,den,k*g);
    check(real.zeros.length===2,"No real vertex");
    const [[a,,b],[c,,z]]=real.zeros,det=abs(a*z-b*c);
    check(det>0n && abs(c*real.c-z*real.a)<=det && abs(b*real.a-a*real.c)<=det,"Invalid dual signs");
    const E=1n<<76n;
    function bounds(v,C,w,y=1n,median=false){
      const q=M.price(v*y,C*y,w);
      if(median)check(abs(q.c)<=q.zeros.reduce((m,r)=>m+abs(r[2]),0n),"Invalid median");
      const u=q.cost*den*SCALE,r=C*real.cost*y;
      return [u*(E-1n)/(r*(E+1n))-SCALE,
              -floor(-u*(E+1n),r*(E-1n))-SCALE];
    }
    const C=1n<<120n,x=d.v<<19n;
    const continuous=d.medians.map((j,i)=>{
      check(j>=M.start && j<=M.end,"Invalid position");
      const v=x+BigInt(i-1),w=(N-j)*(j*C+(N-1n)*(j-1n)*v);
      const price=bounds(v,C,w,j*(j-1n),true);
      check(i===1?price[1]<HIGH:price[0]>HIGH,"Other integral rows");
      return price;
    });
    let last;
    const levels=[],stops=[];
    d.second.forEach((w,i)=>{
      const depth=101+i,v=d.v<<BigInt(i),C=1n<<BigInt(depth);
      const p=bounds(v,C,w);
      const left=bounds(v,C,w-1n),right=bounds(v,C,w+1n);
      check(p[1]<left[0] && p[1]<right[0],"Unproved depth optimum");
      levels.push({depth,pair:[v,w],bounds:p,left,right});
      if(!i)check(p[0]>HIGH,"Earlier solution");
      else if(w!==2n*d.second[i-1]){
        check(p[0]>LOW && p[1]<=HIGH && p[1]<last[0],"Transition overlap");
        const units=choose(p[1],last[0]>HIGH?HIGH:last[0]-1n);
        stops.push({depth,pair:[v,w],units,allowance:percent(units)});
      }else check(p[0]===last[0] && p[1]===last[1],"Doubled pair");
      last=p;
    });
    const final=bounds(d.later[0],C*2n,d.later[1]);
    check(last[0]>LOW && final[1]<LOW,"Tight endpoint");
    stops.push({depth:121,pair:d.later,units:LOW,allowance:percent(LOW)});
    return {width:N,scale:SCALE,continuous,levels,upper_witness:final,stops};
  }
  function locate(report,units){
    check(typeof units==="bigint" && units>=LOW && units<=HIGH,"Allowance outside verified interval");
    const point=report.levels.slice(1).find(row=>units>=row.bounds[0]);
    if(!point)return {depth:121};
    if(units<point.bounds[1])return {depth:null,interval:point.bounds};
    return {depth:point.depth};
  }
  function input(text){
    const m=text.trim().match(/^(0|1)(?:\.([0-9]{1,20}))?%?$/);
    const units=m?BigInt(m[1]+(m[2]||"").padEnd(20,"0")):null;
    return units===null || units<LOW || units>HIGH ? null : units;
  }
  const api={audit,parse,percent,locate,input};
  if(typeof module!=="undefined" && module.exports)module.exports=api;
  else host.WidthContrast=Object.freeze(api);
})(globalThis);
