import os
import hmac
from datetime import datetime, timezone
from typing import List

from fastapi import FastAPI, Header, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware

from .database import connect, init_db
from .detection import evaluate_event
from .schemas import EventIn


# --------------------------------------------------
# APPLICATION CONFIGURATION
# --------------------------------------------------

app = FastAPI(
    title="KernelGuard API",
    version="1.1.0",
    description="Runtime telemetry and explainable security alerts."
)


# --------------------------------------------------
# CORS CONFIGURATION
# --------------------------------------------------

origins = [
    origin.strip().rstrip("/")
    for origin in os.getenv(
        "CORS_ORIGINS",
        "http://localhost:5173,http://127.0.0.1:5173"
    ).split(",")
    if origin.strip()
]

app.add_middleware(
    CORSMiddleware,
    allow_origins=origins,
    allow_credentials=False,
    allow_methods=["GET", "POST", "PATCH", "OPTIONS"],
    allow_headers=["Content-Type", "X-API-Key"]
)


# --------------------------------------------------
# STARTUP
# --------------------------------------------------

@app.on_event("startup")
def startup():
    init_db()


# --------------------------------------------------
# API KEY SECURITY
# --------------------------------------------------

def verify_key(key: str | None):
    expected = os.getenv("KERNELGUARD_API_KEY")

    # Fail closed if API key is not configured.
    if not expected:
        raise HTTPException(
            status_code=503,
            detail="API security is not configured."
        )

    if not key or not hmac.compare_digest(key, expected):
        raise HTTPException(
            status_code=401,
            detail="Invalid or missing API key."
        )


# --------------------------------------------------
# EVENT STORAGE
# --------------------------------------------------

def save_event(payload: EventIn):

    event = payload.model_dump()

    timestamp = event["timestamp"]

    # Normalize timestamp to UTC.
    if timestamp.tzinfo is None:
        timestamp = timestamp.replace(tzinfo=timezone.utc)

    stamp = timestamp.astimezone(timezone.utc).isoformat()

    with connect() as db:

        cursor = db.execute(
            """
            INSERT INTO events(
                timestamp,
                event_type,
                pid,
                ppid,
                uid,
                comm,
                details,
                source
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                stamp,
                event["event_type"],
                event["pid"],
                event["ppid"],
                event["uid"],
                event["comm"][:128],
                event["details"][:2000],
                event["source"][:64]
            )
        )

        event["timestamp"] = stamp

        # Run security detection rules.
        findings = evaluate_event(event)

        # Store generated alerts.
        for alert in findings:

            db.execute(
                """
                INSERT INTO alerts(
                    event_id,
                    timestamp,
                    severity,
                    rule_name,
                    description,
                    status
                )
                VALUES (?, ?, ?, ?, ?, 'open')
                """,
                (
                    cursor.lastrowid,
                    stamp,
                    alert["severity"],
                    alert["rule_name"],
                    alert["description"]
                )
            )

        db.commit()

        return cursor.lastrowid


# --------------------------------------------------
# ROOT ENDPOINT
# --------------------------------------------------

@app.get("/")
def root():

    return {
        "name": "KernelGuard API",
        "version": "1.1.0",
        "status": "running",
        "docs": "/docs",
        "health": "/health"
    }


# --------------------------------------------------
# HEALTH CHECK
# --------------------------------------------------

@app.get("/health")
def health():

    return {
        "status": "ok",
        "service": "kernelguard-api",
        "time": datetime.now(timezone.utc).isoformat()
    }


# --------------------------------------------------
# SINGLE EVENT INGESTION
# --------------------------------------------------

@app.post("/api/v1/events")
def ingest(
    payload: EventIn,
    x_api_key: str | None = Header(default=None)
):

    verify_key(x_api_key)

    event_id = save_event(payload)

    return {
        "accepted": True,
        "event_id": event_id
    }


# --------------------------------------------------
# BATCH EVENT INGESTION
# --------------------------------------------------

@app.post("/api/v1/events/batch")
def ingest_batch(
    payload: List[EventIn],
    x_api_key: str | None = Header(default=None)
):

    verify_key(x_api_key)

    if len(payload) > 200:
        raise HTTPException(
            status_code=413,
            detail="Maximum batch size is 200."
        )

    event_ids = [
        save_event(event)
        for event in payload
    ]

    return {
        "accepted": len(event_ids),
        "event_ids": event_ids
    }


# --------------------------------------------------
# GET ALL EVENTS
# --------------------------------------------------

@app.get("/api/v1/events")
def events(
    limit: int = Query(default=100, ge=1, le=500)
):

    with connect() as db:

        rows = db.execute(
            """
            SELECT *
            FROM events
            ORDER BY id DESC
            LIMIT ?
            """,
            (limit,)
        ).fetchall()

    return [dict(row) for row in rows]


# --------------------------------------------------
# GET ALL ALERTS
# --------------------------------------------------

@app.get("/api/v1/alerts")
def alerts(
    limit: int = Query(default=100, ge=1, le=500)
):

    with connect() as db:

        rows = db.execute(
            """
            SELECT *
            FROM alerts
            ORDER BY id DESC
            LIMIT ?
            """,
            (limit,)
        ).fetchall()

    return [dict(row) for row in rows]


# --------------------------------------------------
# DASHBOARD STATISTICS
# --------------------------------------------------

@app.get("/api/v1/stats")
def stats():

    with connect() as db:

        total = db.execute(
            "SELECT COUNT(*) AS n FROM events"
        ).fetchone()["n"]

        all_alerts = db.execute(
            "SELECT COUNT(*) AS n FROM alerts"
        ).fetchone()["n"]

        high = db.execute(
            """
            SELECT COUNT(*) AS n
            FROM alerts
            WHERE severity = 'high'
            AND status = 'open'
            """
        ).fetchone()["n"]

        opened = db.execute(
            """
            SELECT COUNT(*) AS n
            FROM alerts
            WHERE status = 'open'
            """
        ).fetchone()["n"]

        types = db.execute(
            """
            SELECT event_type, COUNT(*) AS count
            FROM events
            GROUP BY event_type
            """
        ).fetchall()

    return {
        "total_events": total,
        "total_alerts": all_alerts,
        "high_severity_alerts": high,
        "open_alerts": opened,
        "events_by_type": [
            dict(row) for row in types
        ]
    }


# --------------------------------------------------
# EVENT DETAILS
# --------------------------------------------------

@app.get("/api/v1/events/{event_id}")
def event_detail(event_id: int):

    with connect() as db:

        row = db.execute(
            """
            SELECT *
            FROM events
            WHERE id = ?
            """,
            (event_id,)
        ).fetchone()

        if not row:
            raise HTTPException(
                status_code=404,
                detail="Event not found."
            )

        related = db.execute(
            """
            SELECT *
            FROM events
            WHERE id != ?
            AND (pid = ? OR ppid = ?)
            ORDER BY id DESC
            LIMIT 10
            """,
            (
                event_id,
                row["pid"],
                row["pid"]
            )
        ).fetchall()

        linked_alerts = db.execute(
            """
            SELECT *
            FROM alerts
            WHERE event_id = ?
            ORDER BY id DESC
            """,
            (event_id,)
        ).fetchall()

    return {
        "event": dict(row),
        "related_events": [
            dict(item) for item in related
        ],
        "alerts": [
            dict(item) for item in linked_alerts
        ]
    }


# --------------------------------------------------
# ANALYTICS
# --------------------------------------------------

@app.get("/api/v1/analytics")
def analytics():

    with connect() as db:

        event_types = db.execute(
            """
            SELECT
                event_type AS name,
                COUNT(*) AS value
            FROM events
            GROUP BY event_type
            ORDER BY value DESC
            """
        ).fetchall()

        severities = db.execute(
            """
            SELECT
                severity AS name,
                COUNT(*) AS value
            FROM alerts
            GROUP BY severity
            ORDER BY value DESC
            """
        ).fetchall()

        hourly = db.execute(
            """
            SELECT
                strftime('%H:00', timestamp) AS hour,
                COUNT(*) AS count
            FROM events
            WHERE timestamp >= datetime('now', '-24 hours')
            GROUP BY strftime('%H', timestamp)
            ORDER BY strftime('%H', timestamp)
            """
        ).fetchall()

        recent = db.execute(
            """
            SELECT
                date(timestamp) AS day,
                COUNT(*) AS count
            FROM events
            WHERE timestamp >= datetime('now', '-7 days')
            GROUP BY date(timestamp)
            ORDER BY day
            """
        ).fetchall()

        total = db.execute(
            "SELECT COUNT(*) AS n FROM events"
        ).fetchone()["n"]

        alert_total = db.execute(
            "SELECT COUNT(*) AS n FROM alerts"
        ).fetchone()["n"]

        open_total = db.execute(
            """
            SELECT COUNT(*) AS n
            FROM alerts
            WHERE status = 'open'
            """
        ).fetchone()["n"]

    return {
        "events_by_type": [
            dict(row) for row in event_types
        ],
        "alerts_by_severity": [
            dict(row) for row in severities
        ],
        "events_by_hour": [
            dict(row) for row in hourly
        ],
        "events_by_day": [
            dict(row) for row in recent
        ],
        "total_events": total,
        "total_alerts": alert_total,
        "open_alerts": open_total
    }


# --------------------------------------------------
# ACKNOWLEDGE ALERT
# --------------------------------------------------

@app.patch("/api/v1/alerts/{alert_id}/acknowledge")
def acknowledge(
    alert_id: int,
    x_api_key: str | None = Header(default=None)
):

    verify_key(x_api_key)

    with connect() as db:

        cursor = db.execute(
            """
            UPDATE alerts
            SET status = 'acknowledged'
            WHERE id = ?
            """,
            (alert_id,)
        )

        db.commit()

    if not cursor.rowcount:

        raise HTTPException(
            status_code=404,
            detail="Alert not found."
        )

    return {
        "updated": True,
        "alert_id": alert_id,
        "status": "acknowledged"
    }
