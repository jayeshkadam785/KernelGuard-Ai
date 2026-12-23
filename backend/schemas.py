from datetime import datetime, timezone
from pydantic import BaseModel, Field
from typing import Literal

class EventIn(BaseModel):
    timestamp: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    event_type: Literal["process_exec", "file_open", "network_connect", "other"] = "other"
    pid: int = 0
    ppid: int = 0
    uid: int = 0
    comm: str = "unknown"
    details: str = ""
    source: str = "agent"
