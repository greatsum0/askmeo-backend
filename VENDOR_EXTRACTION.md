# Vendor Information Extraction Feature

This document describes the vendor information extraction feature that automatically processes incoming messages from vendors and extracts key negotiation terms using the Anthropic API.

## Overview

The system now automatically:
1. **Listens to incoming vendor messages** in negotiation threads
2. **Extracts key information** like unit price, delivery, warranty, maintenance, payment terms, etc.
3. **Stores vendor offers** with both initial and current versions
4. **Tracks offer history** to show how vendor proposals have evolved

## Architecture

### New Files

#### `app/utils/vendor_extraction.py`
Core module for vendor information extraction with two main functions:

- **`extract_vendor_info(message_body: str) -> Dict[str, Any]`**
  - Uses Claude 3.5 Sonnet to analyze vendor messages
  - Extracts structured information about vendor terms
  - Returns JSON object with extracted fields
  - Fields extracted: unitPrice, delivery, warranty, maintenance, payment_terms, min_order, lead_time, quality_certifications, support, other_terms

- **`update_vendor_offer(db, vendor_id, deal_id, extracted_info, message_body)`**
  - Stores extracted information in MongoDB
  - Preserves initial offer (never updated)
  - Updates current offer with latest information
  - Maintains full offer history with timestamps

### Modified Files

#### `app/routes/threads.py`
- **Integrated extraction into message pipeline**
  - When an incoming message is received, `extract_vendor_info()` is called
  - Extracted data is stored via `update_vendor_offer()`
  - Errors are logged but don't block message processing

#### `app/routes/vendors.py`
- **Added two new endpoints:**
  1. `GET /api/vendors/{vendor_id}/offers/{deal_id}` - Get vendor offers for specific deal
  2. `GET /api/vendors/{vendor_id}/offers` - Get all vendor offers across deals

#### `app/routes/deals.py`
- **Added new endpoint:**
  1. `GET /api/deals/{deal_id}/vendor-offers` - Get all vendor offers for a deal

#### `app/config.py`
- **Added ANTHROPIC_API_KEY** configuration parameter

#### `requirements.txt`
- **Added anthropic==0.34.1** dependency

## Database Structure

### vendor_offers Collection

```json
{
  "_id": ObjectId,
  "vendorId": "vendor_id",
  "dealId": "deal_id",
  "initialOffer": {
    "unitPrice": "$50",
    "delivery": "5 business days",
    "warranty": "2 years",
    ...
  },
  "currentOffer": {
    "unitPrice": "$45",
    "delivery": "3 business days",
    "warranty": "3 years",
    ...
  },
  "offerHistory": [
    {
      "timestamp": "2025-12-13T...",
      "offer": { ... },
      "messageBody": "original message text"
    },
    ...
  ]
}
```

## API Endpoints

### Get Vendor Offers for a Deal
```
GET /api/vendors/{vendor_id}/offers/{deal_id}
```

Response:
```json
{
  "data": {
    "vendorId": "...",
    "dealId": "...",
    "initialOffer": { ... },
    "currentOffer": { ... },
    "offerHistory": [ ... ]
  }
}
```

### Get All Vendor Offers
```
GET /api/vendors/{vendor_id}/offers
```

### Get All Vendor Offers for a Deal
```
GET /api/deals/{deal_id}/vendor-offers
```

## How It Works

1. **Message Received**: When a vendor reply arrives via POST to `/api/deals/{deal_id}/threads/{thread_id}/messages`
2. **Message Stored**: Message is added to the thread in MongoDB
3. **Extraction Triggered**: If message type is "incoming", the vendor extraction process starts
4. **Claude Analysis**: Claude 3.5 Sonnet analyzes the message body to extract key terms
5. **Database Update**: Extracted information is stored with:
   - Initial offer (preserved from first message)
   - Current offer (updated with each new message)
   - Full history of all offers and timestamps
6. **Response Sent**: Message endpoint returns immediately; extraction happens asynchronously

## Error Handling

- Extraction errors are logged but don't prevent message delivery
- If Claude API fails, the message still gets stored normally
- If JSON parsing fails, empty dict is returned and processing continues

## Information Extracted

The system focuses on extracting these procurement-relevant fields:
- **unitPrice**: Price per unit
- **delivery**: Delivery timeline or terms
- **warranty**: Warranty information
- **maintenance**: Maintenance terms or support
- **payment_terms**: Payment conditions
- **min_order**: Minimum order quantity
- **lead_time**: Lead time for delivery
- **quality_certifications**: Quality or compliance certifications
- **support**: Support and service level details
- **other_terms**: Any other important business terms

Only fields present in the message are extracted; the system doesn't create or infer missing information.
