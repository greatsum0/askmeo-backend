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

Fill and return only below JSON if it is relavent. If there is no information, fill NULL.
{{
    "minPrice": "...",
    "maxPrice": "...",
    "bestDelivery": "...",
    "bestWarranty": "...",
    "bestService": "...",
}}

use the following types_
class BenchmarkData(BaseModel):
    minPrice: PriceInfo
    medianPrice: PriceInfo
    maxPrice: PriceInfo
    bestDelivery: DeliveryInfo
    bestWarranty: WarrantyInfo
    bestService: ServiceInfo

class PriceInfo(BaseModel):
    vendor: Optional[str] = None
    amount: float
    currency: str = "USD"


class DeliveryInfo(BaseModel):
    vendor: str
    days: int


class WarrantyInfo(BaseModel):
    vendor: str
    terms: str


class ServiceInfo(BaseModel):
    vendor: str
    description: str
 return only the JSON object. return only a valid JSON. Do not include any other text or explanation. just return the JSON object. do not add any types or classes in the response. just return the JSON object with extracted fields. do not add ```json or any other markdown formatting.

"""

    client = _get_client()
    message = client.messages.create(
        model="claude-haiku-4-5-20251001",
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
        extracted_data = {"error": "Failed to parse JSON from AI response"}

    return extracted_data


async def update_vendor_offer(
    db,
    vendor_id: str,
    deal_id: str,
    extracted_info: Dict[str, Any],
    message_body: str
) -> None:
    """
    Update vendor information in the database and deal negotiation metadata.

    Stores both initial and current offers, updating only the current offer.
    Also updates the deal object with aggregated negotiation metadata.
    """
    from datetime import datetime
    from bson import ObjectId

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

    # Update deal with aggregated negotiation metadata
    await _update_deal_negotiation_metadata(db, deal_id)


def _parse_price(price_value) -> float | None:
    """Parse a price value from various formats to a float."""
    import re
    if price_value is None:
        return None
    try:
        if isinstance(price_value, (int, float)):
            return float(price_value)
        if isinstance(price_value, str):
            # Remove currency symbols and commas
            price_str = price_value.replace("$", "").replace(",", "").replace("€", "").replace("£", "").strip()
            # Extract first number
            match = re.search(r'[\d.]+', price_str)
            if match:
                return float(match.group())
    except (ValueError, TypeError):
        pass
    return None


def _parse_delivery_days(delivery_str) -> int | None:
    """Parse delivery string to extract number of days."""
    import re
    if delivery_str is None:
        return None
    try:
        if isinstance(delivery_str, (int, float)):
            return int(delivery_str)
        if isinstance(delivery_str, str):
            # Look for patterns like "3 days", "3-5 days", "within 3 days"
            match = re.search(r'(\d+)', delivery_str)
            if match:
                return int(match.group(1))
    except (ValueError, TypeError):
        pass
    return None


async def _update_deal_negotiation_metadata(db, deal_id: str) -> None:
    """
    Aggregate all vendor offers for a deal and update the deal's negotiation metadata.
    Also updates benchmarks and comparison data for frontend views.
    """
    from bson import ObjectId
    from datetime import datetime

    # Get all vendor offers for this deal
    vendor_offers = []
    async for offer in db.vendor_offers.find({"dealId": deal_id}):
        vendor_offers.append(offer)

    if not vendor_offers:
        return

    # Get vendor names for display
    vendor_names = {}
    for offer in vendor_offers:
        vendor_id = offer.get("vendorId")
        if ObjectId.is_valid(vendor_id):
            vendor = await db.vendors.find_one({"_id": ObjectId(vendor_id)})
            if vendor:
                vendor_names[vendor_id] = vendor.get("name", f"Vendor {vendor_id[:6]}")

    # Initialize tracking variables
    prices = []  # List of (vendor_id, vendor_name, amount, raw)
    deliveries = []  # List of (vendor_id, vendor_name, days, raw)
    warranties = []  # List of (vendor_id, vendor_name, terms)
    services = []  # List of (vendor_id, vendor_name, description)
    payment_terms_list = []  # List of (vendor_id, vendor_name, terms)

    # Build comparison data
    comparison_data = []

    for offer in vendor_offers:
        vendor_id = offer.get("vendorId")
        vendor_name = vendor_names.get(vendor_id, f"Vendor {vendor_id[:6] if vendor_id else 'Unknown'}")
        current_offer = offer.get("currentOffer", {})
        initial_offer = offer.get("initialOffer", {})
        history_count = len(offer.get("offerHistory", []))

        # Extract and track price
        unit_price = current_offer.get("unitPrice")
        price_amount = _parse_price(unit_price)
        if price_amount is not None:
            prices.append((vendor_id, vendor_name, price_amount, unit_price))

        # Extract and track delivery
        delivery = current_offer.get("delivery") or current_offer.get("lead_time")
        delivery_days = _parse_delivery_days(delivery)
        if delivery:
            deliveries.append((vendor_id, vendor_name, delivery_days, delivery))

        # Extract and track warranty
        warranty = current_offer.get("warranty")
        if warranty:
            warranties.append((vendor_id, vendor_name, warranty))

        # Extract and track service/support
        service = current_offer.get("support") or current_offer.get("maintenance")
        if service:
            services.append((vendor_id, vendor_name, service))

        # Extract and track payment terms
        payment_terms = current_offer.get("payment_terms")
        if payment_terms:
            payment_terms_list.append((vendor_id, vendor_name, payment_terms))

        # Build comparison entry for this vendor
        comparison_entry = {
            "vendorId": vendor_id,
            "vendorName": vendor_name,
            "currentVersion": {
                "price": {
                    "amount": price_amount if price_amount else 0,
                    "currency": "USD",
                    "raw": unit_price
                },
                "deliveryTime": delivery or "Not specified",
                "warranty": warranty or "Not specified",
                "paymentTerms": payment_terms or "Not specified",
                "version": history_count
            },
            "initialOffer": initial_offer,
            "currentOffer": current_offer,
            "evidenceLinks": {}
        }
        comparison_data.append(comparison_entry)

    # Calculate benchmarks
    benchmarks = {
        "minPrice": None,
        "medianPrice": None,
        "maxPrice": None,
        "bestDelivery": None,
        "bestWarranty": None,
        "bestService": None
    }

    # Calculate price benchmarks
    if prices:
        sorted_prices = sorted(prices, key=lambda x: x[2])
        min_price = sorted_prices[0]
        max_price = sorted_prices[-1]

        benchmarks["minPrice"] = {
            "vendor": min_price[1],
            "vendorId": min_price[0],
            "amount": min_price[2],
            "currency": "USD"
        }
        benchmarks["maxPrice"] = {
            "vendor": max_price[1],
            "vendorId": max_price[0],
            "amount": max_price[2],
            "currency": "USD"
        }

        # Calculate median
        mid = len(sorted_prices) // 2
        if len(sorted_prices) % 2 == 0:
            median_amount = (sorted_prices[mid - 1][2] + sorted_prices[mid][2]) / 2
        else:
            median_amount = sorted_prices[mid][2]
        benchmarks["medianPrice"] = {
            "amount": median_amount,
            "currency": "USD"
        }

    # Calculate delivery benchmark (lowest days is best)
    if deliveries:
        valid_deliveries = [(v, n, d, r) for v, n, d, r in deliveries if d is not None]
        if valid_deliveries:
            best_delivery = min(valid_deliveries, key=lambda x: x[2])
            benchmarks["bestDelivery"] = {
                "vendor": best_delivery[1],
                "vendorId": best_delivery[0],
                "days": best_delivery[2],
                "terms": best_delivery[3]
            }
        elif deliveries:
            # Use first delivery if no parseable days
            benchmarks["bestDelivery"] = {
                "vendor": deliveries[0][1],
                "vendorId": deliveries[0][0],
                "days": None,
                "terms": deliveries[0][3]
            }

    # Set warranty benchmark (first one for now, could be improved)
    if warranties:
        benchmarks["bestWarranty"] = {
            "vendor": warranties[0][1],
            "vendorId": warranties[0][0],
            "terms": warranties[0][2]
        }

    # Set service benchmark
    if services:
        benchmarks["bestService"] = {
            "vendor": services[0][1],
            "vendorId": services[0][0],
            "description": services[0][2]
        }

    # Build negotiation metadata
    negotiation_metadata = {
        "lastUpdated": datetime.utcnow().isoformat(),
        "vendorCount": len(vendor_offers),
        "offers": {},
        "summary": {
            "lowestPrice": benchmarks["minPrice"],
            "highestPrice": benchmarks["maxPrice"],
            "medianPrice": benchmarks["medianPrice"],
            "bestDelivery": benchmarks["bestDelivery"],
            "warranties": [{"vendorId": v, "vendor": n, "terms": t} for v, n, t in warranties],
            "paymentTerms": [{"vendorId": v, "vendor": n, "terms": t} for v, n, t in payment_terms_list]
        }
    }

    for offer in vendor_offers:
        vendor_id = offer.get("vendorId")
        negotiation_metadata["offers"][vendor_id] = {
            "vendorName": vendor_names.get(vendor_id, "Unknown"),
            "currentOffer": offer.get("currentOffer", {}),
            "initialOffer": offer.get("initialOffer", {}),
            "historyCount": len(offer.get("offerHistory", []))
        }

    # Update the deal document with all metadata
    if ObjectId.is_valid(deal_id):
        await db.deals.update_one(
            {"_id": ObjectId(deal_id)},
            {
                "$set": {
                    "negotiationMetadata": negotiation_metadata,
                    "benchmarks": benchmarks,
                    "comparisonData": comparison_data,
                    "updatedAt": datetime.utcnow().isoformat()
                }
            }
        )
