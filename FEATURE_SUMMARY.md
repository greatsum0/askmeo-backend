# Vendor Offers Extraction - Feature Summary

## Quick Overview

**Intelligent vendor offer extraction from message content using Claude AI.**

The system automatically analyzes incoming vendor messages and extracts key procurement terms (price, delivery, warranty, etc.), storing them in a structured format for easy comparison and analysis.

## For Frontend Developers

### Three New API Endpoints

#### 1. Get All Vendor Offers for a Deal
```
GET /api/deals/{dealId}/vendor-offers
```
Returns all vendor offers for a specific deal with initial/current/history tracking.

#### 2. Get Vendor's Offers for a Deal
```
GET /api/vendors/{vendorId}/offers/{dealId}
```
Returns a specific vendor's offers for a deal.

#### 3. Get Vendor's All Offers
```
GET /api/vendors/{vendorId}/offers
```
Returns all offers from a vendor across all deals.

### Typical Response

```json
{
  "data": [
    {
      "vendorId": "vendor-123",
      "dealId": "deal-456",
      "initialOffer": {
        "unitPrice": "$50",
        "delivery": "10 business days",
        "warranty": "2 years"
      },
      "currentOffer": {
        "unitPrice": "$45",
        "delivery": "5 business days",
        "warranty": "3 years"
      },
      "offerHistory": [
        {
          "timestamp": "2025-12-13T10:30:00",
          "offer": { "unitPrice": "$50", ... },
          "messageBody": "Thank you for your inquiry..."
        },
        {
          "timestamp": "2025-12-13T15:45:00",
          "offer": { "unitPrice": "$45", ... },
          "messageBody": "Based on your feedback..."
        }
      ]
    }
  ]
}
```

## What Gets Extracted

The AI looks for and extracts these fields from vendor messages:
- **unitPrice** - Price per unit
- **delivery** - Delivery timeline/terms
- **warranty** - Warranty period
- **maintenance** - Support/maintenance terms
- **payment_terms** - Payment conditions
- **min_order** - Minimum order quantity
- **lead_time** - Production/delivery lead time
- **quality_certifications** - Compliance/quality certs
- **support** - Support/service level
- **other_terms** - Any other important terms

## How It Works

1. Vendor sends a message via the thread/message endpoint
2. System automatically extracts key terms using Claude 3.5 Sonnet
3. Data is stored with:
   - **initialOffer**: From first message (never changes)
   - **currentOffer**: Latest terms (updated each message)
   - **offerHistory**: Complete timeline with timestamps
4. Frontend retrieves offers via the new endpoints

## Frontend Use Cases

### Display Offer Summary
```typescript
const offers = await fetch(`/api/deals/${dealId}/vendor-offers`).then(r => r.json());
offers.data.forEach(offer => {
  console.log(`${offer.vendorId}: ${offer.currentOffer.unitPrice}`);
});
```

### Track Price Changes
```typescript
const offer = offers.data[0];
const priceChanged = offer.currentOffer.unitPrice !== offer.initialOffer.unitPrice;
```

### Show Negotiation Timeline
```typescript
const timeline = offer.offerHistory.map(h => ({
  date: h.timestamp,
  price: h.offer.unitPrice,
  message: h.messageBody
}));
```

### Compare Vendors
```typescript
const vendors = offers.data.sort((a, b) =>
  parseFloat(a.currentOffer.unitPrice) - parseFloat(b.currentOffer.unitPrice)
);
// Sorted by lowest price
```

## Integration Steps

1. **Update** your API client to include the new endpoints
2. **Fetch** vendor offers when displaying deal comparisons
3. **Display** the structured offer data in your UI
4. **Track** changes using initialOffer vs currentOffer
5. **Show** timeline using offerHistory

## Error Handling

- If a message has no extractable data, the offer fields will be empty
- Historical messages still get stored even if extraction failed
- Message delivery is never blocked by extraction errors
- Check `offerHistory` to see what was extracted from each message

## Database

Offers are stored in MongoDB's `vendor_offers` collection with:
- Unique key: `vendorId + dealId`
- Automatic timestamps on each update
- Full message history preserved

## Performance

- Extraction happens asynchronously (non-blocking)
- Offers available immediately via API (no delay)
- Efficient database queries with indexed fields
- Scales to handle multiple vendors and deals

---

**For more details:** See `VENDOR_EXTRACTION.md` and `FRONTEND_INTEGRATION.md`
