from pydantic import BaseModel, Field
from typing import Optional, List


class VendorContact(BaseModel):
    id: Optional[str] = None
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


class VendorDocument(BaseModel):
    id: str
    filename: str
    file_type: str
    file_path: str
    created_at: str


class VendorCreate(BaseModel):
    name: str
    description: Optional[str] = None
    behavioral_prompt: Optional[str] = None
    website: Optional[str] = None
    category: str
    region: Optional[str] = None
    tags: Optional[List[str]] = []
    contacts: List[VendorContact] = []
    criteria: Optional[VendorCriteria] = None
    notes: Optional[str] = None
    documents: Optional[List[VendorDocument]] = []
    sourcingCategories: Optional[List[str]] = None


class VendorListItem(BaseModel):
    id: str
    name: str
    category: str
    region: Optional[str] = None
    contacts: List[VendorContact] = []


class VendorDetail(BaseModel):
    id: str
    name: str
    description: Optional[str] = None
    behavioral_prompt: Optional[str] = None
    website: Optional[str] = None
    category: str
    region: Optional[str] = None
    tags: Optional[List[str]] = []
    contacts: List[VendorContact] = []
    criteria: Optional[VendorCriteria] = None
    notes: Optional[str] = None
    documents: Optional[List[VendorDocument]] = []
    sourcingCategories: Optional[List[str]] = None
    createdAt: str
    updatedAt: str


class VendorMatch(BaseModel):
    id: str
    name: str
    category: str
    matchPercentage: int


class VendorCreationResult(BaseModel):
    success: bool
    vendorId: Optional[str] = None
    vendorName: str
    error: Optional[str] = None


class BatchVendorCreate(BaseModel):
    vendors: List[VendorCreate]


class BatchVendorCreateResponse(BaseModel):
    results: List[VendorCreationResult]
    successCount: int
    failureCount: int
