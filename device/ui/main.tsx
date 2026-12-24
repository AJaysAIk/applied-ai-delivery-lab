import React, { useEffect, useState } from "react";
import { createRoot } from "react-dom/client";
import "./style.css";

type Device={id:string;status:string;temperature:number;sequence:number};
type Run={id:string;device:string;protocol:string;state:string};
type Snapshot={devices:Device[];runs:Run[];auditCount:number};
async function query<T>(query:string,variables:Record<string,string>={}):Promise<T>{
 const res=await fetch("/graphql",{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify({query,variables})});
 if(!res.ok)throw Error(`HTTP ${res.status}`);const json=await res.json();if(json.errors)throw Error(json.errors.map((e:{message:string})=>e.message).join("; "));return json.data;
}
function App(){
 const [data,setData]=useState<Snapshot|null>(null),[error,setError]=useState(""),[busy,setBusy]=useState(false);
 async function refresh(){try{const next=await query<Snapshot>("{devices{id status temperature sequence} runs{id device protocol state} auditCount}");setData(next);setError("");}catch(e){setError(String(e));}}
 useEffect(()=>{void refresh();const t=setInterval(()=>void refresh(),5000);return()=>clearInterval(t);},[]);
 async function start(device:string){setBusy(true);try{await query("mutation Start($id:ID!,$device:ID!,$protocol:ID!){startRun(id:$id,device:$device,protocol:$protocol){id}}",{id:crypto.randomUUID(),device,protocol:"growth-v1"});await refresh();}catch(e){setError(String(e));}finally{setBusy(false);}}
 return <main><p className="eyebrow">TYPED DEVICE WORKFLOW</p><h1>Lab Device Ops</h1><p className="notice">Independent simulation. No real hardware, patient data or clinical validation. Controls run only against a local software model.</p><button onClick={()=>void refresh()}>Refresh state</button>{error&&<p role="alert">{error}</p>}
 <h2>Devices</h2>{!data?<p>Connecting to local GraphQL API…</p>:<><div className="cards">{data.devices.map(d=><article key={d.id}><h3>{d.id}</h3><p>Status: <strong>{d.status}</strong></p><p>Temperature: {d.temperature}°C</p><p>Sequence: {d.sequence}</p><button disabled={busy||d.status!=="ready"} onClick={()=>void start(d.id)}>Start simulated run</button></article>)}</div><h2>Versioned experiments</h2><table><thead><tr><th>Run</th><th>Device</th><th>Protocol</th><th>State</th></tr></thead><tbody>{data.runs.map(r=><tr key={r.id}><td>{r.id}</td><td>{r.device}</td><td>{r.protocol}</td><td>{r.state}</td></tr>)}</tbody></table><p>Audit records: {data.auditCount}</p></>}
 <section><h2>What the backend checks</h2><p>A fresh heartbeat, valid protocol version, device readiness, temperature limits and one running experiment per device. Duplicate commands return the existing run. Stale events cannot overwrite newer state.</p><p>SQLite persists the local model. This demo does not claim MQTT, cloud deployment, GMP compliance or a production authorisation system.</p></section></main>;
}
createRoot(document.getElementById("root")!).render(<React.StrictMode><App/></React.StrictMode>);
