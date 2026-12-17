from typing import Literal

from pydantic import BaseModel, ConfigDict


class EventEnvelope(BaseModel):
    model_config = ConfigDict(extra="forbid")

    event: str
    data: dict


class PingData(BaseModel):
    model_config = ConfigDict(extra="forbid")

    # Empty object for now.