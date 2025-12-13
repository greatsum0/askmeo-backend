from pydantic import BaseModel, Field
from typing import Optional, List
from datetime import datetime


class VendorContact(BaseModel):
    id: str
    name: Optional[str] = None
    email: str
    title: Optional[str] = None
    phone: Optional[str] = None


class VendorCriteria(BaseModel):
    location: Optional[List[str]] = None
    companySize: Optional[str] = None
    certifications: Optional[List[str]] = None
    sustainability: Optional[bool] = None
    paymentTerms: Optional[List[str]] = None


class Vendor(BaseModel):
    id: Optional[str] = Field(alias="_id", default=None)
    name: str
    website: Optional[str] = None
    category: str
    region: Optional[str] = None
    tags: Optional[List[str]] = []
    contacts: List[VendorContact] = []
    criteria: Optional[VendorCriteria] = VendorCriteria()
    notes: Optional[str] = None
    createdAt: str = Field(default_factory=lambda: datetime.utcnow().isoformat())
    updatedAt: str = Field(default_factory=lambda: datetime.utcnow().isoformat())

    class Config:
        populate_by_name = True
