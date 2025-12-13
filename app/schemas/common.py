from pydantic import BaseModel
from typing import Optional, Any, Dict


class ErrorResponse(BaseModel):
    code: str
    message: str
    details: Optional[Dict[str, Any]] = {}


class ErrorWrapper(BaseModel):
    error: ErrorResponse


class PaginationMeta(BaseModel):
    page: int
    limit: int
    total: int
    totalPages: int


class DataResponse(BaseModel):
    data: Any
    pagination: Optional[PaginationMeta] = None
