import test from "node:test";
import assert from "node:assert/strict";
import { mkdtempSync, rmSync } from "node:fs";
import { join } from "node:path";
import { tmpdir } from "node:os";
import { LabStore } from "../src/store.ts";
import { execute } from "../src/schema.ts";
import { makeServer } from "../src/server.ts";

const now=new Date("2026-12-23T12:00:00.000Z");
function event(overrides:Record<string,unknown>={}){return {id:"e1",device:"sim-1",sequence:1,at:now.toISOString(),status:"ready",temperature:37,...overrides};}

test("device events persist, replay once and reject a conflicting ID",()=>{
 const s=new LabStore();try{
  assert.equal(s.ingest(event()),"accepted");assert.equal(s.ingest(event()),"replay");
  assert.throws(()=>s.ingest(event({temperature:38})),/conflict/);
  assert.equal(s.auditCount(),1);assert.equal(s.devices().length,1);
 }finally{s.close();}
});
test("out-of-order sequence cannot replace newer state",()=>{
 const s=new LabStore();try{s.ingest(event({sequence:9}));assert.equal(s.ingest(event({id:"old",sequence:2,status:"fault"})),"stale");assert.equal(s.devices()[0].status,"ready");}finally{s.close();}
});
test("sequence increase with regressing clock is recorded but not applied",()=>{
 const s=new LabStore();try{s.ingest(event());assert.equal(s.ingest(event({id:"clock",sequence:2,at:"2026-12-22T00:00:00Z"})),"timestamp_regression");assert.equal(s.devices()[0].sequence,1);}finally{s.close();}
});
for(const [label,value] of [["NaN",{temperature:NaN}],["temperature",{temperature:90}],["sequence",{sequence:1.2}],["boolean",{sequence:true}],["time",{at:"nonsense"}],["status",{status:"unknown"}],["missing ID",{id:""}]] as const){
 test(`invalid ${label} is rejected before any database change`,()=>{const s=new LabStore();try{assert.throws(()=>s.ingest(event(value)));assert.equal(s.devices().length,0);assert.equal(s.auditCount(),0);}finally{s.close();}});
}
test("run creation is idempotent and preserves protocol version",()=>{
 const s=new LabStore();try{s.ingest(event());const run=s.start("R1","sim-1","growth-v1",now);assert.deepEqual(s.start("R1","sim-1","growth-v1",now),run);assert.equal(s.runs().length,1);assert.equal(s.auditCount(),2);}finally{s.close();}
});
test("same run ID cannot describe different experiment",()=>{
 const s=new LabStore();try{s.ingest(event());s.start("R1","sim-1","growth-v1",now);assert.throws(()=>s.start("R1","other","growth-v1",now),/conflict/);assert.equal(s.runs().length,1);}finally{s.close();}
});
test("two commands cannot start two runs on one device",async()=>{
 const s=new LabStore();try{s.ingest(event());const results=await Promise.allSettled([Promise.resolve().then(()=>s.start("R1","sim-1","growth-v1",now)),Promise.resolve().then(()=>s.start("R2","sim-1","growth-v1",now))]);assert.equal(results.filter(r=>r.status==="fulfilled").length,1);assert.equal(s.runs().length,1);}finally{s.close();}
});
for(const [label,overrides,time] of [["stale heartbeat",{},new Date(now.getTime()+61_000)],["future heartbeat",{},new Date(now.getTime()-1)],["faulted device",{status:"fault"},now],["cold device",{temperature:30},now]] as const){
 test(`start is blocked for ${label}`,()=>{const s=new LabStore();try{s.ingest(event(overrides));assert.throws(()=>s.start("R1","sim-1","growth-v1",time));assert.equal(s.runs().length,0);}finally{s.close();}});
}
test("unknown version and unknown device are rejected",()=>{
 const s=new LabStore();try{s.ingest(event());assert.throws(()=>s.start("R","sim-1","growth-v2",now),/Unknown/);assert.throws(()=>s.start("R","missing","growth-v1",now),/Unknown/);}finally{s.close();}
});
test("a device fault transitions the active experiment without losing history",()=>{
 const s=new LabStore();try{s.ingest(event());s.start("R1","sim-1","growth-v1",now);s.ingest(event({id:"fault",sequence:2,status:"fault"}));assert.equal(s.runs()[0].state,"faulted");assert.equal(s.auditCount(),3);}finally{s.close();}
});
test("database restart retains run and event receipt",()=>{
 const dir=mkdtempSync(join(tmpdir(),"lab-test-"));try{const path=join(dir,"state.sqlite");const s=new LabStore(path);s.ingest(event());s.start("R1","sim-1","growth-v1",now);s.close();const reopened=new LabStore(path);try{assert.equal(reopened.ingest(event()),"replay");assert.equal(reopened.runs()[0].protocol,"growth-v1");}finally{reopened.close();}}finally{rmSync(dir,{recursive:true,force:true});}
});
test("GraphQL query and validation run through the actual schema",async()=>{
 const s=new LabStore();try{s.ingest(event());const result=await execute(s,"{devices{id status temperature} auditCount}");assert.equal(result.errors,undefined);assert.equal((result.data?.devices as unknown[]).length,1);const bad=await execute(s,"{devices{notAField}}");assert.equal(bad.errors?.length,1);}finally{s.close();}
});
test("GraphQL mutation routes through readiness and parameter checks",async()=>{
 const s=new LabStore();try{s.ingest(event({at:new Date().toISOString()}));const q="mutation($id:ID!){startRun(id:$id,device:\"sim-1\",protocol:\"growth-v1\"){id state}}";const result=await execute(s,q,{id:"R1"});assert.equal(result.errors,undefined);const replay=await execute(s,q,{id:"R1"});assert.equal(replay.errors,undefined);assert.equal(s.runs().length,1);}finally{s.close();}
});
test("real HTTP GraphQL boundary handles query, malformed JSON, origin and method",async t=>{
 const s=new LabStore();s.ingest(event());const server=makeServer(s);await new Promise<void>(resolve=>server.listen(0,"127.0.0.1",resolve));
 t.after(async()=>{await new Promise<void>(resolve=>server.close(()=>resolve()));s.close();});
 const addr=server.address();assert(addr&&typeof addr!=="string");const url=`http://127.0.0.1:${addr.port}/graphql`;
 const result=await fetch(url,{method:"POST",body:JSON.stringify({query:"{devices{id}}"})});assert.equal(result.status,200);assert.equal((await result.json()).data.devices.length,1);
 assert.equal((await fetch(url,{method:"POST",body:"{"})).status,400);
 assert.equal((await fetch(url,{method:"POST",headers:{origin:"https://untrusted.example"},body:"{}"})).status,403);
 assert.equal((await fetch(url)).status,405);
 assert.equal((await fetch(url,{method:"POST",body:"x".repeat(17000)})).status,413);
});
