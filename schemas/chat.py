"""Chat schemas."""

from pydantic import BaseModel, Field


class ChatRequest(BaseModel):
    """Input payload for chat endpoint."""

    session_id: str = Field(..., examples=["session-001"])
    role: str = Field(default="visitor", examples=["visitor"])
    message: str = Field(..., min_length=1, examples=["Analyze my business"])


class ChatResponse(BaseModel):
    """Output payload for chat endpoint."""

    session_id: str
    role: str
    answer: str
    route: str
