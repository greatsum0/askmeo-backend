from pydantic import BaseModel, Field
from typing import Optional, List
from datetime import datetime


class Budget(BaseModel):
    min: int
    max: int
    currency: str


class VendorCriteria(BaseModel):
    location: Optional[List[str]] = None
    companySize: Optional[str] = None


class PurchaseRequest(BaseModel):
    id: str
    useCase: str
    budget: Budget
    priorities: List[str]
    vendorCriteria: VendorCriteria


class SourcingProject(BaseModel):
    id: Optional[str] = Field(alias="_id", default=None)
    title: str
    category: str
    status: str = Field(default="active")
    vendorsContacted: int = Field(default=0)
    usableQuotes: int = Field(default=0)
    createdAt: str = Field(default_factory=lambda: datetime.utcnow().isoformat())
    purchaseRequest: Optional[PurchaseRequest] = None

    class Config:
        populate_by_name = True
