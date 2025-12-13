# askMeo Frontend - Backend API Specification

This document contains all the API endpoints, curl requests, and response bodies needed for the askMeo frontend to fully function with backend API calls.

**Base URL:** `http://localhost:3000/api`

---

## Table of Contents
1. [Sourcing Projects APIs](#sourcing-projects-apis)
2. [Deal/Negotiation APIs](#dealnegotiation-apis)
3. [Vendor APIs](#vendor-apis)
4. [Thread & Message APIs](#thread--message-apis)
5. [Analytics APIs](#analytics-apis)

---

## Sourcing Projects APIs

### 1. Get Sourcing Projects List

**Endpoint:** `GET /api/sourcing`

**Description:** Retrieve all sourcing projects

**curl Request:**
```bash
curl -X GET http://localhost:3000/api/sourcing \
  -H "Content-Type: application/json"
```

**Response Body:**
```json
{
  "data": [
    {
      "id": "exp1",
      "title": "Coffee Machines - Q1 2024",
      "category": "Office Equipment",
      "status": "active",
      "vendorsContacted": 8,
      "usableQuotes": 5,
      "createdAt": "2024-01-15T10:00:00Z"
    },
    {
      "id": "exp2",
      "title": "IT Hardware Refresh",
      "category": "IT Hardware",
      "status": "complete",
      "vendorsContacted": 12,
      "usableQuotes": 8,
      "createdAt": "2024-01-10T10:00:00Z"
    }
  ]
}
```

### 2. Get Single Sourcing Project

**Endpoint:** `GET /api/sourcing/:id`

**Description:** Retrieve details of a specific sourcing project

**curl Request:**
```bash
curl -X GET http://localhost:3000/api/sourcing/exp1 \
  -H "Content-Type: application/json"
```

**Response Body:**
```json
{
  "data": {
    "id": "exp1",
    "title": "Coffee Machines - Q1 2024",
    "category": "Office Equipment",
    "status": "active",
    "vendorsContacted": 8,
    "usableQuotes": 5,
    "createdAt": "2024-01-15T10:00:00Z",
    "purchaseRequest": {
      "id": "pr1",
      "useCase": "High-capacity coffee machines for office of 100+ employees",
      "budget": {
        "min": 10000,
        "max": 50000,
        "currency": "USD"
      },
      "priorities": ["quality", "service"],
      "vendorCriteria": {
        "location": ["US East Coast"],
        "companySize": "medium"
      }
    }
  }
}
```

### 3. Create Sourcing Project

**Endpoint:** `POST /api/sourcing`

**Description:** Create a new sourcing project

**curl Request:**
```bash
curl -X POST http://localhost:3000/api/sourcing \
  -H "Content-Type: application/json" \
  -d '{
    "title": "Office Furniture Q2 2024",
    "selectedCategories": ["Office Furniture", "Office Equipment"],
    "useCase": "Ergonomic chairs and desks for new office space",
    "budgetMin": 20000,
    "budgetMax": 80000,
    "currency": "USD",
    "priorities": ["quality", "delivery"],
    "vendorCriteria": {
      "location": "US",
      "companySize": "large"
    }
  }'
```

**Response Body:**
```json
{
  "data": {
    "id": "exp3",
    "title": "Office Furniture Q2 2024",
    "category": "Office Furniture",
    "status": "active",
    "vendorsContacted": 0,
    "usableQuotes": 0,
    "createdAt": "2024-01-20T14:30:00Z"
  }
}
```

---

## Deal/Negotiation APIs

### 4. Get Deals List

**Endpoint:** `GET /api/deals`

**Description:** Retrieve all negotiations/deals

**curl Request:**
```bash
curl -X GET http://localhost:3000/api/deals \
  -H "Content-Type: application/json"
```

**Response Body:**
```json
{
  "data": [
    {
      "id": "deal1",
      "title": "Office Supplies - Q1 2024",
      "stage": "negotiation",
      "deadline": "2024-02-15",
      "vendorCount": 4,
      "bestPrice": 5000,
      "currency": "USD"
    },
    {
      "id": "deal2",
      "title": "IT Equipment Procurement",
      "stage": "collection",
      "deadline": "2024-02-20",
      "vendorCount": 3,
      "bestPrice": 15000,
      "currency": "USD"
    }
  ]
}
```

### 5. Get Single Deal

**Endpoint:** `GET /api/deals/:dealId`

**Description:** Retrieve details of a specific deal

**curl Request:**
```bash
curl -X GET http://localhost:3000/api/deals/deal1 \
  -H "Content-Type: application/json"
```

**Response Body:**
```json
{
  "data": {
    "id": "deal1",
    "title": "Office Supplies - Q1 2024",
    "purchaseRequestId": "pr1",
    "status": "negotiation",
    "shortlistedVendors": ["v1", "v2", "v3"],
    "priorities": {
      "deliveryUrgency": "high",
      "priceSensitivity": "medium",
      "serviceLevel": "standard",
      "riskTolerance": "low"
    },
    "completionRule": {
      "type": "minimum_quotes",
      "minimumQuotes": 3,
      "metAt": "2024-01-18T10:00:00Z"
    },
    "deadline": "2024-02-15T23:59:59Z",
    "createdAt": "2024-01-10T10:00:00Z",
    "updatedAt": "2024-01-18T10:00:00Z"
  }
}
```

### 6. Create Deal

**Endpoint:** `POST /api/deals`

**Description:** Create a new negotiation deal

**curl Request:**
```bash
curl -X POST http://localhost:3000/api/deals \
  -H "Content-Type: application/json" \
  -d '{
    "dealName": "Cloud Services Procurement",
    "selectedCategories": ["Cloud Services", "IT Services"],
    "description": "Enterprise cloud infrastructure for 3-year contract",
    "quotesNeeded": 3,
    "selectedVendors": ["v1", "v2", "v3"],
    "comparisonCategories": ["Price", "Delivery Time", "Warranty", "Payment Terms"],
    "budget": {
      "min": "50000",
      "max": "200000",
      "currency": "USD"
    },
    "deadline": "2024-03-01"
  }'
```

**Response Body:**
```json
{
  "data": {
    "id": "deal3",
    "title": "Cloud Services Procurement",
    "purchaseRequestId": "pr5",
    "status": "setup",
    "shortlistedVendors": ["v1", "v2", "v3"],
    "priorities": {
      "deliveryUrgency": "medium",
      "priceSensitivity": "high",
      "serviceLevel": "premium",
      "riskTolerance": "medium"
    },
    "completionRule": {
      "type": "minimum_quotes",
      "minimumQuotes": 3
    },
    "deadline": "2024-03-01T23:59:59Z",
    "createdAt": "2024-01-20T15:00:00Z",
    "updatedAt": "2024-01-20T15:00:00Z"
  }
}
```

### 7. Get Deal Benchmarks

**Endpoint:** `GET /api/deals/:dealId/benchmarks`

**Description:** Retrieve market benchmarks for a deal

**curl Request:**
```bash
curl -X GET http://localhost:3000/api/deals/deal1/benchmarks \
  -H "Content-Type: application/json"
```

**Response Body:**
```json
{
  "data": {
    "minPrice": {
      "vendor": "Vendor A",
      "amount": 4500,
      "currency": "USD"
    },
    "medianPrice": {
      "amount": 5200,
      "currency": "USD"
    },
    "maxPrice": {
      "vendor": "Vendor C",
      "amount": 6000,
      "currency": "USD"
    },
    "bestDelivery": {
      "vendor": "Vendor B",
      "days": 3
    },
    "bestWarranty": {
      "vendor": "Vendor A",
      "terms": "2 years"
    },
    "bestService": {
      "vendor": "Vendor B",
      "description": "Full management"
    }
  }
}
```

### 8. Get Collection Status

**Endpoint:** `GET /api/deals/:dealId/collection-status`

**Description:** Retrieve quote collection progress for a deal

**curl Request:**
```bash
curl -X GET http://localhost:3000/api/deals/deal1/collection-status \
  -H "Content-Type: application/json"
```

**Response Body:**
```json
{
  "data": {
    "dealId": "deal1",
    "received": 2,
    "total": 3,
    "rule": "minimum_quotes",
    "minimumQuotes": 3,
    "deadline": "2024-01-23T23:59:59Z",
    "met": false
  }
}
```

### 9. Get Deal Comparison Table

**Endpoint:** `GET /api/deals/:dealId/comparison`

**Description:** Retrieve vendor comparison data for a deal

**curl Request:**
```bash
curl -X GET http://localhost:3000/api/deals/deal1/comparison \
  -H "Content-Type: application/json"
```

**Response Body:**
```json
{
  "data": [
    {
      "vendorId": "v1",
      "vendorName": "Vendor A",
      "currentVersion": {
        "price": {
          "amount": 4500,
          "currency": "USD"
        },
        "deliveryTime": "5 days",
        "warranty": "2 years",
        "paymentTerms": "Net 30",
        "version": 1
      },
      "evidenceLinks": {
        "price": [
          {
            "type": "email_snippet",
            "threadId": "thread1",
            "messageId": "msg1"
          }
        ]
      }
    },
    {
      "vendorId": "v2",
      "vendorName": "Vendor B",
      "currentVersion": {
        "price": {
          "amount": 5200,
          "currency": "USD"
        },
        "deliveryTime": "3 days",
        "warranty": "3 years",
        "paymentTerms": "Net 45",
        "version": 1
      },
      "evidenceLinks": {
        "price": [
          {
            "type": "pdf_page",
            "attachmentId": "att2",
            "pageNumber": 1
          }
        ]
      }
    }
  ]
}
```

---

## Vendor APIs

### 10. Get Vendors List

**Endpoint:** `GET /api/vendors`

**Description:** Retrieve all vendors in the database

**curl Request:**
```bash
curl -X GET http://localhost:3000/api/vendors \
  -H "Content-Type: application/json"
```

**Response Body:**
```json
{
  "data": [
    {
      "id": "v1",
      "name": "Vendor A",
      "category": "Office Equipment",
      "region": "US East",
      "contacts": [
        {
          "id": "c1",
          "email": "contact@vendora.com",
          "name": "John Doe"
        }
      ]
    },
    {
      "id": "v2",
      "name": "Vendor B",
      "category": "Office Equipment",
      "region": "US West",
      "contacts": [
        {
          "id": "c2",
          "email": "sales@vendorb.com",
          "name": "Jane Smith"
        }
      ]
    },
    {
      "id": "v3",
      "name": "Vendor C",
      "category": "IT Hardware",
      "region": "Europe",
      "contacts": [
        {
          "id": "c3",
          "email": "info@vendorc.com",
          "name": "Mike Johnson"
        }
      ]
    }
  ]
}
```

### 11. Get Single Vendor

**Endpoint:** `GET /api/vendors/:vendorId`

**Description:** Retrieve details of a specific vendor

**curl Request:**
```bash
curl -X GET http://localhost:3000/api/vendors/v1 \
  -H "Content-Type: application/json"
```

**Response Body:**
```json
{
  "data": {
    "id": "v1",
    "name": "Vendor A",
    "website": "https://vendora.com",
    "category": "Office Equipment",
    "region": "US East",
    "tags": ["Office Supplies", "Fast Delivery", "Competitive Pricing"],
    "contacts": [
      {
        "id": "c1",
        "name": "John Doe",
        "email": "contact@vendora.com",
        "title": "Sales Manager",
        "phone": "+1-555-0101"
      }
    ],
    "criteria": {
      "location": ["US East Coast"],
      "companySize": "medium",
      "certifications": ["ISO 9001"],
      "sustainability": true,
      "paymentTerms": ["Net 30", "Net 60"]
    },
    "notes": "Reliable vendor with excellent customer service",
    "createdAt": "2023-12-01T10:00:00Z",
    "updatedAt": "2024-01-15T14:30:00Z"
  }
}
```

### 12. Get Vendors with Match Percentage (for Deal Setup)

**Endpoint:** `GET /api/vendors/matches?categories[]=Office Equipment&budget=50000`

**Description:** Get vendors with match percentage based on criteria

**curl Request:**
```bash
curl -X GET "http://localhost:3000/api/vendors/matches?categories[]=Office%20Equipment&budget=50000" \
  -H "Content-Type: application/json"
```

**Response Body:**
```json
{
  "data": [
    {
      "id": "v1",
      "name": "Vendor A",
      "category": "Office Equipment",
      "matchPercentage": 95
    },
    {
      "id": "v2",
      "name": "Vendor B",
      "category": "Office Equipment",
      "matchPercentage": 88
    },
    {
      "id": "v4",
      "name": "Vendor D",
      "category": "Office Equipment",
      "matchPercentage": 76
    }
  ]
}
```

### 13. Create Vendor

**Endpoint:** `POST /api/vendors`

**Description:** Add a new vendor to the database

**curl Request:**
```bash
curl -X POST http://localhost:3000/api/vendors \
  -H "Content-Type: application/json" \
  -d '{
    "name": "Vendor D",
    "website": "https://vendord.com",
    "category": "Cloud Services",
    "region": "Global",
    "contacts": [
      {
        "name": "Sarah Johnson",
        "email": "sarah@vendord.com",
        "title": "Enterprise Sales",
        "phone": "+1-555-0202"
      }
    ],
    "criteria": {
      "companySize": "enterprise",
      "certifications": ["SOC 2", "ISO 27001"],
      "sustainability": true
    }
  }'
```

**Response Body:**
```json
{
  "data": {
    "id": "v4",
    "name": "Vendor D",
    "website": "https://vendord.com",
    "category": "Cloud Services",
    "region": "Global",
    "contacts": [
      {
        "id": "c4",
        "name": "Sarah Johnson",
        "email": "sarah@vendord.com",
        "title": "Enterprise Sales",
        "phone": "+1-555-0202"
      }
    ],
    "criteria": {
      "companySize": "enterprise",
      "certifications": ["SOC 2", "ISO 27001"],
      "sustainability": true
    },
    "createdAt": "2024-01-20T16:00:00Z",
    "updatedAt": "2024-01-20T16:00:00Z"
  }
}
```

---

## Thread & Message APIs

### 14. Get Threads for Deal

**Endpoint:** `GET /api/deals/:dealId/threads`

**Description:** Retrieve all vendor communication threads for a deal

**curl Request:**
```bash
curl -X GET http://localhost:3000/api/deals/deal1/threads \
  -H "Content-Type: application/json"
```

**Response Body:**
```json
{
  "data": [
    {
      "id": "thread1",
      "dealId": "deal1",
      "vendorId": "v1",
      "status": "replied",
      "lastActivityAt": "2024-01-20T14:30:00Z",
      "unreads": 2,
      "messages": [
        {
          "id": "msg1",
          "threadId": "thread1",
          "from": "sales@vendora.com",
          "to": "procurement@company.com",
          "subject": "RE: Your RFQ - Quote for Office Equipment",
          "body": "Hi Procurement Team,\n\nThank you for your inquiry. Please find our quote below:\n- Unit Price: $4,500\n- Delivery: 5-7 business days\n- Warranty: 2-year manufacturer warranty\n\nBest regards,\nJohn Smith",
          "attachments": [
            {
              "id": "att1",
              "filename": "Vendor_A_Quote_2024.pdf",
              "contentType": "application/pdf",
              "size": 256000,
              "url": "https://storage.example.com/quotes/att1.pdf",
              "type": "pdf"
            }
          ],
          "sentAt": "2024-01-20T10:15:00Z",
          "type": "reply"
        },
        {
          "id": "msg2",
          "threadId": "thread1",
          "from": "procurement@company.com",
          "to": "sales@vendora.com",
          "subject": "RE: Your RFQ - Quote for Office Equipment",
          "body": "Hi John,\n\nThank you for the quote. Could you clarify:\n1. Volume discounts for 10+ units?\n2. Accelerate delivery to 3 days?\n3. Net 60 payment terms?\n\nBest regards,\nProcurement Team",
          "attachments": [],
          "sentAt": "2024-01-20T14:30:00Z",
          "type": "counter"
        }
      ]
    },
    {
      "id": "thread2",
      "dealId": "deal1",
      "vendorId": "v2",
      "status": "waiting",
      "lastActivityAt": "2024-01-19T10:15:00Z",
      "unreads": 0,
      "messages": [
        {
          "id": "msg3",
          "threadId": "thread2",
          "from": "procurement@company.com",
          "to": "contact@vendorb.com",
          "subject": "RFQ: Office Equipment Quote Request",
          "body": "Hi Vendor B Team,\n\nWe're requesting a quote for office equipment. Please provide pricing and delivery information.\n\nThanks,\nProcurement Team",
          "attachments": [],
          "sentAt": "2024-01-19T10:15:00Z",
          "type": "outreach"
        }
      ]
    }
  ]
}
```

### 15. Send Message

**Endpoint:** `POST /api/deals/:dealId/threads/:threadId/messages`

**Description:** Send a message in a thread

**curl Request:**
```bash
curl -X POST http://localhost:3000/api/deals/deal1/threads/thread1/messages \
  -H "Content-Type: application/json" \
  -d '{
    "from": "procurement@company.com",
    "to": "sales@vendora.com",
    "subject": "RE: Your RFQ - Quote for Office Equipment",
    "body": "Hi John,\n\nThank you for clarifying. We would like to proceed with your offer.\n\nBest regards,\nProcurement Team",
    "type": "reply"
  }'
```

**Response Body:**
```json
{
  "data": {
    "id": "msg4",
    "threadId": "thread1",
    "from": "procurement@company.com",
    "to": "sales@vendora.com",
    "subject": "RE: Your RFQ - Quote for Office Equipment",
    "body": "Hi John,\n\nThank you for clarifying. We would like to proceed with your offer.\n\nBest regards,\nProcurement Team",
    "attachments": [],
    "sentAt": "2024-01-20T16:45:00Z",
    "type": "reply"
  }
}
```

### 16. Get Leverage Insights

**Endpoint:** `GET /api/deals/:dealId/insights`

**Description:** Get AI-generated leverage insights for negotiation

**curl Request:**
```bash
curl -X GET http://localhost:3000/api/deals/deal1/insights \
  -H "Content-Type: application/json"
```

**Response Body:**
```json
{
  "data": [
    {
      "id": "insight1",
      "type": "price_gap",
      "vendorId": "v3",
      "title": "📊 Price Gap for Vendor C",
      "description": "$1,300 above median ($5,800 vs $4,500). Vendor A is best price.",
      "draftMessage": "Hi Vendor C,\n\nThank you for your proposal. We noticed your pricing is $1,300 above market median. Would you be able to revise pricing to match $4,500?\n\nBest regards,\nProcurement Team",
      "evidenceLinks": [
        {
          "type": "email_snippet",
          "threadId": "thread3",
          "messageId": "msg5"
        }
      ],
      "suggestedAction": "Request price match"
    },
    {
      "id": "insight2",
      "type": "term_gap",
      "vendorId": "v1",
      "title": "⚡ Vendor B Speed Advantage",
      "description": "3-day delivery vs Vendor A's 5 days. Worth ~$700 premium if time critical.",
      "draftMessage": "Hi Vendor A,\n\nWe've received an alternative proposal with 3-day delivery. Could you match this timeline?\n\nBest regards,\nProcurement Team",
      "suggestedAction": "Request faster delivery"
    }
  ]
}
```

---

## Analytics APIs

### 17. Get Analytics Dashboard

**Endpoint:** `GET /api/analytics`

**Description:** Retrieve procurement analytics and metrics

**curl Request:**
```bash
curl -X GET http://localhost:3000/api/analytics \
  -H "Content-Type: application/json"
```

**Response Body:**
```json
{
  "data": {
    "totalSavings": 127500,
    "avgNegotiationTime": 4.2,
    "dealsCompleted": 18,
    "vendorsEngaged": 42,
    "successRate": 89,
    "avgDiscount": 15.3,
    "recentDeals": [
      {
        "id": "deal5",
        "title": "Office Supplies Q4",
        "savings": 12500,
        "completedAt": "2024-01-15T10:00:00Z"
      },
      {
        "id": "deal6",
        "title": "IT Equipment",
        "savings": 28000,
        "completedAt": "2024-01-12T10:00:00Z"
      }
    ],
    "topVendors": [
      {
        "vendorId": "v1",
        "name": "Vendor A",
        "deals": 8,
        "totalSavings": 45000,
        "avgSavingsPercent": 18
      },
      {
        "vendorId": "v2",
        "name": "Vendor B",
        "deals": 5,
        "totalSavings": 32000,
        "avgSavingsPercent": 15
      }
    ],
    "savingsByCategory": [
      {
        "category": "Office Equipment",
        "savings": 45000,
        "deals": 8
      },
      {
        "category": "IT Hardware",
        "savings": 38000,
        "deals": 5
      },
      {
        "category": "Cloud Services",
        "savings": 24500,
        "deals": 3
      },
      {
        "category": "Consulting",
        "savings": 20000,
        "deals": 2
      }
    ]
  }
}
```

---

## Additional Notes

### Authentication Headers
All requests should include authentication headers (when auth is implemented):
```bash
-H "Authorization: Bearer <token>"
```

### Error Response Format
All API errors should follow this format:
```json
{
  "error": {
    "code": "INVALID_REQUEST",
    "message": "Deal not found",
    "details": {}
  }
}
```

### Pagination
For list endpoints that return many items, use pagination parameters:
```bash
?page=1&limit=20
```

Response will include pagination metadata:
```json
{
  "data": [...],
  "pagination": {
    "page": 1,
    "limit": 20,
    "total": 150,
    "totalPages": 8
  }
}
```

### Date Formats
All dates should be in ISO 8601 format: `2024-01-20T14:30:00Z`

### Currency
All monetary amounts should be in the smallest currency unit (cents for USD) or include explicit decimal handling.

---

## Summary Statistics

- **Total Endpoints:** 17
- **GET Endpoints:** 12
- **POST Endpoints:** 5
- **PUT/PATCH Endpoints:** 0 (none needed yet for current frontend)
- **DELETE Endpoints:** 0 (none needed yet for current frontend)

---

## Implementation Priority

**Phase 1 (Critical):**
1. GET /api/deals (DealsListPage)
2. GET /api/deals/:dealId (DealWorkspace)
3. GET /api/deals/:dealId/threads (Chat functionality)
4. GET /api/deals/:dealId/benchmarks (Negotiation insights)
5. GET /api/vendors (VendorDatabase)

**Phase 2 (Important):**
6. POST /api/deals (Deal creation)
7. POST /api/deals/:dealId/threads/:threadId/messages (Messaging)
8. GET /api/deals/:dealId/comparison (Comparison table)
9. GET /api/deals/:dealId/insights (AI insights)
10. GET /api/sourcing (Sourcing list)

**Phase 3 (Nice to have):**
11. POST /api/sourcing (Sourcing creation)
12. GET /api/analytics (Analytics dashboard)
13. POST /api/vendors (Vendor creation)
14. GET /api/vendors/matches (Vendor matching)
15. GET /api/vendors/:vendorId (Vendor details)

---

**Generated:** 2024-01-20
**Frontend Version:** 1.0
**Base URL:** http://localhost:3000/api
