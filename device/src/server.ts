import { createServer, type Server } from "node:http";
import { readFile } from "node:fs/promises";
import { resolve, extname, sep } from "node:path";
import { fileURLToPath } from "node:url";
import { LabStore } from "./store.ts";
import { execute } from "./schema.ts";

export function makeServer(store: LabStore): Server {
  const root = resolve(fileURLToPath(new URL("../dist/", import.meta.url)));
  return createServer(async (req,res) => {
    res.setHeader("X-Content-Type-Options", "nosniff");
    if (req.url === "/graphql") {
      // This unauthenticated simulator is intentionally localhost-only, never a public control API.
      const origin=req.headers.origin;
      if (origin && !/^http:\/\/(127\.0\.0\.1|localhost)(:\d+)?$/.test(origin)) {res.writeHead(403);res.end("Local simulator only");return;}
      if(req.method!=="POST"){res.writeHead(405);res.end("POST required");return;}
      let body="";
      try {
        for await (const chunk of req) { body+=chunk.toString(); if(Buffer.byteLength(body)>16_384){res.writeHead(413);res.end("Request too large");return;} }
        const parsed=JSON.parse(body);
        if(typeof parsed.query!=="string" || (parsed.variables!==undefined && (!parsed.variables || typeof parsed.variables!=="object" || Array.isArray(parsed.variables))))throw Error("Invalid GraphQL request");
        const result=await execute(store,parsed.query,parsed.variables);
        res.writeHead(200,{"Content-Type":"application/json"});res.end(JSON.stringify(result));
      }catch{res.writeHead(400,{"Content-Type":"application/json"});res.end(JSON.stringify({error:"Invalid request"}));}
      return;
    }
    if(req.method!=="GET"){res.writeHead(405);res.end();return;}
    try {
      const pathname=new URL(req.url??"/","http://localhost").pathname;
      const path=resolve(root,"."+(pathname==="/"?"/index.html":pathname));
      if(!path.startsWith(root+sep)){res.writeHead(403);res.end();return;}
      const data=await readFile(path);const mime=({".html":"text/html",".js":"text/javascript",".css":"text/css"} as Record<string,string>)[extname(path)]??"application/octet-stream";
      res.writeHead(200,{"Content-Type":mime});res.end(data);
    }catch{res.writeHead(404);res.end("Build the UI with npm run build");}
  });
}

if(process.argv[1] && resolve(process.argv[1])===fileURLToPath(import.meta.url)){
  const store=new LabStore(process.env.LAB_DB??"lab.sqlite");
  const pulse=()=>{
    const previous=store.devices().find(d=>d.id==="simulator-1");
    store.ingest({id:"heartbeat-"+Date.now(),device:"simulator-1",sequence:(previous?.sequence??0)+1,at:new Date().toISOString(),status:store.runs().some(r=>r.state==="running")?"running":"ready",temperature:37});
  };
  pulse();
  const server=makeServer(store);server.listen(4317,"127.0.0.1",()=>console.log("Local simulator: http://127.0.0.1:4317"));
  const heartbeat=setInterval(pulse,15_000);
  process.once("SIGTERM",()=>{clearInterval(heartbeat);server.close(()=>store.close());});
}
