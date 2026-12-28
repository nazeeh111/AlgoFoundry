"""Cross-check the offline laboratory without a network service or browser."""
from html.parser import HTMLParser
import json
from pathlib import Path
import re
from shutil import which
from subprocess import check_output
from unittest import TestCase,skipUnless
from xml.etree.ElementTree import fromstring

from algofoundry.dyadic_tiles import example


HERE=Path("demo/tiles")


class Assets(HTMLParser):
    def __init__(self):
        super().__init__()
        self.identifiers=[]
        self.scripts=[]

    def handle_starttag(self,tag,attrs):
        a=dict(attrs)
        if "id" in a:
            self.identifiers.append(a["id"])
        if tag=="script":
            self.scripts.append(a["src"])
        for key in ("src","href"):
            if key in a and not a[key].startswith(("#","https://github.com/nazeeh111/AlgoFoundry/")):
                if not (HERE/a[key]).is_file():
                    raise ValueError("asset "+a[key])


class TileLab(TestCase):
    def test_local_assets(self):
        assets=Assets()
        assets.feed((HERE/"index.html").read_text())
        keys=assets.identifiers
        self.assertEqual(len(keys),len(set(keys)))
        self.assertEqual(assets.scripts,["engine.js","figure.js","view.js"])
        view=(HERE/"view.js").read_text()
        refs=set(re.findall(r'(?:text|press|\$)\("([-\w]+)"\s*[,)]',view))
        self.assertFalse(refs-set(keys))
        for side in ("left","right"):
            for name in ("count","dim","usage","full","extra","step","plot"):
                self.assertIn(side+"-"+name,keys)
        for file in (*assets.scripts,"style.css"):
            self.assertNotRegex((HERE/file).read_text(),r"\bfetch\s*\(|https?://(?!www.w3.org/)")
        svg=fromstring((HERE/"preview.svg").read_bytes())
        self.assertIn("111 cells",svg[0].text)
        self.assertIn("16 tiles",svg[1].text)

    @skipUnless(which("node"),"Node is required to compare the JS and Python solvers")
    def test_all_witnesses(self):
        program="""
const {scenario} = require("./demo/tiles/engine.js");
const figure = require("./demo/tiles/figure.js");
const verified=[];
for(let k=5;k<=17;k++) for(const strict of [false,true]){
  const s=scenario(k,strict);
  const images=[s.greedy,...s.route.slice(1)].map(t=>{
    const art=figure(s,"test",t);
    if(/(?:NaN|undefined|Infinity)/.test(art.markup)) throw Error("non-numeric SVG");
    const count=art.cols.reduce((a,b)=>a+b,0);
    if(count!==t.entries)throw Error("different plotted count");
    return count;
  });
  verified.push({k,strict,points:s.points,runs:s.runs,optimal:s.best,greedy:s.greedy,
                 images,probes:s.boundary.length});
}
console.log(JSON.stringify(verified));
"""
        traces=json.loads(check_output(["node","-e",program]))
        self.assertEqual(len(traces),26)
        for t in traces:
            k=t["k"]
            case=example(2**((k-1)//2),not k%2)["examples"][int(t["strict"])]
            self.assertEqual(t["points"],case["points"])
            self.assertEqual(t["runs"],list(map(list,case["columns"])))
            self.assertEqual(t["probes"],case["exact"]["probes"])
            for key in ("width","height","entries","slots"):
                self.assertEqual(t["optimal"][key],case["exact"][key])
                self.assertEqual(t["greedy"][key],case["greedy"][key])
        check_output(["node","demo/tiles/preview.cjs"])
