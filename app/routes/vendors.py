from fastapi import APIRouter, HTTPException, Query
from typing import List, Optional
from app.database import get_database
from app.schemas.vendor import (
    VendorCreate,
    VendorListItem,
    VendorDetail,
    VendorMatch,
    BatchVendorCreate,
    BatchVendorCreateResponse,
    VendorCreationResult,
)
from app.utils.matching import calculate_match_percentage
from datetime import datetime
from bson import ObjectId
import uuid
import re
import logging
import json
import os

logger = logging.getLogger(__name__)

# Load available categories
CATEGORIES_FILE = os.path.join(os.path.dirname(__file__), '..', 'data', 'categories.json')
with open(CATEGORIES_FILE, 'r') as f:
    AVAILABLE_CATEGORIES = json.load(f)

router = APIRouter()


def validate_sourcing_categories(categories: Optional[List[str]]) -> bool:
    """Validate that sourcing categories are from the available categories list"""
    if not categories:
        return True
    return all(cat in AVAILABLE_CATEGORIES for cat in categories)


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
            "sourcingCategories": vendor.get("sourcingCategories", []),
            "documents": vendor.get("documents", []),
            "createdAt": vendor.get("createdAt", datetime.utcnow().isoformat()),
            "updatedAt": vendor.get("updatedAt", datetime.utcnow().isoformat())
        }
    }


@router.post("")
async def create_vendor(vendor: VendorCreate):
    """Create new vendor"""
    db = get_database()

    # Validate sourcing categories
    if vendor.sourcingCategories and not validate_sourcing_categories(vendor.sourcingCategories):
        invalid_cats = [cat for cat in vendor.sourcingCategories if cat not in AVAILABLE_CATEGORIES]
        raise HTTPException(
            status_code=400,
            detail=f"Invalid sourcing categories: {', '.join(invalid_cats)}"
        )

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
        "sourcingCategories": vendor.sourcingCategories or [],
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
            "sourcingCategories": created_vendor.get("sourcingCategories", []),
            "documents": created_vendor.get("documents", []),
            "createdAt": created_vendor["createdAt"],
            "updatedAt": created_vendor["updatedAt"]
        }
    }


@router.post("/batch")
async def create_vendors_batch(request: BatchVendorCreate):
    """
    Create multiple vendors at once.
    Returns results for each vendor (success or error).
    Continues creating remaining vendors even if some fail.
    """
    db = get_database()
    results = []
    success_count = 0
    failure_count = 0

    for vendor_data in request.vendors:
        try:
            # Validate sourcing categories
            if vendor_data.sourcingCategories and not validate_sourcing_categories(vendor_data.sourcingCategories):
                invalid_cats = [cat for cat in vendor_data.sourcingCategories if cat not in AVAILABLE_CATEGORIES]
                results.append({
                    "success": False,
                    "vendorName": vendor_data.name,
                    "error": f"Invalid sourcing categories: {', '.join(invalid_cats)}"
                })
                failure_count += 1
                logger.info(f"Skipped vendor {vendor_data.name} due to invalid sourcing categories")
                continue

            now = datetime.utcnow().isoformat()

            # Check for duplicates (case-insensitive name or exact website match)
            existing = await db.vendors.find_one({
                "$or": [
                    {"name": {"$regex": f"^{re.escape(vendor_data.name)}$", "$options": "i"}},
                    {"website": vendor_data.website} if vendor_data.website else {}
                ]
            })

            if existing:
                results.append({
                    "success": False,
                    "vendorName": vendor_data.name,
                    "error": "Vendor already exists"
                })
                failure_count += 1
                logger.info(f"Skipped duplicate vendor: {vendor_data.name}")
                continue

            # Process contacts
            contacts = []
            for contact in vendor_data.contacts:
                contact_dict = contact.dict()
                if not contact_dict.get("id"):
                    contact_dict["id"] = f"c{uuid.uuid4().hex[:6]}"
                contacts.append(contact_dict)

            # Create vendor document
            vendor_dict = {
                "name": vendor_data.name,
                "description": vendor_data.description,
                "behavioral_prompt": vendor_data.behavioral_prompt,
                "website": vendor_data.website,
                "category": vendor_data.category,
                "region": vendor_data.region,
                "tags": vendor_data.tags or [],
                "contacts": contacts,
                "criteria": vendor_data.criteria.dict() if vendor_data.criteria else {},
                "notes": vendor_data.notes,
                "sourcingCategories": vendor_data.sourcingCategories or [],
                "documents": [],
                "createdAt": now,
                "updatedAt": now
            }

            result = await db.vendors.insert_one(vendor_dict)

            results.append({
                "success": True,
                "vendorId": str(result.inserted_id),
                "vendorName": vendor_data.name
            })
            success_count += 1
            logger.info(f"Created vendor: {vendor_data.name}")

        except Exception as e:
            results.append({
                "success": False,
                "vendorName": vendor_data.name,
                "error": str(e)
            })
            failure_count += 1
            logger.error(f"Error creating vendor {vendor_data.name}: {e}")

    return {
        "data": {
            "results": results,
            "successCount": success_count,
            "failureCount": failure_count
        }
    }
