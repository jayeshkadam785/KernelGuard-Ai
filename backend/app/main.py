import os
from datetime import datetime, timezone
from typing import List
from fastapi import FastAPI, Header, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from .database import connect, init_db
from .detection import evaluate_event
from .schemas import EventIn

app = FastAPI(title="KernelGuard API", version="1.0.0", description="Runtime telemetry and explainable security alerts.")
origins = [x.strip() for x in os.getenv("CORS_ORIGINS","*").split(",") if x.strip()]
app.add_middleware(CORSMiddleware, allow_origins=["*"] if "*" in origins else origins,
                   allow_credentials=False, allow_methods=["*"], allow_headers=["*"])

@app.on_event("startup")
def startup(): init_db()

def verify_key(key):
    expected = os.getenv("KERNELGUARD_API_KEY")
    if expected and key != expected: raise HTTPException(401, "Invalid or missing API key")

def save_event(payload):
    event = payload.model_dump()
    stamp = event["timestamp"].astimezone(timezone.utc).isoformat()
    with connect() as db:
        cur = db.execute("INSERT INTO events(timestamp,event_type,pid,ppid,uid,comm,details,source) VALUES(?,?,?,?,?,?,?,?)",
          (stamp,event["event_type"],event["pid"],event["ppid"],event["uid"],event["comm"][:128],event["details"][:2000],event["source"][:64]))
        event["timestamp"] = stamp
        for alert in evaluate_event(event):
            db.execute("INSERT INTO alerts(event_id,timestamp,severity,rule_name,description,status) VALUES(?,?,?,?,?,'open')",
              (cur.lastrowid,stamp,alert["severity"],alert["rule_name"],alert["description"]))
        db.commit()
        return cur.lastrowid

@app.get("/")
def root(): return {"name":"KernelGuard API","docs":"/docs","health":"/health"}

@app.get("/health")
def health(): return {"status":"ok","service":"kernelguard-api","time":datetime.now(timezone.utc).isoformat()}

@app.post("/api/v1/events")
def ingest(payload: EventIn, x_api_key: str | None = Header(default=None)):
    verify_key(x_api_key)
    return {"accepted":True,"event_id":save_event(payload)}

@app.post("/api/v1/events/batch")
def ingest_batch(payload: List[EventIn], x_api_key: str | None = Header(default=None)):
    verify_key(x_api_key)
    if len(payload)>200: raise HTTPException(413,"Maximum batch size is 200")
    return {"accepted":len(payload),"event_ids":[save_event(x) for x in payload]}

@app.get("/api/v1/events")
def events(limit:int=Query(100,ge=1,le=500)):
    with connect() as db: rows=db.execute("SELECT * FROM events ORDER BY id DESC LIMIT ?",(limit,)).fetchall()
    return [dict(x) for x in rows]

@app.get("/api/v1/alerts")
def alerts(limit:int=Query(100,ge=1,le=500)):
    with connect() as db: rows=db.execute("SELECT * FROM alerts ORDER BY id DESC LIMIT ?",(limit,)).fetchall()
    return [dict(x) for x in rows]

@app.get("/api/v1/stats")
def stats():
    with connect() as db:
        total=db.execute("SELECT COUNT(*) n FROM events").fetchone()["n"]
        all_alerts=db.execute("SELECT COUNT(*) n FROM alerts").fetchone()["n"]
        high=db.execute("SELECT COUNT(*) n FROM alerts WHERE severity='high' AND status='open'").fetchone()["n"]
        opened=db.execute("SELECT COUNT(*) n FROM alerts WHERE status='open'").fetchone()["n"]
        types=db.execute("SELECT event_type,COUNT(*) count FROM events GROUP BY event_type").fetchall()
    return {"total_events":total,"total_alerts":all_alerts,"high_severity_alerts":high,"open_alerts":opened,"events_by_type":[dict(x) for x in types]}


@app.get("/api/v1/events/{event_id}")
def event_detail(event_id: int):
    with connect() as db:
        row = db.execute("SELECT * FROM events WHERE id=?", (event_id,)).fetchone()
        if not row:
            raise HTTPException(404, "Event not found")
        related = db.execute(
            "SELECT * FROM events WHERE id != ? AND (pid = ? OR ppid = ?) ORDER BY id DESC LIMIT 10",
            (event_id, row["pid"], row["pid"])
        ).fetchall()
        linked_alerts = db.execute(
            "SELECT * FROM alerts WHERE event_id=? ORDER BY id DESC", (event_id,)
        ).fetchall()
    return {"event": dict(row), "related_events": [dict(x) for x in related],
            "alerts": [dict(x) for x in linked_alerts]}

@app.get("/api/v1/analytics")
def analytics():
    with connect() as db:
        event_types = db.execute(
            "SELECT event_type AS name, COUNT(*) AS value FROM events GROUP BY event_type ORDER BY value DESC"
        ).fetchall()
        severities = db.execute(
            "SELECT severity AS name, COUNT(*) AS value FROM alerts GROUP BY severity ORDER BY value DESC"
        ).fetchall()
        hourly = db.execute("""
            SELECT strftime('%H:00', timestamp) AS hour, COUNT(*) AS count
            FROM events WHERE timestamp >= datetime('now','-24 hours')
            GROUP BY strftime('%H', timestamp) ORDER BY strftime('%H', timestamp)
        """).fetchall()
        recent = db.execute("""
            SELECT date(timestamp) AS day, COUNT(*) AS count FROM events
            WHERE timestamp >= datetime('now','-7 days')
            GROUP BY date(timestamp) ORDER BY day
        """).fetchall()
        total = db.execute("SELECT COUNT(*) AS n FROM events").fetchone()["n"]
        alert_total = db.execute("SELECT COUNT(*) AS n FROM alerts").fetchone()["n"]
        open_total = db.execute("SELECT COUNT(*) AS n FROM alerts WHERE status='open'").fetchone()["n"]
    return {"events_by_type":[dict(x) for x in event_types],
            "alerts_by_severity":[dict(x) for x in severities],
            "events_by_hour":[dict(x) for x in hourly],
            "events_by_day":[dict(x) for x in recent],
            "total_events":total,"total_alerts":alert_total,"open_alerts":open_total}

@app.patch("/api/v1/alerts/{alert_id}/acknowledge")
def acknowledge(alert_id:int):
    with connect() as db:
        cur=db.execute("UPDATE alerts SET status='acknowledged' WHERE id=?",(alert_id,)); db.commit()
    if not cur.rowcount: raise HTTPException(404,"Alert not found")
    return {"updated":True,"alert_id":alert_id,"status":"acknowledged"}
