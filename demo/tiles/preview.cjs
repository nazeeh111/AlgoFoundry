/* Produce the accessible reference illustration without a browser or remote assets.
   Run from the repository root. Default mode checks the committed output. */
const fs=require("node:fs"), path=require("node:path");
const figure=require("./figure.js"), {scenario}=require("./engine.js");
const s=scenario(7,true);
function panel(x,side,heading,step,layout){
  const art=figure(s,side,layout);
  return '<g transform="translate('+x+',0)">'+
    '<text x="30" y="52" class="label">'+heading+'</text>'+
    '<text x="30" y="77" class="sub">'+step+'</text>'+
    '<text x="426" y="63" text-anchor="end" class="number">'+layout.entries+'</text>'+
    '<g transform="translate(0,85)">'+art.markup.replace('<rect class="cursor" visibility="hidden"/>','')+'</g>'+
    '<text class="dim" x="30" y="392">'+layout.width+' × '+layout.height+' tile</text>'+
    '<text class="sub" x="427" y="392" text-anchor="end">'+layout.slots+' of '+s.capacity+' slots</text>'+
    '<rect x="30" y="408" width="397" height="7" fill="#d9e9e1"/>'+
    '<rect x="30" y="408" width="'+(397*s.points/s.capacity)+'" height="7" fill="#29856d"/>'+
    '<rect x="'+(30+397*s.points/s.capacity)+'" y="408" width="'+(397*layout.padding/s.capacity)+'" height="7" fill="#e4a261"/>'+
    '</g>';
}
const image='<svg xmlns="http://www.w3.org/2000/svg" width="924" height="501" viewBox="0 0 924 501" role="img" aria-labelledby="title desc">\n'+
  '<title id="title">Two ways to pack 111 cells</title>\n'+
  '<desc id="desc">Doubling the width once fits 62 tiles and then stalls. Doubling height three times fits 16 tiles. Orange hatching is unused space.</desc>\n'+
  '<style>text{font-family:Arial,sans-serif;fill:#103832}.label{font-size:25px;font-weight:600}.sub{font-size:16px;fill:#425d58}.dim{font-size:17px;font-weight:600}.number{font-size:46px;font-weight:600;fill:#006550}.note{font-size:18px;font-weight:500;fill:white}</style>\n'+
  '<rect width="924" height="501" fill="#fafcf9"/><path d="M462 0V440" fill="none" stroke="#bfd6cd"/>\n'+
  panel(0,"left","Wider first","Greedy · 62 entries",s.greedy)+'\n'+
  panel(462,"right","Taller first","Optimal · 16 entries",s.best)+'\n'+
  '<rect y="440" width="924" height="61" fill="#103b38"/>'+
  '<text x="30" y="478" class="note">111 occupied cells</text><text x="460" text-anchor="middle" y="478" class="note">Orange hatching marks padding</text>'+
  '<text text-anchor="end" x="892" y="478" class="note">3.875× as many entries</text></svg>\n';
const file=path.join(__dirname,"preview.svg");
if (process.argv.includes("--write")) fs.writeFileSync(file,image,{flag:"wx"});
if (image!==fs.readFileSync(file,"utf8")) throw Error("reference illustration changed");
console.log("Verified",file.split(path.sep).pop(),Buffer.byteLength(image),"bytes");
