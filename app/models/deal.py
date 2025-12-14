from pydantic import BaseModel, Field
from typing import Optional, List
from datetime import datetime


class DealPriorities(BaseModel):
    deliveryUrgency: str = Field(default="medium")
    priceSensitivity: str = Field(default="medium")
    serviceLevel: str = Field(default="standard")
    riskTolerance: str = Field(default="medium")


class CompletionRule(BaseModel):
    type: str = Field(default="minimum_quotes")
    minimumQuotes: Optional[int] = None
    deadline: Optional[str] = None
    metAt: Optional[str] = None


class Budget(BaseModel):
    min: str
    max: str
    currency: str = "USD"


class Deal(BaseModel):
    id: Optional[str] = Field(alias="_id", default=None)
    title: str
    purchaseRequestId: Optional[str] = None
    status: str = Field(default="setup")
    shortlistedVendors: List[str] = []
    selectedCategories: List[str] = []
    description: Optional[str] = None
    priorities: DealPriorities = DealPriorities()
    completionRule: CompletionRule = CompletionRule()
    budget: Optional[Budget] = None
    deadline: Optional[str] = None
    bestPrice: Optional[float] = None
    createdAt: str = Field(default_factory=lambda: datetime.utcnow().isoformat())
    updatedAt: str = Field(default_factory=lambda: datetime.utcnow().isoformat())
    selectedVendorId: Optional[str] = None
    leverage_insights: Optional[dict] = None
    insights_last_updated: Optional[str] = None

    class Config:
        populate_by_name = True
