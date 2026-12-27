"use strict";
(function(root){
  function ensure(ok,what){if(!ok) throw new Error(what);}
  function make(data){
    const ids=Object.keys(data.rules).map(Number);
    ensure(ids.length===53 && ids.includes(0) && ids.includes(51) && ids.includes(52),"Proof catalogue");
    function evaluate(name,enabled){
      const live=new Set(enabled);
      ensure([...live].every(id=>ids.includes(id)),"Unknown proof");
      let step=data.tables[name];
      ensure(step,"Unknown sample");
      const route=[];
      while(step.length===3){
        const [i,no,yes]=step;
        route.push([i,live.has(i)]);
        step=live.has(i)?yes:no;
      }
      const [loss,cut]=step;
      const selected=Object.keys(data.models).find(k=>data.models[k].order.cut===cut);
      ensure(selected,"No fitted order");
      const initial=name==="history"?"a":"c";
      const plan=data.models[selected].order;
      const price=([base,terms])=>terms.reduce((v,[rules,saved])=>
        rules.some(i=>live.has(i))?v-saved:v,base);
      const source=data.game.reductions.map(q=>price([q.base,q.reductions]));
      const readings={training:[initial==="a"?source[0]:loss,loss]};
      if(initial==="a") ensure(loss===Math.min(...source),"Charge disagrees with certificate");
      for(const family of ["heat","aperture","wave","fringe"]){
        const costs=data.fields[family];
        readings[family]=[price(costs[initial]),price(costs[selected])];
      }
      return {name,selected,plan,route,enabled:[...live].sort((a,b)=>a-b),readings,
              sourceMapSHA256:data.map_sha256};
    }
    function risk(m){
      ensure(Number.isInteger(m)&&m>=0&&m<=106,"Invalid mixture");
      const lines=data.game.payoff.map(row=>{
        const [a,b]=row.regret;
        return (106-m)*a+m*b;
      });
      const worst=Math.max(...lines);
      return {m,numerator:worst,denominator:106,regret:worst/106,
        worst:data.game.payoff.filter((row,i)=>lines[i]===worst).map(r=>r.proofs)};
    }
    function teaching(count,include,offset=0){
      const r=data.repair;
      ensure(Number.isInteger(count)&&count>=1&&count<=r.minimum,"Invalid teaching size");
      ensure(typeof include==="boolean"&&Number.isInteger(offset)&&offset>=0&&offset<r.eligible,
             "Invalid witness group");
      const n=count-Number(include);
      const companions=Array.from({length:n},(_,i)=>r.companions[(offset+i)%r.eligible]);
      const records=include?[r.mandatory,...companions]:companions;
      const half=data.game.reductions[0],wide=data.game.reductions[1];
      const full=t=>t.base-t.reductions.reduce((sum,term)=>sum+term[1],0);
      const price=(start,index)=>records.reduce((s,row)=>s+row[index],full(start));
      const a=price(half,2),b=price(wide,3);
      ensure(b-a===n+2*Number(include)-30,"Unverified charge");
      const outcome=a===b?"tie":a<b?"half":"wide";
      const protectedChoice=outcome==="half"&&count===r.minimum&&include;
      const margins=include?r.corners.map(c=>c.rival_with_special+3*n-c.best-3-2*n):null;
      ensure(protectedChoice===!!(margins&&margins.every(t=>t>0)),"Teaching proof mismatch");
      return {count,include,offset,half:a,wide:b,outcome,protectedChoice,margins,
              rows:records.map(([task,path,half,wide])=>({task,path,half,wide})),
              library:"full",certificateSHA256:r.sha256};
    }
    return {evaluate,risk,teaching,ids};
  }
  if(typeof module!=="undefined" && module.exports) module.exports={make};
  else root.Reversal={make};
})(globalThis);
