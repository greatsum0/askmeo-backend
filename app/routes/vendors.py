from fastapi import APIRouter, HTTPException, Query
from typing import List, Optional
from app.database import get_database
from app.schemas.vendor import VendorCreate, VendorListItem, VendorDetail, VendorMatch
from app.utils.matching import calculate_match_percentage
from datetime import datetime
from bson import ObjectId
import uuid

router = APIRouter()


@router.get("/matches")
async def get_vendor_matches(
    categories: Optional[List[str]] = Query(None, alias="categories[]"),
    budget: Optional[int] = Query(None)
):
    """Get vendors with match percentage based on criteria"""
    db = get_database()
    vendors = []

    query = {}
    if categories:
        query["category"] = {"$in": categories}

    async for vendor in db.vendors.find(query):
        match_percentage = calculate_match_percentage(vendor, categories, budget)
        vendors.append({
            "id": str(vendor["_id"]),
            "name": vendor["name"],
            "category": vendor.get("category"),
            "matchPercentage": match_percentage
        })

    # Sort by match percentage
    vendors.sort(key=lambda x: x["matchPercentage"], reverse=True)

    return {"data": vendors}


@router.get("")
async def get_vendors():
    """Get all vendors"""
    db = get_database()
    vendors = []

    async for vendor in db.vendors.find():
        vendors.append({
            "id": str(vendor["_id"]),
            "name": vendor.get("name", ""),
            "category": vendor.get("category", ""),
            "region": vendor.get("region"),
            "contacts": vendor.get("contacts", [])
        })

    return {"data": vendors}


@router.get("/{vendor_id}")
async def get_vendor(vendor_id: str):
    """Get single vendor"""
    db = get_database()

    if not ObjectId.is_valid(vendor_id):
        raise HTTPException(status_code=400, detail="Invalid vendor ID")

    vendor = await db.vendors.find_one({"_id": ObjectId(vendor_id)})

    if not vendor:
        raise HTTPException(status_code=404, detail="Vendor not found")

    return {
        "data": {
            "id": str(vendor["_id"]),
            "name": vendor.get("name", ""),
            "description": vendor.get("description"),
            "behavioral_prompt": vendor.get("behavioral_prompt"),
            "website": vendor.get("website"),
            "category": vendor.get("category", ""),
            "region": vendor.get("region"),
            "tags": vendor.get("tags", []),
            "contacts": vendor.get("contacts", []),
            "criteria": vendor.get("criteria"),
            "notes": vendor.get("notes"),
            "documents": vendor.get("documents", []),
            "createdAt": vendor.get("createdAt", datetime.utcnow().isoformat()),
            "updatedAt": vendor.get("updatedAt", datetime.utcnow().isoformat())
        }
    }


@router.get("/{vendor_id}/offers/{deal_id}")
async def get_vendor_offers(vendor_id: str, deal_id: str):
    """Get vendor's current and initial offers for a specific deal"""
    db = get_database()

    if not ObjectId.is_valid(vendor_id):
        raise HTTPException(status_code=400, detail="Invalid vendor ID")

    vendor_offer = await db.vendor_offers.find_one({
        "vendorId": vendor_id,
        "dealId": deal_id
    })

    if not vendor_offer:
        return {
            "data": {
                "vendorId": vendor_id,
                "dealId": deal_id,
                "initialOffer": {},
                "currentOffer": {},
                "offerHistory": []
            }
        }

    return {
        "data": {
            "vendorId": vendor_id,
            "dealId": deal_id,
            "initialOffer": vendor_offer.get("initialOffer", {}),
            "currentOffer": vendor_offer.get("currentOffer", {}),
            "offerHistory": vendor_offer.get("offerHistory", [])
        }
    }


@router.get("/{vendor_id}/offers")
async def get_all_vendor_offers(vendor_id: str):
    """Get all vendor's offers across all deals"""
    db = get_database()

    if not ObjectId.is_valid(vendor_id):
        raise HTTPException(status_code=400, detail="Invalid vendor ID")

    vendor_offers = []
    async for offer in db.vendor_offers.find({"vendorId": vendor_id}):
        vendor_offers.append({
            "dealId": offer.get("dealId"),
            "initialOffer": offer.get("initialOffer", {}),
            "currentOffer": offer.get("currentOffer", {}),
            "offerHistory": offer.get("offerHistory", [])
        })

    return {"data": vendor_offers}


@router.post("")
async def create_vendor(vendor: VendorCreate):
    """Create new vendor"""
    db = get_database()

    now = datetime.utcnow().isoformat()

    # Add IDs to contacts if not present
    contacts = []
    for contact in vendor.contacts:
        contact_dict = contact.dict()
        if not contact_dict.get("id"):
            contact_dict["id"] = f"c{uuid.uuid4().hex[:6]}"
        contacts.append(contact_dict)

    # Process documents if provided
    documents = []
    if vendor.documents:
        for doc in vendor.documents:
            documents.append(doc.dict())

    vendor_dict = {
        "name": vendor.name,
        "description": vendor.description,
        "behavioral_prompt": vendor.behavioral_prompt,
        "website": vendor.website,
        "category": vendor.category,
        "region": vendor.region,
        "tags": vendor.tags or [],
        "contacts": contacts,
        "criteria": vendor.criteria.dict() if vendor.criteria else {},
        "notes": vendor.notes,
        "documents": documents,
        "createdAt": now,
        "updatedAt": now
    }

    result = await db.vendors.insert_one(vendor_dict)
    created_vendor = await db.vendors.find_one({"_id": result.inserted_id})

    return {
        "data": {
            "id": str(created_vendor["_id"]),
            "name": created_vendor["name"],
            "description": created_vendor.get("description"),
            "behavioral_prompt": created_vendor.get("behavioral_prompt"),
            "website": created_vendor.get("website"),
            "category": created_vendor["category"],
            "region": created_vendor.get("region"),
            "contacts": created_vendor.get("contacts", []),
            "criteria": created_vendor.get("criteria"),
            "documents": created_vendor.get("documents", []),
            "createdAt": created_vendor["createdAt"],
            "updatedAt": created_vendor["updatedAt"]
        }
    }
