import { DatabaseSync } from "node:sqlite";

export type DeviceEvent = { id: string; device: string; sequence: number; at: string; status: "ready" | "running" | "fault"; temperature: number };
export type Device = { id: string; sequence: number; at: string; status: string; temperature: number };
export type Run = { id: string; device: string; protocol: string; state: string; createdAt: string };

function validEvent(raw: unknown): DeviceEvent {
  if (!raw || typeof raw !== "object") throw Error("Event object required");
  const e = raw as Record<string, unknown>;
  for (const key of ["id", "device", "at"]) if (typeof e[key] !== "string" || !(e[key] as string).trim()) throw Error(`Invalid ${key}`);
  if (!Number.isInteger(e.sequence) || (e.sequence as number) < 1) throw Error("Invalid sequence");
  if (!["ready", "running", "fault"].includes(String(e.status))) throw Error("Invalid status");
  if (typeof e.temperature !== "number" || !Number.isFinite(e.temperature) || e.temperature < 0 || e.temperature > 60) throw Error("Temperature outside simulated device limits");
  if (!Number.isFinite(Date.parse(String(e.at)))) throw Error("Invalid timestamp");
  return { id: e.id as string, device: e.device as string, at: new Date(e.at as string).toISOString(), sequence: e.sequence as number,
           status: e.status as DeviceEvent["status"], temperature: e.temperature };
}

export class LabStore {
  db: DatabaseSync;
  constructor(path = ":memory:") {
    this.db = new DatabaseSync(path);
    this.db.exec(`PRAGMA foreign_keys=ON;
      CREATE TABLE IF NOT EXISTS devices(id TEXT PRIMARY KEY,sequence INTEGER,at TEXT,status TEXT,temperature REAL);
      CREATE TABLE IF NOT EXISTS receipts(id TEXT PRIMARY KEY,payload TEXT,outcome TEXT);
      CREATE TABLE IF NOT EXISTS protocols(id TEXT PRIMARY KEY,version INTEGER,revision TEXT,minTemp REAL,maxTemp REAL);
      CREATE TABLE IF NOT EXISTS runs(id TEXT PRIMARY KEY,device TEXT REFERENCES devices(id),protocol TEXT REFERENCES protocols(id),state TEXT,createdAt TEXT);
      CREATE UNIQUE INDEX IF NOT EXISTS one_running ON runs(device) WHERE state='running';
      CREATE TABLE IF NOT EXISTS audit(id INTEGER PRIMARY KEY,kind TEXT,ref TEXT,detail TEXT);`);
    this.db.prepare("INSERT OR IGNORE INTO protocols VALUES(?,?,?,?,?)").run("growth-v1", 1, "fixture-2026-12", 35, 39);
  }
  close() { this.db.close(); }
  devices(): Device[] { return this.db.prepare("SELECT * FROM devices ORDER BY id").all() as unknown as Device[]; }
  runs(): Run[] { return this.db.prepare("SELECT * FROM runs ORDER BY id").all() as unknown as Run[]; }
  auditCount() { return Number((this.db.prepare("SELECT COUNT(*) AS n FROM audit").get() as {n:number}).n); }

  ingest(raw: unknown): string {
    const e = validEvent(raw);
    const body = JSON.stringify(e);
    this.db.exec("BEGIN IMMEDIATE");
    try {
      const receipt = this.db.prepare("SELECT * FROM receipts WHERE id=?").get(e.id) as {payload:string;outcome:string}|undefined;
      if (receipt) {
        if (receipt.payload !== body) throw Error("Event ID payload conflict");
        this.db.exec("COMMIT"); return "replay";
      }
      const old = this.db.prepare("SELECT * FROM devices WHERE id=?").get(e.device) as Device | undefined;
      let result = "accepted";
      if (old && e.sequence <= old.sequence) result = "stale";
      else if (old && Date.parse(e.at) < Date.parse(old.at)) result = "timestamp_regression";
      else {
        this.db.prepare("INSERT INTO devices VALUES(?,?,?,?,?) ON CONFLICT(id) DO UPDATE SET sequence=excluded.sequence,at=excluded.at,status=excluded.status,temperature=excluded.temperature")
          .run(e.device, e.sequence, e.at, e.status, e.temperature);
        if (e.status === "fault") this.db.prepare("UPDATE runs SET state='faulted' WHERE device=? AND state='running'").run(e.device);
      }
      this.db.prepare("INSERT INTO receipts VALUES(?,?,?)").run(e.id, body, result);
      this.db.prepare("INSERT INTO audit(kind,ref,detail) VALUES(?,?,?)").run("device_event", e.device, result);
      this.db.exec("COMMIT"); return result;
    } catch (error) { this.db.exec("ROLLBACK"); throw error; }
  }

  start(id: string, device: string, protocol: string, now = new Date()): Run {
    if (![id,device,protocol].every(v=>typeof v === "string" && v.trim())) throw Error("Run identifiers required");
    if (!Number.isFinite(now.getTime())) throw Error("Invalid run time");
    this.db.exec("BEGIN IMMEDIATE");
    try {
      const existing = this.db.prepare("SELECT * FROM runs WHERE id=?").get(id) as Run | undefined;
      if (existing) {
        if (existing.device !== device || existing.protocol !== protocol) throw Error("Run ID payload conflict");
        this.db.exec("COMMIT"); return { ...existing };
      }
      const d = this.db.prepare("SELECT * FROM devices WHERE id=?").get(device) as Device | undefined;
      const p = this.db.prepare("SELECT * FROM protocols WHERE id=?").get(protocol) as {minTemp:number;maxTemp:number}|undefined;
      if (!d || !p) throw Error("Unknown device or protocol version");
      const age = now.getTime() - Date.parse(d.at);
      if (age < 0 || age > 60_000) throw Error("Fresh device heartbeat required");
      if (d.status !== "ready" || d.temperature < p.minTemp || d.temperature > p.maxTemp) throw Error("Device is not ready for this protocol");
      if (this.db.prepare("SELECT id FROM runs WHERE device=? AND state='running'").get(device)) throw Error("Device already has a running experiment");
      const run = { id,device,protocol,state:"running",createdAt:now.toISOString() };
      this.db.prepare("INSERT INTO runs VALUES(?,?,?,?,?)").run(id,device,protocol,run.state,run.createdAt);
      this.db.prepare("INSERT INTO audit(kind,ref,detail) VALUES(?,?,?)").run("run_started", id, protocol);
      this.db.exec("COMMIT"); return run;
    } catch(error) { this.db.exec("ROLLBACK"); throw error; }
  }
}
