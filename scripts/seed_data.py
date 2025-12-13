#!/usr/bin/env python3
"""
Seed script to populate the database with initial test data.
Run with: python -m scripts.seed_data
"""

import asyncio
from datetime import datetime, timedelta
from motor.motor_asyncio import AsyncIOMotorClient
import os
from dotenv import load_dotenv

load_dotenv()

MONGODB_URL = os.getenv("MONGODB_URL", "mongodb://localhost:27017")
MONGODB_DB_NAME = os.getenv("MONGODB_DB_NAME", "askmeo")


async def seed_vendors(db):
    """Seed vendor data"""
    vendors = [
        {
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
                "sustainability": True,
                "paymentTerms": ["Net 30", "Net 60"]
            },
            "notes": "Reliable vendor with excellent customer service",
            "createdAt": datetime.utcnow().isoformat(),
            "updatedAt": datetime.utcnow().isoformat()
        },
        {
            "name": "Vendor B",
            "website": "https://vendorb.com",
            "category": "Office Equipment",
            "region": "US West",
            "tags": ["Premium Quality", "Extended Warranty"],
            "contacts": [
                {
                    "id": "c2",
                    "name": "Jane Smith",
                    "email": "sales@vendorb.com",
                    "title": "Account Executive",
                    "phone": "+1-555-0102"
                }
            ],
            "criteria": {
                "location": ["US West Coast"],
                "companySize": "large",
                "certifications": ["ISO 9001", "ISO 14001"],
                "sustainability": True,
                "paymentTerms": ["Net 45"]
            },
            "notes": "Premium vendor with fast delivery",
            "createdAt": datetime.utcnow().isoformat(),
            "updatedAt": datetime.utcnow().isoformat()
        },
        {
            "name": "Vendor C",
            "website": "https://vendorc.com",
            "category": "IT Hardware",
            "region": "Europe",
            "tags": ["IT Solutions", "Enterprise"],
            "contacts": [
                {
                    "id": "c3",
                    "name": "Mike Johnson",
                    "email": "info@vendorc.com",
                    "title": "Sales Director",
                    "phone": "+44-555-0103"
                }
            ],
            "criteria": {
                "location": ["Europe"],
                "companySize": "enterprise",
                "certifications": ["ISO 27001", "SOC 2"],
                "sustainability": False,
                "paymentTerms": ["Net 30"]
            },
            "notes": "European IT hardware specialist",
            "createdAt": datetime.utcnow().isoformat(),
            "updatedAt": datetime.utcnow().isoformat()
        },
        {
            "name": "Vendor D",
            "website": "https://vendord.com",
            "category": "Cloud Services",
            "region": "Global",
            "tags": ["Cloud", "SaaS", "Enterprise"],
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
                "sustainability": True,
                "paymentTerms": ["Net 30", "Net 60", "Net 90"]
            },
            "notes": "Global cloud services provider",
            "createdAt": datetime.utcnow().isoformat(),
            "updatedAt": datetime.utcnow().isoformat()
        }
    ]

    await db.vendors.delete_many({})
    result = await db.vendors.insert_many(vendors)
    print(f"Inserted {len(result.inserted_ids)} vendors")
    return result.inserted_ids


async def seed_deals(db, vendor_ids):
    """Seed deal data"""
    deals = [
        {
            "title": "Office Supplies - Q1 2024",
            "purchaseRequestId": "pr1",
            "status": "negotiation",
            "shortlistedVendors": [str(vendor_ids[0]), str(vendor_ids[1]), str(vendor_ids[2])],
            "selectedCategories": ["Office Equipment"],
            "description": "Office supplies procurement for Q1",
            "priorities": {
                "deliveryUrgency": "high",
                "priceSensitivity": "medium",
                "serviceLevel": "standard",
                "riskTolerance": "low"
            },
            "completionRule": {
                "type": "minimum_quotes",
                "minimumQuotes": 3,
                "metAt": (datetime.utcnow() - timedelta(days=2)).isoformat()
            },
            "deadline": (datetime.utcnow() + timedelta(days=30)).isoformat(),
            "bestPrice": 5000,
            "createdAt": (datetime.utcnow() - timedelta(days=10)).isoformat(),
            "updatedAt": datetime.utcnow().isoformat()
        },
        {
            "title": "IT Equipment Procurement",
            "purchaseRequestId": "pr2",
            "status": "collection",
            "shortlistedVendors": [str(vendor_ids[2]), str(vendor_ids[3])],
            "selectedCategories": ["IT Hardware", "Cloud Services"],
            "description": "IT infrastructure upgrade",
            "priorities": {
                "deliveryUrgency": "medium",
                "priceSensitivity": "high",
                "serviceLevel": "premium",
                "riskTolerance": "medium"
            },
            "completionRule": {
                "type": "minimum_quotes",
                "minimumQuotes": 2
            },
            "deadline": (datetime.utcnow() + timedelta(days=45)).isoformat(),
            "bestPrice": 15000,
            "createdAt": (datetime.utcnow() - timedelta(days=5)).isoformat(),
            "updatedAt": datetime.utcnow().isoformat()
        },
        {
            "title": "Cloud Services Procurement",
            "purchaseRequestId": "pr3",
            "status": "setup",
            "shortlistedVendors": [str(vendor_ids[3])],
            "selectedCategories": ["Cloud Services"],
            "description": "Enterprise cloud infrastructure for 3-year contract",
            "priorities": {
                "deliveryUrgency": "low",
                "priceSensitivity": "high",
                "serviceLevel": "premium",
                "riskTolerance": "low"
            },
            "completionRule": {
                "type": "minimum_quotes",
                "minimumQuotes": 3
            },
            "deadline": (datetime.utcnow() + timedelta(days=60)).isoformat(),
            "budget": {
                "min": "50000",
                "max": "200000",
                "currency": "USD"
            },
            "createdAt": datetime.utcnow().isoformat(),
            "updatedAt": datetime.utcnow().isoformat()
        }
    ]

    await db.deals.delete_many({})
    result = await db.deals.insert_many(deals)
    print(f"Inserted {len(result.inserted_ids)} deals")
    return result.inserted_ids


async def seed_threads(db, deal_ids, vendor_ids):
    """Seed thread data"""
    threads = [
        {
            "dealId": str(deal_ids[0]),
            "vendorId": str(vendor_ids[0]),
            "status": "replied",
            "lastActivityAt": datetime.utcnow().isoformat(),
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
                    "sentAt": (datetime.utcnow() - timedelta(hours=4)).isoformat(),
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
                    "sentAt": datetime.utcnow().isoformat(),
                    "type": "counter"
                }
            ]
        },
        {
            "dealId": str(deal_ids[0]),
            "vendorId": str(vendor_ids[1]),
            "status": "waiting",
            "lastActivityAt": (datetime.utcnow() - timedelta(days=1)).isoformat(),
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
                    "sentAt": (datetime.utcnow() - timedelta(days=1)).isoformat(),
                    "type": "outreach"
                }
            ]
        },
        {
            "dealId": str(deal_ids[0]),
            "vendorId": str(vendor_ids[2]),
            "status": "replied",
            "lastActivityAt": (datetime.utcnow() - timedelta(hours=12)).isoformat(),
            "unreads": 1,
            "messages": [
                {
                    "id": "msg4",
                    "threadId": "thread3",
                    "from": "procurement@company.com",
                    "to": "info@vendorc.com",
                    "subject": "RFQ: Office Equipment Quote Request",
                    "body": "Hi Vendor C Team,\n\nWe're requesting a quote for office equipment.\n\nThanks,\nProcurement Team",
                    "attachments": [],
                    "sentAt": (datetime.utcnow() - timedelta(days=2)).isoformat(),
                    "type": "outreach"
                },
                {
                    "id": "msg5",
                    "threadId": "thread3",
                    "from": "info@vendorc.com",
                    "to": "procurement@company.com",
                    "subject": "RE: RFQ: Office Equipment Quote Request",
                    "body": "Hi,\n\nOur quote:\n- Unit Price: $5,800\n- Delivery: 7-10 business days\n- Warranty: 1 year\n\nBest,\nVendor C Sales",
                    "attachments": [],
                    "sentAt": (datetime.utcnow() - timedelta(hours=12)).isoformat(),
                    "type": "reply"
                }
            ]
        }
    ]

    await db.threads.delete_many({})
    result = await db.threads.insert_many(threads)
    print(f"Inserted {len(result.inserted_ids)} threads")
    return result.inserted_ids


async def seed_sourcing(db):
    """Seed sourcing projects data"""
    projects = [
        {
            "title": "Coffee Machines - Q1 2024",
            "category": "Office Equipment",
            "status": "active",
            "vendorsContacted": 8,
            "usableQuotes": 5,
            "createdAt": (datetime.utcnow() - timedelta(days=5)).isoformat(),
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
        },
        {
            "title": "IT Hardware Refresh",
            "category": "IT Hardware",
            "status": "complete",
            "vendorsContacted": 12,
            "usableQuotes": 8,
            "createdAt": (datetime.utcnow() - timedelta(days=10)).isoformat(),
            "purchaseRequest": {
                "id": "pr2",
                "useCase": "Replace aging workstations and servers",
                "budget": {
                    "min": 50000,
                    "max": 150000,
                    "currency": "USD"
                },
                "priorities": ["price", "delivery"],
                "vendorCriteria": {
                    "location": ["US"],
                    "companySize": "large"
                }
            }
        }
    ]

    await db.sourcing.delete_many({})
    result = await db.sourcing.insert_many(projects)
    print(f"Inserted {len(result.inserted_ids)} sourcing projects")
    return result.inserted_ids


async def main():
    print(f"Connecting to MongoDB at {MONGODB_URL}...")
    client = AsyncIOMotorClient(MONGODB_URL)
    db = client[MONGODB_DB_NAME]

    print(f"Seeding database: {MONGODB_DB_NAME}")
    print("-" * 40)

    # Seed data in order
    vendor_ids = await seed_vendors(db)
    deal_ids = await seed_deals(db, vendor_ids)
    await seed_threads(db, deal_ids, vendor_ids)
    await seed_sourcing(db)

    print("-" * 40)
    print("Seed data complete!")

    client.close()


if __name__ == "__main__":
    asyncio.run(main())
