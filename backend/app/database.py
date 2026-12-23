import os, sqlite3
from pathlib import Path
DB_PATH = os.getenv("DATABASE_PATH", str(Path(__file__).resolve().parents[1] / "kernelguard.db"))

def connect():
    Path(DB_PATH).parent.mkdir(parents=True, exist_ok=True)
    db = sqlite3.connect(DB_PATH, check_same_thread=False)
    db.row_factory = sqlite3.Row
    return db

def init_db():
    with connect() as db:
        db.execute('''CREATE TABLE IF NOT EXISTS events (
          id INTEGER PRIMARY KEY AUTOINCREMENT, timestamp TEXT, event_type TEXT,
          pid INTEGER, ppid INTEGER, uid INTEGER, comm TEXT, details TEXT, source TEXT)''')
        db.execute('''CREATE TABLE IF NOT EXISTS alerts (
          id INTEGER PRIMARY KEY AUTOINCREMENT, event_id INTEGER, timestamp TEXT,
          severity TEXT, rule_name TEXT, description TEXT, status TEXT DEFAULT 'open')''')
        db.commit()
