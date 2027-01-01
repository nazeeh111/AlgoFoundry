"use strict";
const bit = i => 1n << BigInt(i);
function indices(mask) {
  const values = [];
  for (let i=0; mask; i++,mask>>=1n) if (mask&1n) values.push(i);
  return values;
}
function count(x) {
  let n = 0;
  for (;x;x &= x-1n) n++;
  return n;
}
function delta(d) {
  return [243,81,27,9,3,1].map(k => Math.floor(d/k)%3-1);
}
function score(w, x) {
  return w.reduce((s,a,i) => s+a*x[i],0);
}
function cardinal(m) {
  let n = 0;
  for (;m;m &= m-1) n++;
  return n;
}
function symbol(g) {
  return g.map(m => "ABCD".split("").filter((_,k)=>m&(1<<k)).join("")).join(" · ");
}
function instrument(data, key) {
  const groups = data.base.filter((_,i)=>i+1!==key);
  if(key>6) groups.push(data.add[key-7]);
  const letters = Array.from({length:15},(_,i)=>[i+1]).concat(groups);
  const profiles = letters.map(g=>[0,1,2,3,4,5].map(i=>
    +g.some(m=>cardinal(m)===1+(i>>1) && (m&1)===1-i%2)));
  const required = new Map();
  letters.forEach((a,i)=>letters.forEach((b,j)=>{
    for(const x of a) for(const y of b) if((x&1) && !(x&y)) {
      const d = profiles[i].reduce((s,v,k)=>s*3+1+v-profiles[j][k],0);
      if(!required.has(d)) required.set(d,{x,y,a,b});
    }
  }));
  return {groups,required};
}
function laboratory(data) {
  const U = bit(data.codes.length)-1n, T = bit(data.envelopes.length)-1n;
  const env = data.envelopes.map(s=>BigInt("0x"+s));
  const rep = env.map((_,k)=>data.candidates.findIndex(v=>v[1]===k));
  const tests = data.codes.map(delta);
  const fail = rep.map(q=>tests.reduce((m,x,i)=>score(data.candidates[q][2],x)<=0?m|bit(i):m,0n));
  const columns = data.codes.map((_,d)=>env.reduce((m,x,j)=>x&bit(d)?m|bit(j):m,0n));
  const cache = new Map();
  function close({rows,cols,hit}) {
    while(rows) {
      let seen = 0n, clear = 0n, keep = cols;
      for (const i of indices(rows)) {
        const mask = fail[i]&cols;
        if(mask) seen |= mask;
        else {clear |= bit(i); keep &= env[i];}
      }
      rows ^= clear;
      cols = seen&keep;
      hit |= clear;
      if(!clear) break;
    }
    return {rows,cols,hit};
  }
  function choose(s, step) {
    const k = s.rows.toString(16)+"."+s.cols.toString(16)+"."+(16-step);
    if(Object.hasOwn(data.edits,k)) return data.edits[k];
    if(cache.has(k)) return cache.get(k);
    const row = indices(s.rows), col = indices(s.cols), patterns = new Map();
    for(const i of row) {
      const mask=fail[i]&s.cols;
      patterns.set(mask,(patterns.get(mask)||0n)|bit(i));
    }
    const n = [];
    for(const d of col) {
      n[d]=0;
      for(const group of patterns.values()) if(group&columns[d]) n[d]++;
    }
    let best = Infinity, result = -1;
    for(const i of row) {
      let no = 0;
      for(const d of col) if(fail[i]&bit(d)) no=Math.max(no,n[d]);
      const yes = new Set();
      for(const f of patterns.keys()) if(f&env[i]) yes.add(f&env[i]);
      const key = 1000*Math.max(no,yes.size)+no+yes.size;
      if(key<best) {best=key; result=i;}
    }
    if(result<0) throw Error("No experiment");
    cache.set(k,result);
    return result;
  }
  function query(state, step) {
    const i = choose(state,step);
    const index = rep[i], [id,,w]=data.candidates[index];
    return {i,index,id,w};
  }
  function advance(s,q,d) {
    const {rows,cols,hit}=s;
    if(d===null) return close({rows,cols:cols&env[q.i],hit});
    if(score(q.w,delta(d))>0) throw Error("False rejection");
    const z=data.codes.indexOf(d), child=z<0?0n:rows&columns[z];
    if(!child) return {rows:0n,cols:0n,hit};
    let choice=0n, size=0;
    for(const r of indices(cols&fail[q.i])) {
      const m=rows&columns[r];
      if((m&child)!==child) continue;
      const v=count(m);
      if(v>size || (v===size && m<choice)) {choice=m;size=v;}
    }
    if(!choice || choice===rows) throw Error("No progress");
    return close({rows:choice,cols,hit});
  }
  const statuses = s => data.candidates.map(([,i])=> s.rows&bit(i)?0:s.hit&bit(i)?1:-1);
  function submit(q, order) {
    const d=order.find(k=>score(q.w,delta(k))<=0);
    return d===undefined ? null : d;
  }
  function round(book, priority) {
    const order = [...book.required.keys()].sort((a,b)=>a-b);
    if(priority===1) order.reverse();
    if(priority===2) order.sort((a,b)=>((a*163)%733)-((b*163)%733));
    let s=close({rows:T,cols:U,hit:0n});
    const trace=[{s,status:statuses(s)}];
    for(let k=0;s.rows;k++) {
      if(k===16) throw Error("Call bound exceeded");
      const q=query(s,k);
      const d=submit(q,order);
      s=advance(s,q,d);
      trace.push({s,status:statuses(s),q,d});
    }
    return {order,trace};
  }
  return {round,rep,query};
}
