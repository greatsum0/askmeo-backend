from pydantic import BaseModel
from typing import Optional, List, Dict, Any


class Budget(BaseModel):
    min: int
    max: int
    currency: str = "USD"


class VendorCriteria(BaseModel):
    location: Optional[List[str]] = None
    companySize: Optional[str] = None


class PurchaseRequest(BaseModel):
    id: str
    useCase: str
    budget: Budget
    priorities: List[str]
    vendorCriteria: VendorCriteria


class SourcingCreate(BaseModel):
    title: str
    selectedCategories: List[str] = []
    useCase: str
    budgetMin: int
    budgetMax: int
    currency: str = "USD"
    priorities: List[str] = []
    vendorCriteria: Optional[Dict] = None


class SourcingListItem(BaseModel):
    id: str
    title: str
    category: str
    status: str
    vendorsContacted: int
    usableQuotes: int
    createdAt: str


class SourcingDetail(BaseModel):
    id: str
    title: str
    category: str
    status: str
    vendorsContacted: int
    usableQuotes: int
    createdAt: str
    purchaseRequest: Optional[PurchaseRequest] = None


class VendorSuggestionRequest(BaseModel):
    selectedCategories: List[str]
    useCase: str
    budgetMin: int
    budgetMax: int
    currency: str = "USD"
    priorities: List[str] = []
    vendorCriteria: Optional[Dict[str, Any]] = None


class VendorSuggestion(BaseModel):
    name: str
    category: str
    website: str
    description: str
    region: str
    contactEmail: str
    matchPercentage: int
    matchReason: str
    alreadyExists: bool = False


class VendorSuggestionsResponse(BaseModel):
    suggestions: List[VendorSuggestion]
    count: int
