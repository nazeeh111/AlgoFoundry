/* Integer arithmetic handles all decisions. Floating point is for plotting only. */
(function (root) {
  "use strict";
  const check = (value, message) => { if (!value) throw new Error(message); };
  const abs = x => x < 0n ? -x : x;
  const floor = (a, b) => a >= 0n ? a/b : -((-a+b-1n)/b);
  const ceil = (a, b) => -floor(-a, b);
  function dot(a, x) {
    check(a.length === x.length + 1, "Incompatible measurement dimensions");
    let sum = 0n;
    for (let j = 0; j < x.length; ++j) sum += BigInt(a[j]) * x[j];
    return sum;
  }
  function curve(terms) {
    const lines = terms.map(([a,b]) => [BigInt(a), BigInt(b)]);
    const at = x => lines.reduce((z,[a,b]) => z + abs(a+BigInt(x)*b),0n);
    const plot = t => lines.reduce((z,[a,b]) => z + Math.abs(Number(a)+t*Number(b)),0);
    const knots = lines.filter(([,b]) => b !== 0n).map(([a,b]) => -Number(a)/Number(b));
    return {at,plot,knots};
  }
  function make(data, index) {
    const row = data.pair[index];
    const a = curve(row.original), b = curve(row.alternate);
    const scale = BigInt(row.scale);
    check(scale > 0n && data.probes.length===12 && data.menu.length===18,"Damaged input table");
    const read = fn => data.probes.map(([x,y]) => fn(x) + fn(y));
    const left = read(a.at), right = read(b.at);
    check(left.every((x,i) => x===right[i]), "The two curves have different readings");
    let low = null, high = null;
    for (const formula of data.menu) {
      const p = dot(formula,left);
      const q = BigInt(formula.at(-1))*2n*scale;
      check(q!==0n && formula.reduce((s,x) => s+x,0)===0, "Invalid bound");
      if (q > 0n) {
        const v=ceil(-p,q);
        if (low===null || low < v) low=v;
      } else {
        const v=floor(p,-q);
        if (high===null || high > v) high=v;
      }
    }
    check(low===BigInt(row.low) && high===BigInt(row.high) && high>low &&
          a.at(100)===scale*low && b.at(100)===scale*high, "Inconsistent endpoint range");
    const range = high-low;
    function select(price) {
      check(Number.isSafeInteger(price) && price >= row.low && price <= row.high,"Price outside interval");
      const u=BigInt(price)-low, d=scale*range;
      const at=x => (range-u)*a.at(x) + u*b.at(x);
      const measured=read(at);
      check(at(100)===BigInt(price)*d && measured.every((x,i) => x===range*left[i]),
            "The selected response is not a valid witness");
      const plot=t => (Number(range-u)*a.plot(t)+Number(u)*b.plot(t))/Number(d);
      return {price, plot, pass: price<=row.limit, parity:(price-row.low)%2===0,
        actual:price===row.low, readings:measured.map(x=>[x.toString(),(2n*d).toString()])};
    }
    return {row,select,knots:[...a.knots,...b.knots],original:t=>a.plot(t)/Number(scale),
      values:left.map(v => Number(v)/Number(2n*scale))};
  }
  function decide(rows, item) {
    const vector=item.slice(5,-1).map(BigInt);
    const unit=BigInt(item.at(-1));
    check(unit>0n && vector.length===12, "Unknown measurement scale");
    let choice=null;
    for (const r of rows) {
      const c=BigInt(r.at(-1));
      const value=dot(r,vector)+(c<0n ? c*unit : 0n);
      if (value < 0n) {
        check(choice===null || choice===(c<0n), "Contradictory predictions");
        choice=c<0n;
      }
    }
    check(choice===null || choice===(item[3]<=item[4]), "An inference failed its price check");
    return choice;
  }
  function evaluate(data,stage,mode,seen=false) {
    const checkpoint=data.stages[stage-1];
    const rows=mode==="all" ? data.menu : mode==="simple" ? data.simple : checkpoint[mode];
    check(rows && rows.length,"Unknown readout");
    const n=seen ? checkpoint.n : data.stages.at(-1).n;
    const easy=data.unanimous.slice(0,seen ? stage : 5).reduce((v,[a,b]) => v+a+b,0);
    const tracked=data.cases.filter(x => !seen || x[0]<=stage);
    check(easy+tracked.length===n, "Incomplete training history");
    const labels=tracked.map(v=>decide(rows,v));
    const misses=labels.filter(v=>v===null).length;
    return {n, easy, tracked, labels, misses, count:rows.length, rows};
  }
  const api=Object.freeze({make,evaluate,decide});
  root.PriceLab=api;
  if (typeof module!=="undefined" && module.exports) module.exports=api;
})(globalThis);
