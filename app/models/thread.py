from pydantic import BaseModel, Field
from typing import Optional, List
from datetime import datetime


class Attachment(BaseModel):
    id: str
    filename: str
    contentType: str
    size: int
    url: str
    type: str


class Message(BaseModel):
    id: str
    threadId: str
    from_email: str = Field(alias="from")
    to: str
    subject: str
    body: str
    attachments: List[Attachment] = []
    sentAt: str = Field(default_factory=lambda: datetime.utcnow().isoformat())
    type: str

    class Config:
        populate_by_name = True


class Thread(BaseModel):
    id: Optional[str] = Field(alias="_id", default=None)
    dealId: str
    vendorId: str
    status: str = Field(default="sent")
    messages: List[Message] = []
    lastActivityAt: str = Field(default_factory=lambda: datetime.utcnow().isoformat())
    unreads: int = Field(default=0)

    class Config:
        populate_by_name = True
