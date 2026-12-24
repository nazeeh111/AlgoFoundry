"use strict";
importScripts("solver.js");
onmessage=({data:{n,token}})=>{
  try { postMessage({result:WidthSolver.solve(n),token}); }
  catch (err) { postMessage({error:err.message,token}); }
};
