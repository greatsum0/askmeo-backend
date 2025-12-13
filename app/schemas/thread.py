from pydantic import BaseModel, Field
from typing import Optional, List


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
    sentAt: str
    type: str

    class Config:
        populate_by_name = True


class MessageCreate(BaseModel):
    from_email: str = Field(default="procurement@company.com", alias="from")
    to: Optional[str] = None
    subject: str = "Quote Request"
    body: str
    type: str = "reply"
    attachments: List[Attachment] = []

    class Config:
        populate_by_name = True


class ThreadListItem(BaseModel):
    id: str
    dealId: str
    vendorId: str
    status: str
    lastActivityAt: str
    unreads: int
    messages: List[Message] = []
