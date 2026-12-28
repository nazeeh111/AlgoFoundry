/* Exact integer counts for the sharp lower sets. No learned coefficients here. */
(function (root) {
  "use strict";
  const requireThat = (ok, message) => { if (!ok) throw new Error(message); };
  const power = x => Number.isSafeInteger(x) && x > 0 && Number.isInteger(Math.log2(x));
  const ceil = (x, y) => Math.floor((x + y - 1) / y);

  // A pair [right, top] describes the columns from the previous end to right-1.
  // Grouping columns retains the first (tallest) height within a tile column.
  function blocks(runs, width, height) {
    requireThat(power(width) && power(height), "Expected two powers of two");
    const stack = [];
    let start = 0, total = 0;
    for (const [right, top] of runs) {
      const end = ceil(right, width), high = ceil(top, height);
      if (end > start) {
        total += (end - start) * high;
        stack.push([start, end, high]);
      }
      start = end;
    }
    return {entries: total, stack};
  }

  function occupied(runs, width, height, x, y) {
    let start = 0, value = 0;
    for (const [right, top] of runs) {
      const across = Math.max(0, Math.min(right, x + width) - Math.max(start, x));
      value += across * Math.max(0, Math.min(height, top - y));
      start = right;
    }
    return value;
  }

  function scenario(bits, strict) {
    requireThat(Number.isInteger(bits) && bits >= 5 && bits <= 17 &&
      typeof strict === "boolean", "Choose 5 to 17 bits and a tie setting");
    const square = bits % 2 === 0, m = 2 ** Math.floor((bits - 1) / 2);
    const capacity = 2 ** bits, d = Number(strict);
    const runs = square
      ? [[1, 2*m-d], [2*m-1, m], [4*m-1, m-1]]
      : [[1, 2*m-1], [2*m-1-d, m-1]];
    if (!square && strict) runs.push([2*m-1, m-3]);
    const points = blocks(runs, 1, 1).entries;
    function price(a, b) {
      const width = 2**a, height = 2**b, h = blocks(runs, width, height).entries;
      const slots = h * width * height;
      return {a,b,width,height,entries:h,slots,padding:slots-points,fits:slots<=capacity};
    }
    const first = [price(1,0), price(0,1)];
    const stuck = [price(2,0), price(1,1)];
    const greedy = first[0], boundary = [];
    let a=0, b=bits, best=null;
    while (a<=bits && b>=0) {
      const probe = price(a,b);
      boundary.push(probe);
      if (probe.fits) {
        if (best===null || probe.entries<best.entries) best=probe;
        a++;
      } else b--;
    }
    const route = Array.from({length:best.b+1}, (_,k)=>price(0,k));
    const all = [];
    for (let j=bits;j>=0;j--) for (let i=0;i<=bits;i++) all.push(price(i,j));
    const feasible=all.filter(v=>v.fits);
    requireThat(points<=capacity && greedy.fits && greedy.entries<=first[1].entries &&
      strict===(greedy.entries<first[1].entries) && stuck.every(q=>!q.fits),
      "The horizontal witness failed");
    requireThat(best.width===1 && best.height===m && best.entries===capacity/m &&
      greedy.entries===capacity/2-(square?1:2)*d && route.every(q=>q.fits) &&
      feasible.every(q=>q.entries>=best.entries), "Optimum mismatch");
    return {bits,strict,m,runs,capacity,points,first,stuck,greedy,best,route,boundary,all,feasible};
  }

  const api = Object.freeze({blocks,occupied,scenario});
  if (typeof module === "object" && module.exports) module.exports=api;
  else root.TileLab=api;
})(globalThis);
