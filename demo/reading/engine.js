/* The acquisition policy gets no task or path identifier. Integer
   thresholds are derived from the physical budget by the proof checker. */
(function (root) {
  "use strict";
  function check(ok,msg) { if (!ok) throw new Error(msg); }
  const safe=Number.isSafeInteger;
  const ceil=(n,d)=>n<0n ? n/d : (n+d-1n)/d;
  function make(data) {
    check(data.scale===10000000 && data.error===10 && data.coefficients.length===108,
          "Unexpected measurement contract");
    const forms=data.coefficients.map((row,k)=>{
      check(row.length===13 && row.every(safe) && row[12]!==0,"Invalid proof");
      const items=[], c=row[12];
      let cost=0, mask=0;
      for (let j=0;j<12;j++) if (row[j]) {
        items.push([j,row[j]]);
        cost+=Math.abs(row[j]);
        mask|=1<<j;
      }
      return {id:k,mask,items,c,margin:cost*data.error};
    });
    const targets=data.tasks.map(task=>forms.map(f=>{
      const [num,den]=task[f.c<0?2:1].map(BigInt);
      check(den>0n,"Nonpositive denominator");
      const cap=Number(ceil(-BigInt(f.c)*num,den)-1n)-f.margin;
      check(safe(cap),"Threshold outside the exact integer range");
      return cap;
    }));
    const samples=data.records.map(([id,path,x],index)=> {
      check(x.length===12 && x.every(safe),"Invalid reading");
      check(data.tasks[id] && /^[01]+$/.test(path),"Invalid path");
      return {index,task:data.tasks[id][0],path,x,limits:targets[id]};
    });
    // The full table is used for rescoring the two samples. A case
    // replay below uses the opaque read callback and buys each value.
    function rule(f,read,limit) {
      let total=0;
      for (const [j,w] of f.items) {
        const product=w*read(j);
        total+=product;
        check(safe(product) && safe(total),"Inexact proof arithmetic");
      }
      return total<=limit ? {id:f.id,total,limit,items:f.items,pass:f.c<0} : null;
    }
    function replay(record,indices) {
      let mask=0,checks=0,answer=null;
      const bought=new Map();
      const get=j=>{check(bought.has(j),"Unpaid measurement");return bought.get(j);};
      for (const i of indices) {
        if (answer) break;
        check(Number.isInteger(i) && i>=0 && i<12 && !bought.has(i),"Invalid purchase");
        bought.set(i,record.x[i]);
        mask|=1<<i;
        for (const f of forms) if ((f.mask&mask)===f.mask && (f.mask&(1<<i))) {
          checks++;
          answer=rule(f,get,record.limits[f.id]);
          if (answer) break;
        }
      }
      return {bought,checks,answer};
    }
    function route(model,kind,read) {
      if (kind==="fixed") return model.fixed;
      const w=model[kind];
      if (kind==="single") {
        check(w.prefix.length===1 && w.prefix[0]===w.test,"Incompatible first comparison");
        return [w.test,...(read(w.test)<=w.cut ? w.low : w.high)];
      }
      check(kind==="memory" && w.orders.length===w.cuts.length+1,"Unknown order");
      const value=read(w.first);
      let a=0,b=w.cuts.length;
      while (a<b) {
        const i=(a+b)>>1;
        if (w.cuts[i]<value) a=i+1;
        else b=i;
      }
      return w.orders[a];
    }
    function decisions(sample,stage,kind) {
      const w=data.models[stage];
      return route(w,kind,i=>sample.x[i]);
    }
    const history=new Set(data.history),balanced=new Set(data.balanced);
    check(history.size===2160 && balanced.size===2160 && samples.length===3975,"Missing histories");
    const parts={history:[...history],balanced:[...balanced],
                 excluded:[...balanced].filter(k=>!history.has(k)),
                 sourceOnly:[...history].filter(k=>!balanced.has(k)),
                 common:[...balanced].filter(k=>history.has(k))};
    check(parts.common.length===345 && parts.excluded.length===1815,"Changed overlap");
    let table;
    function summarize(stage,tag) {
      check(parts[tag] && data.models[stage],"Invalid selection");
      if (!table) {
        table=samples.map(sample=>{
          const hits=[];
          let answer=null;
          for (const f of forms) {
            const p=rule(f,j=>sample.x[j],sample.limits[f.id]);
            if (p) {
              check(answer===null || p.pass===answer,"Inconsistent proof directions");
              answer=p.pass;
              hits.push(f.mask);
            }
          }
          return [...new Set(hits)];
        });
      }
      const rows=parts[tag], result={paths:rows.length,requests:0,cost:{fixed:0,single:0,memory:0}};
      for (const n of rows) {
        const sample=samples[n],hits=table[n];
        if (!hits.length) result.requests++;
        for (const kind of Object.keys(result.cost)) {
          const path=decisions(sample,stage,kind);
          let s=0;
          for (const j of path) {
            result.cost[kind]++;
            s|=1<<j;
            if (hits.some(b=>(s&b)===b)) break;
          }
        }
      }
      return result;
    }
    return {samples,parts,decisions,replay,summarize};
  }
  root.ReadLab={make};
  if (typeof module!=="undefined") module.exports=root.ReadLab;
})(globalThis);
