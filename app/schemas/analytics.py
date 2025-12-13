from pydantic import BaseModel
from typing import List, Optional


class RecentDeal(BaseModel):
    id: str
    title: str
    savings: float
    completedAt: str


class TopVendor(BaseModel):
    vendorId: str
    name: str
    deals: int
    totalSavings: float
    avgSavingsPercent: float


class CategorySavings(BaseModel):
    category: str
    savings: float
    deals: int


class AnalyticsData(BaseModel):
    totalSavings: float
    avgNegotiationTime: float
    dealsCompleted: int
    vendorsEngaged: int
    successRate: float
    avgDiscount: float
    recentDeals: List[RecentDeal] = []
    topVendors: List[TopVendor] = []
    savingsByCategory: List[CategorySavings] = []
