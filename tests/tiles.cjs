// Independently count occupied tiles by scanning the individual cell coordinates.
const assert = require("node:assert/strict");
const {scenario, occupied} = require("../demo/tiles/engine.js");
let comparisons = 0;
for (let k=5;k<=17;k++) for (const strict of [false,true]) {
  const x = scenario(k,strict);
  assert.equal(x.capacity,2**k);
  assert.ok(x.boundary.length<=2*k+1);
  assert.equal(x.best.entries,Math.min(...x.feasible.map(t=>t.entries)));
  const m=x.m;
  const heights = k%2===0
    ? [2*m-Number(strict),...Array(2*m-2).fill(m),...Array(2*m).fill(m-1)]
    : [2*m-1,...Array(2*m-3).fill(m-1),m-1-2*Number(strict)];
  assert.equal(x.points,heights.reduce((a,b)=>a+b));
  for (const q of x.all) {
    let count=0;
    for (let i=0;i<heights.length;i+=q.width) count+=Math.ceil(heights[i]/q.height);
    assert.equal(q.entries,count);
    if (k<=9) {
      const t=new Set();
      heights.forEach((top,i)=>{
        for(let j=0;j<top;j++) t.add((i>>q.a)+","+(j>>q.b));
      });
      assert.equal(t.size,q.entries);
      let sum=0;
      for(const key of t) {
        const [i,j]=key.split(",").map(Number);
        const mass=occupied(x.runs,q.width,q.height,i*q.width,j*q.height);
        assert.ok(mass>0 && mass<=q.width*q.height);
        sum+=mass;
      }
      assert.equal(sum,x.points);
    }
    comparisons++;
  }
  for(let i=1;i<x.boundary.length;i++) {
    const p=x.boundary[i-1],q=x.boundary[i];
    assert.equal(q.a,p.a+Number(p.fits));
    assert.equal(q.b,p.b-Number(!p.fits));
  }
}
const small=scenario(7,true);
assert.equal(small.points,111);
assert.deepEqual(small.first.map(x=>x.entries),[62,63]);
assert.deepEqual(small.route.map(x=>x.entries),[111,63,32,16]);
assert.equal(small.boundary.length,10);
const tie=scenario(15,false);
assert.equal(tie.greedy.entries/tie.best.entries,64);
assert.throws(()=>scenario(18,true));
console.log("26 witnesses checked,",comparisons,"tile counts");
