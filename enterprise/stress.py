"""Multi-seed local recovery exercise; not a production capacity benchmark."""
import json
import random
from pathlib import Path
from .workflows import DeliveryStore


def exercise(seed):
    rng=random.Random(seed);store=DeliveryStore()
    records=[dict(event_id=f"{source}-{i}",source=source,source_id=str(i),sequence=5,email=f"contact-{i}@example.test",company=f"Synthetic-{i//4}")
             for i in range(200) for source in ("marketing","crm")]
    rng.shuffle(records)
    outcomes=[store.ingest(e)["state"] for e in records]
    for e in rng.sample(records,100):outcomes.append(store.ingest(e)["state"])
    for i,e in enumerate(records[:20]):
        old=dict(e,event_id=f"stale-{i}",sequence=2);outcomes.append(store.ingest(old)["state"])
    for i in range(20):
        bad=dict(records[i],event_id=f"invalid-{i}",email="broken");outcomes.append(store.ingest(bad)["state"])
    store.deliver(0,fail=True);store.deliver(2,fail=True);recovery=store.deliver(6);repeat=store.deliver(100)
    state=store.snapshot()
    result=dict(seed=seed,events=len(outcomes),canonical_contacts=len(state["customers"]),replays=outcomes.count("replay"),stale=outcomes.count("stale"),quarantined=len(state["review_queue"]),recovered=recovery["delivered"],repeat_delivery=repeat["delivered"])
    assert result==dict(seed=seed,events=540,canonical_contacts=200,replays=100,stale=20,quarantined=20,recovered=400,repeat_delivery=0)
    store.close();return result


def run():
    rows=[exercise(seed) for seed in range(10)]
    report={"setting":"Local synthetic recovery exercise; 10 constructed replay orders", "seeds":10,"total_input_events":sum(r["events"] for r in rows),"all_invariants_pass":True,"per_seed":rows,
            "limits":"Fixed record semantics with shuffled order; not representative enterprise data or a throughput guarantee."}
    target=Path(__file__).resolve().parents[1]/"reports";target.mkdir(exist_ok=True);(target/"recovery_stress.json").write_text(json.dumps(report,indent=2)+"\n");print(json.dumps({k:v for k,v in report.items() if k!="per_seed"},indent=2))


if __name__=="__main__":run()
