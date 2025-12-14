from typing import List, Optional
import random


def calculate_match_percentage(
    vendor: dict,
    categories: Optional[List[str]] = None,
    budget: Optional[int] = None
) -> int:
    """
    Calculate vendor match percentage based on criteria.
    Currently randomized for demo purposes (will be replaced with AI scoring).
    """
    # Randomize match percentage between 60-95% for variety
    # Higher base if category matches
    base_score = 60

    if categories and vendor.get("category") in categories:
        base_score = 70  # Start higher if category matches

    # Add random variation
    randomized_score = base_score + random.randint(0, 25)

    # Cap at 95% max
    return min(randomized_score, 95)
