from fastapi import APIRouter, HTTPException
from typing import List
from app.database import get_database
from app.schemas.sourcing import (
    SourcingCreate,
    SourcingListItem,
    SourcingDetail,
    VendorSuggestionRequest,
    VendorSuggestionsResponse,
)
from app.utils.vendor_suggestions import generate_vendor_suggestions
from datetime import datetime
from bson import ObjectId
import uuid

router = APIRouter()


@router.get("")
async def get_sourcing_projects():
    """Get all sourcing projects"""
    db = get_database()
    projects = []

    async for project in db.sourcing.find():
        projects.append({
            "id": str(project["_id"]),
            "title": project.get("title", ""),
            "category": project.get("category", ""),
            "status": project.get("status", "active"),
            "vendorsContacted": project.get("vendorsContacted", 0),
            "usableQuotes": project.get("usableQuotes", 0),
            "createdAt": project.get("createdAt", datetime.utcnow().isoformat())
        })

    return {"data": projects}


@router.get("/{project_id}")
async def get_sourcing_project(project_id: str):
    """Get single sourcing project"""
    db = get_database()

    if not ObjectId.is_valid(project_id):
        raise HTTPException(status_code=400, detail="Invalid project ID")

    project = await db.sourcing.find_one({"_id": ObjectId(project_id)})

    if not project:
        raise HTTPException(status_code=404, detail="Project not found")

    return {
        "data": {
            "id": str(project["_id"]),
            "title": project.get("title", ""),
            "category": project.get("category", ""),
            "status": project.get("status", "active"),
            "vendorsContacted": project.get("vendorsContacted", 0),
            "usableQuotes": project.get("usableQuotes", 0),
            "createdAt": project.get("createdAt", datetime.utcnow().isoformat()),
            "purchaseRequest": project.get("purchaseRequest")
        }
    }


@router.post("")
async def create_sourcing_project(project: SourcingCreate):
    """Create new sourcing project"""
    db = get_database()

    now = datetime.utcnow().isoformat()
    pr_id = f"pr{uuid.uuid4().hex[:6]}"

    project_dict = {
        "title": project.title,
        "category": project.selectedCategories[0] if project.selectedCategories else "General",
        "status": "active",
        "vendorsContacted": 0,
        "usableQuotes": 0,
        "createdAt": now,
        "purchaseRequest": {
            "id": pr_id,
            "useCase": project.useCase,
            "budget": {
                "min": project.budgetMin,
                "max": project.budgetMax,
                "currency": project.currency
            },
            "priorities": project.priorities,
            "vendorCriteria": project.vendorCriteria or {}
        }
    }

    result = await db.sourcing.insert_one(project_dict)
    created_project = await db.sourcing.find_one({"_id": result.inserted_id})

    return {
        "data": {
            "id": str(created_project["_id"]),
            "title": created_project["title"],
            "category": created_project["category"],
            "status": created_project["status"],
            "vendorsContacted": created_project["vendorsContacted"],
            "usableQuotes": created_project["usableQuotes"],
            "createdAt": created_project["createdAt"]
        }
    }


@router.post("/vendor-suggestions")
async def get_vendor_suggestions(request: VendorSuggestionRequest):
    """
    Generate AI-powered vendor suggestions based on procurement criteria.
    Returns up to 5 vendor suggestions with match percentages.
    """
    db = get_database()

    try:
        suggestions = await generate_vendor_suggestions(
            categories=request.selectedCategories,
            use_case=request.useCase,
            budget_min=request.budgetMin,
            budget_max=request.budgetMax,
            currency=request.currency,
            priorities=request.priorities,
            vendor_criteria=request.vendorCriteria or {},
            db=db
        )

        return {
            "data": {
                "suggestions": suggestions,
                "count": len(suggestions)
            }
        }
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Failed to generate vendor suggestions: {str(e)}"
        )
