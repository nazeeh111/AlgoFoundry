"use strict";
importScripts("contrast.js");
onmessage=({data})=>{
  try { postMessage({report:WidthContrast.audit(data)}); }
  catch(e) { postMessage({error:e.message}); }
};
