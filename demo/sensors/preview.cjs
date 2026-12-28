/* Regenerate a two-trajectory illustration from the live graph renderer. */
const fs=require("node:fs"),path=require("node:path");
const E=require("./engine.js"),G=require("./graph.js");
require("./examples.js");
const source=globalThis.SensorExamples;
const example=E.build(source.cases[0],source);
const title="Two choices on the second probe of sparse-00";
const description="The early fit expects a strong change on width seven. The real contributions are twenty, minus forty and twenty. Width seventeen gives a change of one, revealing that the first two axes are clear.";
function panel(mode,x){
  const r=example.search(mode), step=r.steps[1];
  const o=step.options.find(t=>t.v===step.sensor);
  const z=G.response(o,552);
  return `<g transform="translate(${x} 0)">`+
    G.text(4,44,(mode==="field"?"First fit":"Final fit")+"   ·   Sensor "+o.v,G.ink,24,"start",700)+
    G.text(4,79,"Predicted "+G.fmt(o.estimate)+"   /   measured "+G.fmt(o.signal),G.slate,19,"start")+
    `<g transform="translate(0 103)" font-family="Menlo,monospace">${z.content}</g>`+
    G.text(5,414,r.ok?"Minimum verified":"Fallback after rejection",r.ok?G.green:G.orange,22,"start",670)+
    G.text(5,451,r.entries.toLocaleString("en-US")+" entries",G.ink,22,"start",560)+
    "</g>";
}
const svg=`<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1200 560" width="1200" height="560" role="img" aria-labelledby="title details">
<title id="title">${title}</title><desc id="details">${description}</desc>
<g font-family="Arial,sans-serif"><rect width="1200" height="560" fill="#fff"/>${G.line(600,26,600,466,"#c5d7d0",2)}
${panel("field",24)}
${panel("learned",626)}
<rect y="486" width="1200" height="74" fill="#103b38"/>
${G.text(30,532,"Sparse 00    /    Probe 2","#fff",20,"start",600)}
${G.text(1166,532,"One sensor choice repairs probes 2 and 6.","#fff",20,"end",500)}
</g></svg>\n`;
const author=path.join(__dirname,"preview.svg");
if(process.argv.includes("--init"))fs.writeFileSync(author,svg,{flag:"wx"});
if(svg!==fs.readFileSync(author,"utf8"))throw Error("preview differs from the example");
