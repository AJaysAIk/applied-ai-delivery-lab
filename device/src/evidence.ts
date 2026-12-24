import { writeFileSync, mkdirSync } from "node:fs";
import { fileURLToPath } from "node:url";
import { LabStore } from "./store.ts";
import { execute } from "./schema.ts";

const s=new LabStore();const now=new Date("2026-12-23T12:00:00Z");
const event={id:"e1",device:"sim-1",sequence:1,at:now.toISOString(),status:"ready",temperature:37};
const accepted=s.ingest(event), replay=s.ingest(event), stale=s.ingest({...event,id:"old",sequence:1,status:"fault"});
s.start("R1","sim-1","growth-v1",now);s.start("R1","sim-1","growth-v1",now);
let secondRunBlocked=false;try{s.start("R2","sim-1","growth-v1",now);}catch{secondRunBlocked=true;}
s.ingest({...event,id:"fault",sequence:2,status:"fault"});
const query=await execute(s,"{devices{id sequence status temperature} runs{id device protocol state} auditCount}");
const result={setting:"Independent local simulator; no physical device, MQTT broker, cloud or clinical validation",accepted,replay,stale,secondRunBlocked,graphQL:query.data,errors:query.errors??[],database:"SQLite",stack:["TypeScript","Node.js","React","GraphQL"]};
const dir=fileURLToPath(new URL("../../reports/",import.meta.url));mkdirSync(dir,{recursive:true});writeFileSync(dir+"device.json",JSON.stringify(result,null,2)+"\n");console.log(JSON.stringify(result,null,2));s.close();
