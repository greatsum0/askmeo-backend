from fastapi import APIRouter, HTTPException
from typing import List, Dict, Any
from app.database import get_database
from app.schemas.deal import (
    DealCreate, DealListItem, DealDetail, BenchmarkData,
    CollectionStatus, ComparisonItem, InsightData,
    PriceInfo, DeliveryInfo, WarrantyInfo, ServiceInfo,
    DealPriorities, CompletionRule, LeverageInsightResponse
)
from app.utils.prompt_generator import generate_vendor_email_prompts_for_deal
from app.services.negotiation import get_negotiation_service
from app.routes.threads import _create_and_send_initial_message
from datetime import datetime, timedelta
from bson import ObjectId
import uuid

router = APIRouter()


@router.get("")
async def get_deals():
    """Get all deals"""
    db = get_database()
    deals = []

    async for deal in db.deals.find():
        deals.append({
            "id": str(deal["_id"]),
            "title": deal.get("title", ""),
            "stage": deal.get("status", "setup"),
            "deadline": deal.get("deadline"),
            "vendorCount": len(deal.get("shortlistedVendors", [])),
            "bestPrice": deal.get("bestPrice", 0),
            "currency": "USD"
        })

    return {"data": deals}


@router.get("/{deal_id}")
async def get_deal(deal_id: str):
    """Get single deal details"""
    db = get_database()

    if not ObjectId.is_valid(deal_id):
        raise HTTPException(status_code=400, detail="Invalid deal ID")

    deal = await db.deals.find_one({"_id": ObjectId(deal_id)})

    if not deal:
        raise HTTPException(status_code=404, detail="Deal not found")

    return {
        "data": {
            "id": str(deal["_id"]),
            "title": deal.get("title", ""),
            "purchaseRequestId": deal.get("purchaseRequestId"),
            "status": deal.get("status", "setup"),
            "shortlistedVendors": deal.get("shortlistedVendors", []),
            "priorities": deal.get("priorities", {
                "deliveryUrgency": "medium",
                "priceSensitivity": "medium",
                "serviceLevel": "standard",
                "riskTolerance": "medium"
            }),
            "completionRule": deal.get("completionRule", {
                "type": "minimum_quotes",
                "minimumQuotes": 3
            }),
            "deadline": deal.get("deadline"),
            "createdAt": deal.get("createdAt", datetime.utcnow().isoformat()),
            "updatedAt": deal.get("updatedAt", datetime.utcnow().isoformat())
        }
    }


@router.post("")
async def create_deal(deal: DealCreate):
    """Create new deal"""
    db = get_database()

    now = datetime.utcnow().isoformat()
    deal_dict = {
        "title": deal.dealName,
        "selectedCategories": deal.selectedCategories,
        "description": deal.description,
        "shortlistedVendors": deal.selectedVendors,
        "comparisonCategories": deal.comparisonCategories,
        "budget": deal.budget.dict() if deal.budget else None,
        "deadline": deal.deadline,
        "status": "setup",
        "purchaseRequestId": f"pr{uuid.uuid4().hex[:6]}",
        "priorities": {
            "deliveryUrgency": "medium",
            "priceSensitivity": "high",
            "serviceLevel": "premium",
            "riskTolerance": "medium"
        },
        "completionRule": {
            "type": "minimum_quotes",
            "minimumQuotes": deal.quotesNeeded
        },
        "fullComparison": [],
        "benchmarks": {},
        "createdAt": now,
        "updatedAt": now
    }

    result = await db.deals.insert_one(deal_dict)
    created_deal = await db.deals.find_one({"_id": result.inserted_id})

    # Generate email prompts for selected vendors
    vendor_prompts = []
    created_threads = []
    thread_errors = []
    vendors = []

    if deal.selectedVendors:
        # Fetch all vendors
        for vendor_id in deal.selectedVendors:
            if ObjectId.is_valid(vendor_id):
                vendor = await db.vendors.find_one({"_id": ObjectId(vendor_id)})
                if vendor:
                    vendors.append(vendor)

        if vendors:
            # Generate email prompts
            vendor_prompts = generate_vendor_email_prompts_for_deal(
                deal_data=created_deal,
                vendors=vendors
            )

            # Auto-create conversations and send initial messages
            negotiation_service = await get_negotiation_service()

            for prompt_data in vendor_prompts:
                vendor_id = prompt_data["vendor_id"]
                vendor = next((v for v in vendors if str(v.get("_id")) == vendor_id), None)

                if vendor:
                    try:
                        result = await _create_and_send_initial_message(
                            db=db,
                            deal_id=str(created_deal["_id"]),
                            deal_title=created_deal["title"],
                            vendor_id=vendor_id,
                            vendor=vendor,
                            message_body=prompt_data["prompt"],
                            negotiation_service=negotiation_service
                        )

                        if result.get("error"):
                            thread_errors.append({
                                "vendorId": vendor_id,
                                "vendorName": vendor.get("name"),
                                "error": result["error"]
                            })
                        else:
                            thread_obj = result.get("thread")
                            if thread_obj:
                                created_threads.append({
                                    "id": str(thread_obj.get("_id")),
                                    "dealId": thread_obj.get("dealId"),
                                    "vendorId": thread_obj.get("vendorId"),
                                    "externalConversationId": thread_obj.get("externalConversationId"),
                                    "status": thread_obj.get("status"),
                                    "lastActivityAt": thread_obj.get("lastActivityAt"),
                                    "unreads": thread_obj.get("unreads", 0),
                                    "messageCount": len(thread_obj.get("messages", []))
                                })

                    except Exception as e:
                        thread_errors.append({
                            "vendorId": vendor_id,
                            "vendorName": vendor.get("name"),
                            "error": str(e)
                        })

            # Update deal status based on success
            new_status = "active" if created_threads else "setup"
            await db.deals.update_one(
                {"_id": created_deal["_id"]},
                {"$set": {"status": new_status}}
            )
            created_deal["status"] = new_status

    response_data = {
        "id": str(created_deal["_id"]),
        "title": created_deal["title"],
        "purchaseRequestId": created_deal.get("purchaseRequestId"),
        "status": created_deal["status"],
        "shortlistedVendors": created_deal.get("shortlistedVendors", []),
        "priorities": created_deal.get("priorities"),
        "completionRule": created_deal.get("completionRule"),
        "deadline": created_deal.get("deadline"),
        "createdAt": created_deal["createdAt"],
        "updatedAt": created_deal["updatedAt"],
        "vendorEmailPrompts": vendor_prompts
    }

    # Add threads and errors if they exist
    if created_threads:
        response_data["threads"] = created_threads
    if thread_errors:
        response_data["errors"] = thread_errors

    return {"data": response_data}


@router.get("/{deal_id}/benchmarks")
async def get_deal_benchmarks(deal_id: str):
    """Get market benchmarks for a deal - returns real data from vendor negotiations"""
    db = get_database()

    if not ObjectId.is_valid(deal_id):
        raise HTTPException(status_code=400, detail="Invalid deal ID")

    deal = await db.deals.find_one({"_id": ObjectId(deal_id)})
    if not deal:
        raise HTTPException(status_code=404, detail="Deal not found")

    # Get real benchmarks from deal if available
    stored_benchmarks = deal.get("benchmarks")

    if stored_benchmarks and any(v is not None for v in stored_benchmarks.values()):
        # Return real benchmarks from negotiations
        benchmarks = {
            "minPrice": stored_benchmarks.get("minPrice") or {"vendor": "N/A", "amount": 0, "currency": "USD"},
            "medianPrice": stored_benchmarks.get("medianPrice") or {"amount": 0, "currency": "USD"},
            "maxPrice": stored_benchmarks.get("maxPrice") or {"vendor": "N/A", "amount": 0, "currency": "USD"},
            "bestDelivery": stored_benchmarks.get("bestDelivery") or {"vendor": "N/A", "days": 0},
            "bestWarranty": stored_benchmarks.get("bestWarranty") or {"vendor": "N/A", "terms": "N/A"},
            "bestService": stored_benchmarks.get("bestService") or {"vendor": "N/A", "description": "N/A"}
        }
    else:
        # Return placeholder data when no negotiations have occurred yet
        benchmarks = {
            "minPrice": {"vendor": "Awaiting quotes", "amount": 0, "currency": "USD"},
            "medianPrice": {"amount": 0, "currency": "USD"},
            "maxPrice": {"vendor": "Awaiting quotes", "amount": 0, "currency": "USD"},
            "bestDelivery": {"vendor": "Awaiting quotes", "days": 0},
            "bestWarranty": {"vendor": "Awaiting quotes", "terms": "Awaiting quotes"},
            "bestService": {"vendor": "Awaiting quotes", "description": "Awaiting quotes"}
        }

    return {"data": benchmarks}


@router.get("/{deal_id}/collection-status")
async def get_collection_status(deal_id: str):
    """Get quote collection progress"""
    db = get_database()

    if not ObjectId.is_valid(deal_id):
        raise HTTPException(status_code=400, detail="Invalid deal ID")

    deal = await db.deals.find_one({"_id": ObjectId(deal_id)})
    if not deal:
        raise HTTPException(status_code=404, detail="Deal not found")

    # Count threads with replied status
    replied_count = await db.threads.count_documents({
        "dealId": deal_id,
        "status": "replied"
    })

    total_vendors = len(deal.get("shortlistedVendors", []))
    min_quotes = deal.get("completionRule", {}).get("minimumQuotes", 3)

    status = {
        "dealId": deal_id,
        "received": replied_count,
        "total": total_vendors,
        "rule": deal.get("completionRule", {}).get("type", "minimum_quotes"),
        "minimumQuotes": min_quotes,
        "deadline": deal.get("deadline") or (datetime.utcnow() + timedelta(days=7)).isoformat(),
        "met": replied_count >= min_quotes
    }

    return {"data": status}


@router.get("/{deal_id}/comparison")
async def get_comparison(deal_id: str):
    """Get vendor comparison table - returns real data from vendor negotiations"""
    db = get_database()

    if not ObjectId.is_valid(deal_id):
        raise HTTPException(status_code=400, detail="Invalid deal ID")

    deal = await db.deals.find_one({"_id": ObjectId(deal_id)})
    if not deal:
        raise HTTPException(status_code=404, detail="Deal not found")

    # Get real comparison data from deal if available
    full_comparison = deal.get("fullComparison")

    if full_comparison and len(full_comparison) > 0:
        # Return real comparison data from full comparison table
        return {"data": full_comparison}

    # If no comparison data yet, return placeholder for shortlisted vendors
    comparison = []
    for i, vendor_id in enumerate(deal.get("shortlistedVendors", [])):
        vendor = await db.vendors.find_one({"_id": ObjectId(vendor_id)}) if ObjectId.is_valid(vendor_id) else None
        vendor_name = vendor.get("name") if vendor else f"Vendor {i+1}"

        comparison.append({
            "vendorId": vendor_id,
            "vendorName": vendor_name,
            "currentVersion": {
                "price": {"amount": 0, "currency": "USD"},
                "deliveryTime": "Awaiting quote",
                "warranty": "Awaiting quote",
                "paymentTerms": "Awaiting quote",
                "version": 0
            },
            "additionalInfo": {},
            "updatedAt": deal.get("createdAt", datetime.utcnow().isoformat())
        })

    return {"data": comparison}


@router.get("/{deal_id}/insights")
async def get_insights(deal_id: str):
    """Get AI-generated leverage insights - fetches or generates from Claude Haiku"""
    from app.utils.vendor_extraction import generate_leverage_insights

    db = get_database()

    if not ObjectId.is_valid(deal_id):
        raise HTTPException(status_code=400, detail="Invalid deal ID")

    deal = await db.deals.find_one({"_id": ObjectId(deal_id)})
    if not deal:
        raise HTTPException(status_code=404, detail="Deal not found")

    # Check if cached insights are still valid (< 5 minutes old)
    insights_data = deal.get("leverage_insights")
    last_updated = deal.get("insights_last_updated")

    if insights_data and last_updated:
        last_updated_time = datetime.fromisoformat(last_updated)
        time_diff = (datetime.utcnow() - last_updated_time).total_seconds()
        if time_diff < 300:  # 5 minutes cache
            return {"data": insights_data}

    # Generate fresh insights
    try:
        insights = await generate_leverage_insights(
            benchmarks=deal.get("benchmarks", {}),
            full_comparison=deal.get("fullComparison", []),
            deal_priorities=deal.get("priorities", {}),
            budget=deal.get("budget", {})
        )

        # Cache insights in database
        await db.deals.update_one(
            {"_id": ObjectId(deal_id)},
            {
                "$set": {
                    "leverage_insights": insights,
                    "insights_last_updated": datetime.utcnow().isoformat()
                }
            }
        )

        return {"data": insights}
    except Exception as e:
        print(f"Error generating insights: {e}")
        # Return empty insights on error
        return {
            "data": {
                "generated_at": datetime.utcnow().isoformat(),
                "insights": [],
                "summary": "Unable to generate insights at this time",
                "confidence_score": 0
            }
        }


@router.post("/{deal_id}/insights/refresh")
async def refresh_insights(deal_id: str):
    """Force refresh leverage insights"""
    from app.utils.vendor_extraction import generate_leverage_insights

    db = get_database()

    if not ObjectId.is_valid(deal_id):
        raise HTTPException(status_code=400, detail="Invalid deal ID")

    deal = await db.deals.find_one({"_id": ObjectId(deal_id)})
    if not deal:
        raise HTTPException(status_code=404, detail="Deal not found")

    try:
        insights = await generate_leverage_insights(
            benchmarks=deal.get("benchmarks", {}),
            full_comparison=deal.get("fullComparison", []),
            deal_priorities=deal.get("priorities", {}),
            budget=deal.get("budget", {})
        )

        # Update insights in database
        await db.deals.update_one(
            {"_id": ObjectId(deal_id)},
            {
                "$set": {
                    "leverage_insights": insights,
                    "insights_last_updated": datetime.utcnow().isoformat()
                }
            }
        )

        return {"data": insights}
    except Exception as e:
        print(f"Error generating insights: {e}")
        raise HTTPException(status_code=500, detail="Failed to generate insights")
