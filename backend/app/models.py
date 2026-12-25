from pydantic import BaseModel, Field, EmailStr
from typing import Any, Optional

class SpanIn(BaseModel):
    id: str
    parent: Optional[str] = None
    type: str
    name: str
    status: str = "unknown"
    duration_ms: Optional[int] = None
    attributes: dict[str, Any] = Field(default_factory=dict)
    started_at: Optional[str] = None

class TraceIn(BaseModel):
    conversation_id: str
    status: str = "unknown"
    started_at: Optional[str] = None
    ended_at: Optional[str] = None
    spans: list[SpanIn]

class FeedbackIn(BaseModel):
    conversation_id: str
    rating: int = Field(ge=1, le=5)
    comment: Optional[str] = None

class LoginIn(BaseModel):
    email: str
    password: str

class RegisterIn(BaseModel):
    email: str
    password: str = Field(min_length=8)
    full_name: Optional[str] = ""
