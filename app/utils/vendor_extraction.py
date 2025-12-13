import anthropic
import json
from typing import Dict, Any
from app.config import settings

# Lazy-load the client when first needed
_client = None

def _get_client():
    global _client
    if _client is None:
        _client = anthropic.Anthropic(api_key=settings.ANTHROPIC_API_KEY)
    return _client


def extract_vendor_info(message_body: str) -> Dict[str, Any]:
    """
    Extract vendor information from a message using Claude API.

    Extracts information like unit price, delivery, warranty, maintenance, etc.
    Returns a dict with extracted fields.
    """

    prompt = f"""You are an expert procurement analyst. Extract relevant business terms and information from the following vendor message.

Focus on extracting these fields (if present):
- unitPrice: The price per unit
- delivery: Delivery timeline or terms
- warranty: Warranty information
- maintenance: Maintenance terms or support
- payment_terms: Payment conditions
- min_order: Minimum order quantity
- lead_time: Lead time for delivery
- quality_certifications: Any quality or compliance certifications
- support: Support and service level details
- other_terms: Any other important business terms

Return a JSON object with only the fields that are mentioned. If a field is not mentioned, omit it.
Do not make up information. Only extract what is explicitly stated.

Vendor message:
{message_body}

Return ONLY a valid JSON object, no other text."""

    client = _get_client()
    message = client.messages.create(
        model="claude-3-5-sonnet-20241022",
        max_tokens=1024,
        messages=[
            {"role": "user", "content": prompt}
        ]
    )

    response_text = message.content[0].text

    try:
        extracted_data = json.loads(response_text)
    except json.JSONDecodeError:
        # If JSON parsing fails, return empty dict
        extracted_data = {}

    return extracted_data


async def update_vendor_offer(
    db,
    vendor_id: str,
    deal_id: str,
    extracted_info: Dict[str, Any],
    message_body: str
) -> None:
    """
    Update vendor information in the database.

    Stores both initial and current offers, updating only the current offer.
    """
    from datetime import datetime

    # Get or create vendor deal info
    vendor_info = await db.vendor_offers.find_one({
        "vendorId": vendor_id,
        "dealId": deal_id
    })

    if not vendor_info:
        # Create new vendor offer record
        vendor_info = {
            "vendorId": vendor_id,
            "dealId": deal_id,
            "initialOffer": extracted_info,
            "currentOffer": extracted_info,
            "offerHistory": [
                {
                    "timestamp": datetime.utcnow().isoformat(),
                    "offer": extracted_info,
                    "messageBody": message_body
                }
            ]
        }
        await db.vendor_offers.insert_one(vendor_info)
    else:
        # Update current offer, keep initial offer, track history
        await db.vendor_offers.update_one(
            {"_id": vendor_info["_id"]},
            {
                "$set": {
                    "currentOffer": extracted_info
                },
                "$push": {
                    "offerHistory": {
                        "timestamp": datetime.utcnow().isoformat(),
                        "offer": extracted_info,
                        "messageBody": message_body
                    }
                }
            }
        )
