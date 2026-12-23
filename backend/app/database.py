```python
import os
import sqlite3

from pathlib import Path
from contextlib import contextmanager


# --------------------------------------------------
# DATABASE CONFIGURATION
# --------------------------------------------------

DEFAULT_DB_PATH = (
    Path(__file__).resolve().parents[1]
    / "kernelguard.db"
)

DB_PATH = Path(
    os.getenv("DATABASE_PATH", str(DEFAULT_DB_PATH))
)

DB_TIMEOUT = 30


# --------------------------------------------------
# DATABASE CONNECTION
# --------------------------------------------------

@contextmanager
def connect():

    DB_PATH.parent.mkdir(
        parents=True,
        exist_ok=True
    )

    db = sqlite3.connect(
        str(DB_PATH),
        timeout=DB_TIMEOUT
    )

    db.row_factory = sqlite3.Row

    try:

        db.execute(
            "PRAGMA foreign_keys = ON"
        )

        db.execute(
            "PRAGMA busy_timeout = 30000"
        )

        yield db

        db.commit()

    except Exception:

        db.rollback()

        raise

    finally:

        db.close()


# --------------------------------------------------
# DATABASE INITIALIZATION
# --------------------------------------------------

def init_db():

    DB_PATH.parent.mkdir(
        parents=True,
        exist_ok=True
    )

    with connect() as db:

        # Better concurrent read/write support.
        db.execute(
            "PRAGMA journal_mode = WAL"
        )

        # Events table.
        db.execute(
            """
            CREATE TABLE IF NOT EXISTS events (

                id INTEGER PRIMARY KEY AUTOINCREMENT,

                timestamp TEXT NOT NULL,

                event_type TEXT NOT NULL,

                pid INTEGER DEFAULT 0,

                ppid INTEGER DEFAULT 0,

                uid INTEGER DEFAULT 0,

                comm TEXT DEFAULT 'unknown',

                details TEXT DEFAULT '',

                source TEXT DEFAULT 'agent'

            )
            """
        )

        # Alerts table.
        db.execute(
            """
            CREATE TABLE IF NOT EXISTS alerts (

                id INTEGER PRIMARY KEY AUTOINCREMENT,

                event_id INTEGER,

                timestamp TEXT NOT NULL,

                severity TEXT NOT NULL,

                rule_name TEXT NOT NULL,

                description TEXT NOT NULL,

                status TEXT DEFAULT 'open',

                FOREIGN KEY(event_id)
                    REFERENCES events(id)

            )
            """
        )

        # Performance indexes.
        db.execute(
            """
            CREATE INDEX IF NOT EXISTS
            idx_events_timestamp
            ON events(timestamp)
            """
        )

        db.execute(
            """
            CREATE INDEX IF NOT EXISTS
            idx_events_event_type
            ON events(event_type)
            """
        )

        db.execute(
            """
            CREATE INDEX IF NOT EXISTS
            idx_events_pid
            ON events(pid)
            """
        )

        db.execute(
            """
            CREATE INDEX IF NOT EXISTS
            idx_alerts_timestamp
            ON alerts(timestamp)
            """
        )

        db.execute(
            """
            CREATE INDEX IF NOT EXISTS
            idx_alerts_status
            ON alerts(status)
            """
        )

        db.execute(
            """
            CREATE INDEX IF NOT EXISTS
            idx_alerts_event_id
            ON alerts(event_id)
            """
        )


# --------------------------------------------------
# DATABASE HEALTH INFORMATION
# --------------------------------------------------

def database_info():

    with connect() as db:

        result = db.execute(
            "PRAGMA integrity_check"
        ).fetchone()

        return {

            "database": DB_PATH.name,

            "integrity": result[0],

            "journal_mode": db.execute(
                "PRAGMA journal_mode"
            ).fetchone()[0]

        }
```
