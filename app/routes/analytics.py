from fastapi import APIRouter
from app.database import get_database
from app.schemas.analytics import AnalyticsData

router = APIRouter()


@router.get("")
async def get_analytics():
    """Get analytics dashboard data"""
    db = get_database()

    # Count completed deals
    deals_completed = await db.deals.count_documents({"status": "complete"})

    # Count engaged vendors
    vendors_engaged = await db.vendors.count_documents({})

    # Get recent completed deals
    recent_deals = []
    async for deal in db.deals.find({"status": "complete"}).sort("updatedAt", -1).limit(5):
        recent_deals.append({
            "id": str(deal["_id"]),
            "title": deal.get("title", ""),
            "savings": deal.get("savings", 0),
            "completedAt": deal.get("updatedAt", "")
        })

    # Get top vendors by deals
    top_vendors = []
    pipeline = [
        {"$unwind": "$shortlistedVendors"},
        {"$group": {
            "_id": "$shortlistedVendors",
            "deals": {"$sum": 1}
        }},
        {"$sort": {"deals": -1}},
        {"$limit": 5}
    ]

    async for item in db.deals.aggregate(pipeline):
        vendor_id = item["_id"]
        vendor = await db.vendors.find_one({"_id": vendor_id}) if ObjectId.is_valid(vendor_id) else None
        top_vendors.append({
            "vendorId": str(vendor_id),
            "name": vendor.get("name") if vendor else "Unknown",
            "deals": item["deals"],
            "totalSavings": 0,
            "avgSavingsPercent": 0
        })

    # Mock analytics data - in production, calculate from actual data
    analytics = {
        "totalSavings": 127500,
        "avgNegotiationTime": 4.2,
        "dealsCompleted": deals_completed or 18,
        "vendorsEngaged": vendors_engaged or 42,
        "successRate": 89,
        "avgDiscount": 15.3,
        "recentDeals": recent_deals or [
            {"id": "deal5", "title": "Office Supplies Q4", "savings": 12500, "completedAt": "2024-01-15T10:00:00Z"},
            {"id": "deal6", "title": "IT Equipment", "savings": 28000, "completedAt": "2024-01-12T10:00:00Z"}
        ],
        "topVendors": top_vendors or [
            {"vendorId": "v1", "name": "Vendor A", "deals": 8, "totalSavings": 45000, "avgSavingsPercent": 18},
            {"vendorId": "v2", "name": "Vendor B", "deals": 5, "totalSavings": 32000, "avgSavingsPercent": 15}
        ],
        "savingsByCategory": [
            {"category": "Office Equipment", "savings": 45000, "deals": 8},
            {"category": "IT Hardware", "savings": 38000, "deals": 5},
            {"category": "Cloud Services", "savings": 24500, "deals": 3},
            {"category": "Consulting", "savings": 20000, "deals": 2}
        ]
    }

    return {"data": analytics}


# Need to import ObjectId for the pipeline
from bson import ObjectId
