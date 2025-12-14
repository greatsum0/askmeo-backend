import anthropic
import json
import re
from datetime import datetime, timezone
from typing import Dict, Any, Optional
from bson import ObjectId
from app.config import settings

# Lazy-load the client when first needed
_client = None

import json
import re

def extract_json_from_response(response_text):
    # Pattern to match the JSON block inside triple backticks
    pattern = r"```json\s*(\{.*\})\s*```"
    
    # Search for the JSON block inside the response
    match = re.search(pattern, response_text, re.DOTALL)
    
    if match:
        # Extract the JSON part from the match
        json_text = match.group(1)
        try:
            # Try to load and validate the JSON (optional, just to ensure it's valid)
            json_data = json.loads(json_text)
            # Return the cleaned JSON object
            return json_data
        except json.JSONDecodeError:
            print("Invalid JSON format")
    
    return None


def _get_client():
    global _client
    if _client is None:
        _client = anthropic.Anthropic(api_key=settings.ANTHROPIC_API_KEY)
    return _client


def extract_vendor_info(message_body: str) -> Dict[str, Any]:
    """
    Extract vendor information from a message using Claude API.
    Returns a dict with extracted benchmark fields.
    """
    prompt = f"""You are an expert procurement analyst. Extract relevant business terms from the following vendor message.

Return ONLY a valid JSON object with these fields (omit fields not mentioned):
{{
    "minPrice": "<price as number or string with currency>",
    "maxPrice": "<price as number or string with currency>",
    "bestDelivery": "<delivery time, e.g. '3 days' or '1 week'>",
    "bestWarranty": "<warranty terms>",
    "bestService": "<service/support description>"
}}

Rules:
- read the sentces and make sense of them, for example do not just copy-paste prices without understanding what they mean.
- do not search for small or big numbers greedily, only extract what is relevant to the fields above.
- remember that you are extracting deal benchmark information.
- Only extract what is explicitly stated
- Do not make up information
- If a field is not mentioned, omit it entirely
- Return ONLY the JSON object, no other text

Remove ```json ```

RULES:
return only the JSON object. return only a valid JSON. 
Do not include any other text or explanation. just return the JSON object. do not add any types or classes in the response. just return the JSON object with extracted fields. do not add ```json or any other markdown formatting.

Vendor message:
{message_body}
"""

    client = _get_client()
    message = client.messages.create(
        model="claude-haiku-4-5-20251001",
        max_tokens=1024,
        messages=[{"role": "user", "content": prompt}]
    )

    response_text = message.content[0].text
    # Pattern to match the JSON block inside triple backticks
    pattern = r"```json\s*(\{.*\})\s*```"
    
    # Search for the JSON block inside the response
    match = re.search(pattern, response_text, re.DOTALL)
    
    if match:
        # Extract the JSON part from the match
        json_text = match.group(1)
    print(f"DEBUG extract_vendor_info: response_text={response_text}")

    try:
        extracted_data = json.loads(response_text)
    except json.JSONDecodeError:
        extracted_data = {"error": "Failed to parse JSON from AI response"}

    return extracted_data


def _parse_price(price_value) -> Optional[float]:
    """Parse a price value from various formats to a float."""
    if price_value is None:
        return None
    try:
        if isinstance(price_value, (int, float)):
            return float(price_value)
        if isinstance(price_value, str):
            price_str = price_value.replace("$", "").replace(",", "").replace("€", "").replace("£", "").strip()
            match = re.search(r'[\d.]+', price_str)
            if match:
                return float(match.group())
    except (ValueError, TypeError):
        pass
    return None


def _parse_delivery_days(delivery_str) -> Optional[int]:
    """Parse delivery string to extract number of days."""
    if delivery_str is None:
        return None
    try:
        if isinstance(delivery_str, (int, float)):
            return int(delivery_str)
        if isinstance(delivery_str, str):
            match = re.search(r'(\d+)', delivery_str)
            if match:
                return int(match.group(1))
    except (ValueError, TypeError):
        pass
    return None


async def update_deal_benchmarks(
    db,
    deal_id: str,
    vendor_id: str,
    extracted_info: Dict[str, Any]
) -> None:
    """
    Update deal benchmarks directly from extracted vendor email data.
    Compares with existing benchmarks and updates if the new values are better.
    """
    if not ObjectId.is_valid(deal_id):
        return

    # Get vendor name
    vendor_name = "Unknown"
    if ObjectId.is_valid(vendor_id):
        vendor = await db.vendors.find_one({"_id": ObjectId(vendor_id)})
        if vendor:
            vendor_name = vendor.get("name", f"Vendor {vendor_id[:6]}")

    # Get current deal and its benchmarks
    deal = await db.deals.find_one({"_id": ObjectId(deal_id)})
    if not deal:
        return

    current_benchmarks = deal.get("benchmarks") or {
        "minPrice": None,
        "medianPrice": None,
        "maxPrice": None,
        "bestDelivery": None,
        "bestWarranty": None,
        "bestService": None
    }

    # Parse extracted values
    new_min_price = _parse_price(extracted_info.get("minPrice"))
    new_max_price = _parse_price(extracted_info.get("maxPrice"))
    new_delivery = extracted_info.get("bestDelivery")
    new_delivery_days = _parse_delivery_days(new_delivery)
    new_warranty = extracted_info.get("bestWarranty")
    new_service = extracted_info.get("bestService")

    updated = False

    # Update minPrice if new price is lower or no current minPrice
    if new_min_price is not None:
        current_min = current_benchmarks.get("minPrice")
        current_min_amount = current_min.get("amount") if current_min else None
        if current_min_amount is None or new_min_price < current_min_amount:
            current_benchmarks["minPrice"] = {
                "vendor": vendor_name,
                "vendorId": vendor_id,
                "amount": new_min_price,
                "currency": "USD"
            }
            updated = True

    # Update maxPrice if new price is higher or no current maxPrice
    if new_max_price is not None:
        current_max = current_benchmarks.get("maxPrice")
        current_max_amount = current_max.get("amount") if current_max else None
        if current_max_amount is None or new_max_price > current_max_amount:
            current_benchmarks["maxPrice"] = {
                "vendor": vendor_name,
                "vendorId": vendor_id,
                "amount": new_max_price,
                "currency": "USD"
            }
            updated = True

    # Update medianPrice (simple average of min and max for now)
    min_price_obj = current_benchmarks.get("minPrice")
    max_price_obj = current_benchmarks.get("maxPrice")
    if min_price_obj and max_price_obj:
        min_amt = min_price_obj.get("amount", 0)
        max_amt = max_price_obj.get("amount", 0)
        if min_amt and max_amt:
            current_benchmarks["medianPrice"] = {
                "amount": (min_amt + max_amt) / 2,
                "currency": "USD"
            }
            updated = True

    # Update bestDelivery if new delivery is faster or no current delivery
    if new_delivery:
        current_delivery = current_benchmarks.get("bestDelivery")
        current_days = current_delivery.get("days") if current_delivery else None
        if current_days is None or (new_delivery_days is not None and new_delivery_days < current_days):
            current_benchmarks["bestDelivery"] = {
                "vendor": vendor_name,
                "vendorId": vendor_id,
                "days": new_delivery_days,
                "terms": new_delivery
            }
            updated = True

    # Update bestWarranty if no current warranty
    if new_warranty and not current_benchmarks.get("bestWarranty"):
        current_benchmarks["bestWarranty"] = {
            "vendor": vendor_name,
            "vendorId": vendor_id,
            "terms": new_warranty
        }
        updated = True

    # Update bestService if no current service
    if new_service and not current_benchmarks.get("bestService"):
        current_benchmarks["bestService"] = {
            "vendor": vendor_name,
            "vendorId": vendor_id,
            "description": new_service
        }
        updated = True

    # Update deal with new benchmarks
    if updated:
        await db.deals.update_one(
            {"_id": ObjectId(deal_id)},
            {
                "$set": {
                    "benchmarks": current_benchmarks,
                    "updatedAt": datetime.now(timezone.utc).isoformat()
                }
            }
        )


def extract_full_comparison_info(message_body: str) -> Dict[str, Any]:
    """
    Extract detailed comparison information from a vendor message for the full comparison table.
    Returns a dict with detailed vendor information for comparison.
    """
    prompt = f"""You are an expert procurement analyst. Extract relevant business terms from the following vendor message.

Return ONLY a valid JSON object with these fields (omit fields not mentioned):
{{
    "price": "<price as number or string with currency>",
    "bestDelivery": "<delivery time, e.g. '3 days' or '1 week'>",
    "bestWarranty": "<warranty terms>",
    "bestService": "<service/support description>"
}}

Rules:
- read the sentces and make sense of them, for example do not just copy-paste prices without understanding what they mean.
- do not search for small or big numbers greedily, only extract what is relevant to the fields above.
- remember that you are extracting deal benchmark information.
- Only extract what is explicitly stated
- Do not make up information
- If a field is not mentioned, omit it entirely

Remove ```json ```

RULES:
return only the JSON object. return only a valid JSON. 
Do not include any other text or explanation. just return the JSON object. do not add any types or classes in the response. just return the JSON object with extracted fields. do not add ```json or any other markdown formatting.

Vendor message:
{message_body}
"""

    client = _get_client()
    message = client.messages.create(
        model="claude-haiku-4-5-20251001",
        max_tokens=1024,
        messages=[{"role": "user", "content": prompt}]
    )

    response_text = message.content[0].text
    # Pattern to match the JSON block inside triple backticks
    pattern = r"```json\s*(\{.*\})\s*```"
    
    # Search for the JSON block inside the response
    match = re.search(pattern, response_text, re.DOTALL)
    
    if match:
        # Extract the JSON part from the match
        json_text = match.group(1)
    print(f"DEBUG extract_full_comparison_info: response_text={response_text}")

    try:
        extracted_data = json.loads(response_text)
    except json.JSONDecodeError:
        extracted_data = {}

    return extracted_data


async def update_deal_full_comparison(
    db,
    deal_id: str,
    vendor_id: str,
    vendor_name: str,
    extracted_comparison: Dict[str, Any]
) -> None:
    """
    Update deal's full comparison table with comprehensive vendor information.
    Keeps a detailed row for each vendor in the fullComparison array.
    """
    if not ObjectId.is_valid(deal_id):
        return

    # Parse price if available
    price_info = extracted_comparison.get("price",{})
    if isinstance(price_info, dict):
        price_amount = _parse_price(price_info.get("amount"))
    else:
        price_amount = _parse_price(price_info)

    # Parse delivery time
    delivery_time = extracted_comparison.get("deliveryTime", "")

    # Get current deal
    deal = await db.deals.find_one({"_id": ObjectId(deal_id)})
    if not deal:
        return

    # Get or initialize comparison data
    comparison_data = deal.get("fullComparison") or []

    # Find existing vendor entry or create new one
    vendor_index = None
    for i, item in enumerate(comparison_data):
        if item.get("vendorId") == vendor_id:
            vendor_index = i
            break
    current_vendor_item = comparison_data[vendor_index] if vendor_index is not None else None   
    if price_amount is None:
        price_amount = current_vendor_item["currentVersion"].get("price", {}).get("amount") if current_vendor_item else 0
    else:
        price_amount = price_amount
    if extracted_comparison.get("bestDelivery") is None:
        delivery_time = current_vendor_item["currentVersion"].get("deliveryTime") if current_vendor_item else "Not specified"
    else:
        delivery_time = extracted_comparison["bestDelivery"]
    if extracted_comparison.get("bestWarranty") is None:
        warranty = extracted_comparison["bestWarranty"] = current_vendor_item["currentVersion"].get("warranty") if current_vendor_item else "Not specified"
    else:
        warranty = extracted_comparison["bestWarranty"]
    if extracted_comparison.get("paymentTerms") is None:
        paymentTerms = extracted_comparison["paymentTerms"] = current_vendor_item["currentVersion"].get("paymentTerms") if current_vendor_item else "Not specified"
    else:
        paymentTerms = extracted_comparison["paymentTerms"]
    # Create the version detail for this vendor
    version_detail = {
        "price": {
            "amount": price_amount,
            "currency": "USD"
        },
        "deliveryTime": delivery_time,
        "warranty": warranty,
        "paymentTerms": paymentTerms
    }

    # Create or update vendor comparison item
    vendor_item = {
        "vendorId": vendor_id,
        "vendorName": vendor_name,
        "currentVersion": version_detail,
        "additionalInfo": {
            "minimumOrder": extracted_comparison.get("minimumOrder"),
            "volume": extracted_comparison.get("volume"),
            "serviceLevel": extracted_comparison.get("serviceLevel"),
            "availability": extracted_comparison.get("availability"),
            "compliance": extracted_comparison.get("compliance")
        },
        "updatedAt": datetime.now(timezone.utc).isoformat()
    }

    if vendor_index is not None:
        # Update existing vendor entry
        comparison_data[vendor_index] = vendor_item
    else:
        # Add new vendor entry
        comparison_data.append(vendor_item)

    # Update deal with new comparison data
    await db.deals.update_one(
        {"_id": ObjectId(deal_id)},
        {
            "$set": {
                "fullComparison": comparison_data,
                "updatedAt": datetime.now(timezone.utc).isoformat()
            }
        }
    )
