"""
AI-powered vendor suggestion service using Claude Haiku.
Generates vendor suggestions based on procurement criteria and checks for duplicates.
"""

import anthropic
import json
import logging
import re
from typing import List, Dict, Any, Optional
from app.config import settings

logger = logging.getLogger(__name__)

_client = None


def _get_client():
    """Lazy-load Anthropic client"""
    global _client
    if _client is None:
        _client = anthropic.Anthropic(api_key=settings.ANTHROPIC_API_KEY)
    return _client


async def check_vendor_exists(db, vendor_name: str, website: str) -> bool:
    """
    Check if vendor already exists in database.
    Uses case-insensitive name match or exact website match.
    """
    try:
        existing = await db.vendors.find_one({
            "$or": [
                {"name": {"$regex": f"^{re.escape(vendor_name)}$", "$options": "i"}},
                {"website": website} if website else {}
            ]
        })
        return existing is not None
    except Exception as e:
        logger.error(f"Error checking vendor existence: {e}")
        return False


async def generate_vendor_suggestions(
    categories: List[str],
    use_case: str,
    budget_min: int,
    budget_max: int,
    currency: str,
    priorities: List[str],
    vendor_criteria: Dict[str, Any],
    db
) -> List[Dict[str, Any]]:
    """
    Generate AI-powered vendor suggestions based on procurement criteria.

    Args:
        categories: List of product/service categories
        use_case: Description of what the procurement is for
        budget_min: Minimum budget
        budget_max: Maximum budget
        currency: Budget currency (e.g., USD, EUR)
        priorities: List of priorities (e.g., ["price", "delivery", "quality"])
        vendor_criteria: Dict with location, companySize, etc.
        db: MongoDB database instance for duplicate checking

    Returns:
        List of vendor suggestions with match scores
    """
    try:
        # Build the prompt for Claude
        prompt = f"""You are an expert procurement advisor with deep knowledge of global vendors across all industries.

Based on the following procurement requirements, suggest 5 real, well-known vendors that would be excellent matches:

REQUIREMENTS:
- Categories: {', '.join(categories) if categories else 'Any'}
- Use Case: {use_case}
- Budget Range: {currency} {budget_min:,} - {budget_max:,}
- Priorities: {', '.join(priorities) if priorities else 'None specified'}
- Preferred Region: {vendor_criteria.get('location', 'Any')}
- Company Size Preference: {vendor_criteria.get('companySize', 'Any')}

For each vendor, provide:
1. Real company name (must be an actual, existing company)
2. Primary category/specialty
3. Official website URL
4. Brief description (2-3 sentences about their strengths)
5. Primary region/headquarters location
6. Contact email (use standard format like contact@company.com if unknown)
7. Match percentage (60-95%, based on fit to requirements)
8. Match reason (why they're a good fit)

CRITICAL RULES:
- Only suggest real, existing companies you have knowledge of
- Prioritize well-established vendors with good reputations
- Match percentage should reflect actual alignment with requirements
- Vary match percentages (don't make all 85%)
- Consider budget constraints when suggesting vendors
- Align suggestions with stated priorities

Return ONLY valid JSON array (no markdown, no code blocks):
[
  {{
    "name": "Company Name",
    "category": "Primary Category",
    "website": "https://www.company.com",
    "description": "Brief description...",
    "region": "North America",
    "contactEmail": "contact@company.com",
    "matchPercentage": 88,
    "matchReason": "Strong expertise in category with proven track record..."
  }}
]

Return exactly an array of JSON objects, nothing else."""

        client = _get_client()
        message = client.messages.create(
            model="claude-haiku-4-5-20251001",
            max_tokens=2048,
            messages=[{"role": "user", "content": prompt}]
        )

        response_text = message.content[0].text.strip()
        logger.info(f"Claude response length: {len(response_text)}")
        # Try to parse JSON directly first
        try:
            suggestions = json.loads(response_text)
        except json.JSONDecodeError:
            # Try to extract from markdown code blocks
            pattern = r"```json\s*(\[.*\])\s*```"
            match = re.search(pattern, response_text, re.DOTALL)
            if match:
                try:
                    suggestions = json.loads(match.group(1))
                except json.JSONDecodeError:
                    logger.error(f"Failed to parse JSON from markdown: {response_text}")
                    return []
            else:
                # Try without code blocks
                pattern = r"```\s*(\[.*\])\s*```"
                match = re.search(pattern, response_text, re.DOTALL)
                if match:
                    try:
                        suggestions = json.loads(match.group(1))
                    except json.JSONDecodeError:
                        logger.error(f"Failed to parse JSON from response: {response_text}")
                        return []
                else:
                    
                    logger.error(f"No JSON found in response: {response_text}")
                    return []
                
        for vendor in suggestions:
            
            vendor['category'] = categories[0] if categories else "General"
        # Validate structure and check for duplicates
        if not isinstance(suggestions, list):
            logger.error(f"Expected list, got {type(suggestions)}")
            return []

        filtered_suggestions = []
        for suggestion in suggestions:
            if not isinstance(suggestion, dict):
                continue

            # Check if vendor already exists in database
            vendor_name = suggestion.get("name", "")
            vendor_website = suggestion.get("website", "")

            if vendor_name:
                exists = await check_vendor_exists(db, vendor_name, vendor_website)
                suggestion["alreadyExists"] = exists
                logger.info(f"Vendor '{vendor_name}' exists in DB: {exists}")

            filtered_suggestions.append(suggestion)

        logger.info(f"Generated {len(filtered_suggestions)} vendor suggestions")
        return filtered_suggestions

    except anthropic.APIError as e:
        logger.error(f"Claude API error: {e}")
        return []
    except Exception as e:
        logger.error(f"Unexpected error in vendor suggestion generation: {e}")
        return []
