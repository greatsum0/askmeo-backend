from pydantic import BaseModel, Field
from typing import Optional, List, Dict, Any
from datetime import datetime


class DealPriorities(BaseModel):
    deliveryUrgency: str = "medium"
    priceSensitivity: str = "medium"
    serviceLevel: str = "standard"
    riskTolerance: str = "medium"


class CompletionRule(BaseModel):
    type: str = "minimum_quotes"
    minimumQuotes: Optional[int] = 3
    metAt: Optional[str] = None


class Budget(BaseModel):
    min: str
    max: str
    currency: str = "USD"


class DealCreate(BaseModel):
    dealName: str
    selectedCategories: List[str] = []
    description: Optional[str] = None
    quotesNeeded: int = 3
    selectedVendors: List[str] = []
    comparisonCategories: List[str] = []
    budget: Optional[Budget] = None
    deadline: Optional[str] = None


class DealListItem(BaseModel):
    id: str
    title: str
    stage: str
    deadline: Optional[str] = None
    vendorCount: int = 0
    bestPrice: Optional[float] = None
    currency: str = "USD"


class DealDetail(BaseModel):
    id: str
    title: str
    purchaseRequestId: Optional[str] = None
    status: str = "setup"
    shortlistedVendors: List[str] = []
    priorities: DealPriorities = DealPriorities()
    completionRule: CompletionRule = CompletionRule()
    deadline: Optional[str] = None
    createdAt: str
    updatedAt: str


class PriceInfo(BaseModel):
    vendor: Optional[str] = None
    amount: float
    currency: str = "USD"


class DeliveryInfo(BaseModel):
    vendor: str
    days: int


class WarrantyInfo(BaseModel):
    vendor: str
    terms: str


class ServiceInfo(BaseModel):
    vendor: str
    description: str


class BenchmarkData(BaseModel):
    minPrice: PriceInfo
    medianPrice: PriceInfo
    maxPrice: PriceInfo
    bestDelivery: DeliveryInfo
    bestWarranty: WarrantyInfo
    bestService: ServiceInfo


class CollectionStatus(BaseModel):
    dealId: str
    received: int
    total: int
    rule: str
    minimumQuotes: int
    deadline: str
    met: bool


class PriceDetail(BaseModel):
    amount: float
    currency: str = "USD"


class VersionDetail(BaseModel):
    price: PriceDetail
    deliveryTime: str
    warranty: str
    paymentTerms: str
    version: int


class EvidenceLink(BaseModel):
    type: str
    threadId: Optional[str] = None
    messageId: Optional[str] = None
    attachmentId: Optional[str] = None
    pageNumber: Optional[int] = None


class ComparisonItem(BaseModel):
    vendorId: str
    vendorName: str
    currentVersion: VersionDetail
    evidenceLinks: Dict[str, List[EvidenceLink]] = {}


class InsightData(BaseModel):
    id: str
    type: str
    vendorId: str
    title: str
    description: str
    draftMessage: Optional[str] = None
    evidenceLinks: Optional[List[EvidenceLink]] = []
    suggestedAction: str


class LeverageInsightItem(BaseModel):
    category: str  # "pricing", "delivery", "warranty", "service", "risk", "negotiation"
    title: str
    description: str
    impact: str  # "high", "medium", "low"
    recommendation: str


class LeverageInsightResponse(BaseModel):
    generated_at: str
    insights: List[LeverageInsightItem]
    summary: str
    confidence_score: int  # 0-100
