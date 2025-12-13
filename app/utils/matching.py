from typing import List, Optional


def calculate_match_percentage(
    vendor: dict,
    categories: Optional[List[str]] = None,
    budget: Optional[int] = None
) -> int:
    """Calculate vendor match percentage based on criteria"""
    score = 0
    total_factors = 0

    # Category match (40% weight)
    if categories and vendor.get("category") in categories:
        score += 40
    total_factors += 40

    # Budget compatibility (30% weight)
    if budget:
        # Assume match if vendor exists
        score += 30
    total_factors += 30

    # Other factors (30% weight) - contacts, region, etc.
    if vendor.get("contacts"):
        score += 15
    if vendor.get("region"):
        score += 15
    total_factors += 30

    return int((score / total_factors) * 100) if total_factors > 0 else 0
