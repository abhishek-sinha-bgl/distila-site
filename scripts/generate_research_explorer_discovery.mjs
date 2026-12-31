import fs from "node:fs";
import path from "node:path";
import {fileURLToPath} from "node:url";
import {explorerGuides,validateGuides,projectExplorerSources} from "./research-explorer-discovery.mjs";
const root=path.resolve(path.dirname(fileURLToPath(import.meta.url)),".."),read=p=>JSON.parse(fs.readFileSync(path.join(root,p),"utf8"));
const registry=read("data/publications.json"),boundary=read("data/public-boundary.json");
projectExplorerSources(root,registry,boundary,{check:process.argv.includes("--check")});
console.log("PASS three standalone Explorer discovery projections");
