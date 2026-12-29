"use strict";
const fs=require("node:fs"),assert=require("node:assert/strict");
const path=require("node:path").join(__dirname,"preview.svg");
require("./core.js");
require("./diagram.js");
const data=SignalDrawing.preview();
if(process.argv[2]==="--create")fs.writeFileSync(path,data,{flag:"wx"});
assert.equal(data,fs.readFileSync(path,"utf8"));
console.log("Preview reproduced",Buffer.byteLength(data),"bytes");
