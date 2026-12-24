from datetime import datetime, timezone
from typing import Literal

from pydantic import BaseModel, Field, ConfigDict


class EventIn(BaseModel):
    """
    Validated runtime event received by KernelGuard API.
    """

    model_config = ConfigDict(
        str_strip_whitespace=True,
        extra="forbid"
    )

    timestamp: datetime = Field(
        default_factory=lambda: datetime.now(timezone.utc)
    )

    event_type: Literal[
        "process_exec",
        "file_open",
        "network_connect",
        "other"
    ] = "other"

    pid: int = Field(
        default=0,
        ge=0,
        le=2147483647
    )

    ppid: int = Field(
        default=0,
        ge=0,
        le=2147483647
    )

    uid: int = Field(
        default=0,
        ge=0,
        le=2147483647
    )

    comm: str = Field(
        default="unknown",
        min_length=1,
        max_length=128
    )

    details: str = Field(
        default="",
        max_length=2000
    )

    source: str = Field(
        default="agent",
        min_length=1,
        max_length=64
    )
