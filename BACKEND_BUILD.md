# askMeo Backend - Build Guide

This guide provides a complete implementation plan for building the askMeo backend using FastAPI, MongoDB, and Docker Compose based on the API_SPECIFICATION.md.

---

## Table of Contents
1. [Technology Stack](#technology-stack)
2. [Project Structure](#project-structure)
3. [Setup Instructions](#setup-instructions)
4. [Docker Configuration](#docker-configuration)
5. [Database Models](#database-models)
6. [API Routes Implementation](#api-routes-implementation)
7. [Environment Configuration](#environment-configuration)
8. [Running the Application](#running-the-application)

---

## Technology Stack

- **Python 3.11+**
- **FastAPI** - Modern web framework
- **MongoDB** - NoSQL database
- **Motor** - Async MongoDB driver
- **Pydantic** - Data validation
- **Docker & Docker Compose** - Containerization
- **Uvicorn** - ASGI server

---

## Project Structure

```
backend/
├── app/
│   ├── __init__.py
│   ├── main.py                    # FastAPI app entry point
│   ├── config.py                  # Configuration settings
│   ├── database.py                # MongoDB connection
│   ├── models/
│   │   ├── __init__.py
│   │   ├── deal.py               # Deal models
│   │   ├── vendor.py             # Vendor models
│   │   ├── sourcing.py           # Sourcing project models
│   │   ├── thread.py             # Thread and message models
│   │   └── analytics.py          # Analytics models
│   ├── routes/
│   │   ├── __init__.py
│   │   ├── deals.py              # Deal endpoints
│   │   ├── vendors.py            # Vendor endpoints
│   │   ├── sourcing.py           # Sourcing endpoints
│   │   ├── threads.py            # Thread/message endpoints
│   │   └── analytics.py          # Analytics endpoints
│   ├── schemas/
│   │   ├── __init__.py
│   │   ├── deal.py               # Deal Pydantic schemas
│   │   ├── vendor.py             # Vendor Pydantic schemas
│   │   ├── sourcing.py           # Sourcing Pydantic schemas
│   │   ├── thread.py             # Thread Pydantic schemas
│   │   └── analytics.py          # Analytics Pydantic schemas
│   └── utils/
│       ├── __init__.py
│       ├── matching.py           # Vendor matching algorithm
│       └── insights.py           # AI insights generation
├── tests/
│   ├── __init__.py
│   ├── test_deals.py
│   ├── test_vendors.py
│   └── test_sourcing.py
├── docker-compose.yml
├── Dockerfile
├── requirements.txt
├── .env.example
└── README.md
```

---

## Setup Instructions

### Step 1: Create Project Directory

```bash
mkdir backend
cd backend
```

### Step 2: Create requirements.txt

```txt
fastapi==0.109.0
uvicorn[standard]==0.27.0
motor==3.3.2
pydantic==2.5.3
pydantic-settings==2.1.0
python-dotenv==1.0.0
pymongo==4.6.1
python-multipart==0.0.6
```

### Step 3: Create .env.example

```env
# MongoDB Configuration
MONGODB_URL=mongodb://mongodb:27017
MONGODB_DB_NAME=askmeo

# API Configuration
API_HOST=0.0.0.0
API_PORT=3000
API_RELOAD=true

# CORS Configuration
CORS_ORIGINS=["http://localhost:5173", "http://localhost:3000"]
```

---

## Docker Configuration

### docker-compose.yml

```yaml
version: '3.8'

services:
  mongodb:
    image: mongo:7.0
    container_name: askmeo-mongodb
    ports:
      - "27017:27017"
    volumes:
      - mongodb_data:/data/db
    environment:
      - MONGO_INITDB_DATABASE=askmeo
    networks:
      - askmeo-network

  backend:
    build: .
    container_name: askmeo-backend
    ports:
      - "3000:3000"
    volumes:
      - .:/app
    environment:
      - MONGODB_URL=mongodb://mongodb:27017
      - MONGODB_DB_NAME=askmeo
    depends_on:
      - mongodb
    networks:
      - askmeo-network
    command: uvicorn app.main:app --host 0.0.0.0 --port 3000 --reload

volumes:
  mongodb_data:

networks:
  askmeo-network:
    driver: bridge
```

### Dockerfile

```dockerfile
FROM python:3.11-slim

WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY . .

EXPOSE 3000

CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "3000"]
```

---

## Database Models

### app/models/deal.py

```python
from pydantic import BaseModel, Field
from typing import Optional, List
from datetime import datetime
from bson import ObjectId

class PyObjectId(ObjectId):
    @classmethod
    def __get_validators__(cls):
        yield cls.validate

    @classmethod
    def validate(cls, v):
        if not ObjectId.is_valid(v):
            raise ValueError("Invalid objectid")
        return ObjectId(v)

    @classmethod
    def __get_pydantic_json_schema__(cls, field_schema):
        field_schema.update(type="string")

class DealPriorities(BaseModel):
    deliveryUrgency: str = Field(default="medium")
    priceSensitivity: str = Field(default="medium")
    serviceLevel: str = Field(default="standard")
    riskTolerance: str = Field(default="medium")

class CompletionRule(BaseModel):
    type: str = Field(default="minimum_quotes")
    minimumQuotes: Optional[int] = None
    deadline: Optional[str] = None
    metAt: Optional[str] = None

class Deal(BaseModel):
    id: Optional[PyObjectId] = Field(alias="_id", default=None)
    title: str
    purchaseRequestId: Optional[str] = None
    status: str = Field(default="setup")
    shortlistedVendors: List[str] = []
    priorities: DealPriorities = DealPriorities()
    completionRule: CompletionRule = CompletionRule()
    deadline: Optional[str] = None
    createdAt: str = Field(default_factory=lambda: datetime.utcnow().isoformat())
    updatedAt: str = Field(default_factory=lambda: datetime.utcnow().isoformat())
    selectedVendorId: Optional[str] = None

    class Config:
        populate_by_name = True
        arbitrary_types_allowed = True
        json_encoders = {ObjectId: str}
```

### app/models/vendor.py

```python
from pydantic import BaseModel, Field
from typing import Optional, List
from datetime import datetime

class VendorContact(BaseModel):
    id: str
    name: Optional[str] = None
    email: str
    title: Optional[str] = None
    phone: Optional[str] = None

class VendorCriteria(BaseModel):
    location: Optional[List[str]] = None
    companySize: Optional[str] = None
    certifications: Optional[List[str]] = None
    sustainability: Optional[bool] = None
    paymentTerms: Optional[List[str]] = None

class Vendor(BaseModel):
    id: Optional[str] = Field(alias="_id", default=None)
    name: str
    website: Optional[str] = None
    category: str
    region: Optional[str] = None
    tags: Optional[List[str]] = []
    contacts: List[VendorContact] = []
    criteria: Optional[VendorCriteria] = VendorCriteria()
    notes: Optional[str] = None
    createdAt: str = Field(default_factory=lambda: datetime.utcnow().isoformat())
    updatedAt: str = Field(default_factory=lambda: datetime.utcnow().isoformat())

    class Config:
        populate_by_name = True
```

### app/models/sourcing.py

```python
from pydantic import BaseModel, Field
from typing import Optional, List, Dict
from datetime import datetime

class Budget(BaseModel):
    min: int
    max: int
    currency: str

class VendorCriteria(BaseModel):
    location: Optional[str] = None
    companySize: Optional[str] = None

class PurchaseRequest(BaseModel):
    id: str
    useCase: str
    budget: Budget
    priorities: List[str]
    vendorCriteria: VendorCriteria

class SourcingProject(BaseModel):
    id: Optional[str] = Field(alias="_id", default=None)
    title: str
    category: str
    status: str = Field(default="active")
    vendorsContacted: int = Field(default=0)
    usableQuotes: int = Field(default=0)
    createdAt: str = Field(default_factory=lambda: datetime.utcnow().isoformat())
    purchaseRequest: Optional[PurchaseRequest] = None

    class Config:
        populate_by_name = True
```

### app/models/thread.py

```python
from pydantic import BaseModel, Field
from typing import Optional, List
from datetime import datetime

class Attachment(BaseModel):
    id: str
    filename: str
    contentType: str
    size: int
    url: str
    type: str

class Message(BaseModel):
    id: str
    threadId: str
    from_: str = Field(alias="from")
    to: str
    subject: str
    body: str
    attachments: List[Attachment] = []
    sentAt: str = Field(default_factory=lambda: datetime.utcnow().isoformat())
    type: str

    class Config:
        populate_by_name = True

class Thread(BaseModel):
    id: Optional[str] = Field(alias="_id", default=None)
    dealId: str
    vendorId: str
    status: str = Field(default="sent")
    messages: List[Message] = []
    lastActivityAt: str = Field(default_factory=lambda: datetime.utcnow().isoformat())
    unreads: int = Field(default=0)

    class Config:
        populate_by_name = True
```

---

## API Routes Implementation

### app/main.py

```python
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from app.routes import deals, vendors, sourcing, threads, analytics
from app.database import connect_to_mongo, close_mongo_connection
from app.config import settings

app = FastAPI(
    title="askMeo Backend API",
    description="Procurement negotiation platform backend",
    version="1.0.0"
)

# CORS Configuration
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Startup/Shutdown Events
@app.on_event("startup")
async def startup_db_client():
    await connect_to_mongo()

@app.on_event("shutdown")
async def shutdown_db_client():
    await close_mongo_connection()

# Health Check
@app.get("/")
async def root():
    return {"message": "askMeo Backend API", "status": "running"}

@app.get("/health")
async def health_check():
    return {"status": "healthy"}

# Include Routers
app.include_router(deals.router, prefix="/api/deals", tags=["Deals"])
app.include_router(vendors.router, prefix="/api/vendors", tags=["Vendors"])
app.include_router(sourcing.router, prefix="/api/sourcing", tags=["Sourcing"])
app.include_router(threads.router, prefix="/api/deals", tags=["Threads"])
app.include_router(analytics.router, prefix="/api/analytics", tags=["Analytics"])
```

### app/config.py

```python
from pydantic_settings import BaseSettings
from typing import List

class Settings(BaseSettings):
    MONGODB_URL: str = "mongodb://mongodb:27017"
    MONGODB_DB_NAME: str = "askmeo"
    API_HOST: str = "0.0.0.0"
    API_PORT: int = 3000
    CORS_ORIGINS: List[str] = ["http://localhost:5173", "http://localhost:3000"]

    class Config:
        env_file = ".env"

settings = Settings()
```

### app/database.py

```python
from motor.motor_asyncio import AsyncIOMotorClient
from app.config import settings

class Database:
    client: AsyncIOMotorClient = None

db = Database()

async def connect_to_mongo():
    db.client = AsyncIOMotorClient(settings.MONGODB_URL)
    print(f"Connected to MongoDB at {settings.MONGODB_URL}")

async def close_mongo_connection():
    db.client.close()
    print("Closed MongoDB connection")

def get_database():
    return db.client[settings.MONGODB_DB_NAME]
```

### app/routes/deals.py

```python
from fastapi import APIRouter, HTTPException
from typing import List
from app.database import get_database
from app.schemas.deal import DealCreate, DealResponse, DealListResponse, BenchmarkResponse, ComparisonResponse, CollectionStatusResponse
from datetime import datetime, timedelta
from bson import ObjectId

router = APIRouter()

@router.get("", response_model=List[DealListResponse])
async def get_deals():
    """Get all deals"""
    db = get_database()
    deals = []

    async for deal in db.deals.find():
        deals.append({
            "id": str(deal["_id"]),
            "title": deal.get("title"),
            "stage": deal.get("status", "setup"),
            "deadline": deal.get("deadline"),
            "vendorCount": len(deal.get("shortlistedVendors", [])),
            "bestPrice": deal.get("bestPrice", 0),
            "currency": "USD"
        })

    return deals

@router.get("/{deal_id}", response_model=DealResponse)
async def get_deal(deal_id: str):
    """Get single deal details"""
    db = get_database()

    if not ObjectId.is_valid(deal_id):
        raise HTTPException(status_code=400, detail="Invalid deal ID")

    deal = await db.deals.find_one({"_id": ObjectId(deal_id)})

    if not deal:
        raise HTTPException(status_code=404, detail="Deal not found")

    deal["id"] = str(deal.pop("_id"))
    return {"data": deal}

@router.post("", response_model=DealResponse)
async def create_deal(deal: DealCreate):
    """Create new deal"""
    db = get_database()

    deal_dict = deal.dict()
    deal_dict["createdAt"] = datetime.utcnow().isoformat()
    deal_dict["updatedAt"] = datetime.utcnow().isoformat()
    deal_dict["status"] = "setup"

    result = await db.deals.insert_one(deal_dict)
    created_deal = await db.deals.find_one({"_id": result.inserted_id})

    created_deal["id"] = str(created_deal.pop("_id"))
    return {"data": created_deal}

@router.get("/{deal_id}/benchmarks", response_model=BenchmarkResponse)
async def get_deal_benchmarks(deal_id: str):
    """Get market benchmarks for a deal"""
    db = get_database()

    if not ObjectId.is_valid(deal_id):
        raise HTTPException(status_code=400, detail="Invalid deal ID")

    # TODO: Calculate real benchmarks from offers
    # Mock data for now
    benchmarks = {
        "minPrice": {"vendor": "Vendor A", "amount": 4500, "currency": "USD"},
        "medianPrice": {"amount": 5200, "currency": "USD"},
        "maxPrice": {"vendor": "Vendor C", "amount": 6000, "currency": "USD"},
        "bestDelivery": {"vendor": "Vendor B", "days": 3},
        "bestWarranty": {"vendor": "Vendor A", "terms": "2 years"},
        "bestService": {"vendor": "Vendor B", "description": "Full management"}
    }

    return {"data": benchmarks}

@router.get("/{deal_id}/collection-status", response_model=CollectionStatusResponse)
async def get_collection_status(deal_id: str):
    """Get quote collection progress"""
    db = get_database()

    if not ObjectId.is_valid(deal_id):
        raise HTTPException(status_code=400, detail="Invalid deal ID")

    deal = await db.deals.find_one({"_id": ObjectId(deal_id)})
    if not deal:
        raise HTTPException(status_code=404, detail="Deal not found")

    # Count threads with messages
    threads_count = await db.threads.count_documents({"dealId": deal_id})
    replied_count = await db.threads.count_documents({"dealId": deal_id, "status": "replied"})

    status = {
        "dealId": deal_id,
        "received": replied_count,
        "total": len(deal.get("shortlistedVendors", [])),
        "rule": deal.get("completionRule", {}).get("type", "minimum_quotes"),
        "minimumQuotes": deal.get("completionRule", {}).get("minimumQuotes", 3),
        "deadline": (datetime.utcnow() + timedelta(days=3)).isoformat(),
        "met": replied_count >= deal.get("completionRule", {}).get("minimumQuotes", 3)
    }

    return {"data": status}

@router.get("/{deal_id}/comparison")
async def get_comparison(deal_id: str):
    """Get vendor comparison table"""
    db = get_database()

    if not ObjectId.is_valid(deal_id):
        raise HTTPException(status_code=400, detail="Invalid deal ID")

    # TODO: Build comparison from actual offers
    # Mock data for now
    comparison = [
        {
            "vendorId": "v1",
            "vendorName": "Vendor A",
            "currentVersion": {
                "price": {"amount": 4500, "currency": "USD"},
                "deliveryTime": "5 days",
                "warranty": "2 years",
                "paymentTerms": "Net 30",
                "version": 1
            },
            "evidenceLinks": {
                "price": [{"type": "email_snippet", "threadId": "thread1"}]
            }
        }
    ]

    return {"data": comparison}

@router.get("/{deal_id}/insights")
async def get_insights(deal_id: str):
    """Get AI-generated leverage insights"""
    db = get_database()

    if not ObjectId.is_valid(deal_id):
        raise HTTPException(status_code=400, detail="Invalid deal ID")

    # TODO: Generate real AI insights
    insights = [
        {
            "id": "insight1",
            "type": "price_gap",
            "vendorId": "v3",
            "title": "📊 Price Gap for Vendor C",
            "description": "$1,300 above median ($5,800 vs $4,500). Vendor A is best price.",
            "draftMessage": "Hi Vendor C,\n\nThank you for your proposal...",
            "suggestedAction": "Request price match"
        }
    ]

    return {"data": insights}
```

### app/routes/vendors.py

```python
from fastapi import APIRouter, HTTPException, Query
from typing import List, Optional
from app.database import get_database
from app.schemas.vendor import VendorCreate, VendorResponse, VendorListResponse
from app.utils.matching import calculate_match_percentage
from datetime import datetime
from bson import ObjectId

router = APIRouter()

@router.get("", response_model=VendorListResponse)
async def get_vendors():
    """Get all vendors"""
    db = get_database()
    vendors = []

    async for vendor in db.vendors.find():
        vendor["id"] = str(vendor.pop("_id"))
        vendors.append(vendor)

    return {"data": vendors}

@router.get("/{vendor_id}", response_model=VendorResponse)
async def get_vendor(vendor_id: str):
    """Get single vendor"""
    db = get_database()

    if not ObjectId.is_valid(vendor_id):
        raise HTTPException(status_code=400, detail="Invalid vendor ID")

    vendor = await db.vendors.find_one({"_id": ObjectId(vendor_id)})

    if not vendor:
        raise HTTPException(status_code=404, detail="Vendor not found")

    vendor["id"] = str(vendor.pop("_id"))
    return {"data": vendor}

@router.post("", response_model=VendorResponse)
async def create_vendor(vendor: VendorCreate):
    """Create new vendor"""
    db = get_database()

    vendor_dict = vendor.dict()
    vendor_dict["createdAt"] = datetime.utcnow().isoformat()
    vendor_dict["updatedAt"] = datetime.utcnow().isoformat()

    result = await db.vendors.insert_one(vendor_dict)
    created_vendor = await db.vendors.find_one({"_id": result.inserted_id})

    created_vendor["id"] = str(created_vendor.pop("_id"))
    return {"data": created_vendor}

@router.get("/matches")
async def get_vendor_matches(
    categories: Optional[List[str]] = Query(None),
    budget: Optional[int] = Query(None)
):
    """Get vendors with match percentage"""
    db = get_database()
    vendors = []

    query = {}
    if categories:
        query["category"] = {"$in": categories}

    async for vendor in db.vendors.find(query):
        match_percentage = calculate_match_percentage(vendor, categories, budget)
        vendors.append({
            "id": str(vendor["_id"]),
            "name": vendor["name"],
            "category": vendor.get("category"),
            "matchPercentage": match_percentage
        })

    # Sort by match percentage
    vendors.sort(key=lambda x: x["matchPercentage"], reverse=True)

    return {"data": vendors}
```

### app/routes/sourcing.py

```python
from fastapi import APIRouter, HTTPException
from typing import List
from app.database import get_database
from app.schemas.sourcing import SourcingCreate, SourcingResponse
from datetime import datetime
from bson import ObjectId

router = APIRouter()

@router.get("", response_model=List[SourcingResponse])
async def get_sourcing_projects():
    """Get all sourcing projects"""
    db = get_database()
    projects = []

    async for project in db.sourcing.find():
        project["id"] = str(project.pop("_id"))
        projects.append(project)

    return projects

@router.get("/{project_id}", response_model=SourcingResponse)
async def get_sourcing_project(project_id: str):
    """Get single sourcing project"""
    db = get_database()

    if not ObjectId.is_valid(project_id):
        raise HTTPException(status_code=400, detail="Invalid project ID")

    project = await db.sourcing.find_one({"_id": ObjectId(project_id)})

    if not project:
        raise HTTPException(status_code=404, detail="Project not found")

    project["id"] = str(project.pop("_id"))
    return {"data": project}

@router.post("", response_model=SourcingResponse)
async def create_sourcing_project(project: SourcingCreate):
    """Create new sourcing project"""
    db = get_database()

    project_dict = project.dict()
    project_dict["createdAt"] = datetime.utcnow().isoformat()
    project_dict["status"] = "active"
    project_dict["vendorsContacted"] = 0
    project_dict["usableQuotes"] = 0

    result = await db.sourcing.insert_one(project_dict)
    created_project = await db.sourcing.find_one({"_id": result.inserted_id})

    created_project["id"] = str(created_project.pop("_id"))
    return {"data": created_project}
```

### app/routes/threads.py

```python
from fastapi import APIRouter, HTTPException
from typing import List
from app.database import get_database
from app.schemas.thread import MessageCreate, ThreadResponse
from datetime import datetime
from bson import ObjectId

router = APIRouter()

@router.get("/{deal_id}/threads", response_model=List[ThreadResponse])
async def get_threads(deal_id: str):
    """Get all threads for a deal"""
    db = get_database()
    threads = []

    async for thread in db.threads.find({"dealId": deal_id}):
        thread["id"] = str(thread.pop("_id"))
        threads.append(thread)

    return {"data": threads}

@router.post("/{deal_id}/threads/{thread_id}/messages")
async def send_message(deal_id: str, thread_id: str, message: MessageCreate):
    """Send a message in a thread"""
    db = get_database()

    if not ObjectId.is_valid(thread_id):
        raise HTTPException(status_code=400, detail="Invalid thread ID")

    thread = await db.threads.find_one({"_id": ObjectId(thread_id)})

    if not thread:
        raise HTTPException(status_code=404, detail="Thread not found")

    message_dict = message.dict()
    message_dict["id"] = str(ObjectId())
    message_dict["threadId"] = thread_id
    message_dict["sentAt"] = datetime.utcnow().isoformat()

    # Add message to thread
    await db.threads.update_one(
        {"_id": ObjectId(thread_id)},
        {
            "$push": {"messages": message_dict},
            "$set": {
                "lastActivityAt": datetime.utcnow().isoformat(),
                "status": "replied"
            }
        }
    )

    return {"data": message_dict}
```

### app/routes/analytics.py

```python
from fastapi import APIRouter
from app.database import get_database
from app.schemas.analytics import AnalyticsResponse

router = APIRouter()

@router.get("", response_model=AnalyticsResponse)
async def get_analytics():
    """Get analytics dashboard data"""
    db = get_database()

    # TODO: Calculate real analytics from database
    # Mock data for now
    analytics = {
        "totalSavings": 127500,
        "avgNegotiationTime": 4.2,
        "dealsCompleted": 18,
        "vendorsEngaged": 42,
        "successRate": 89,
        "avgDiscount": 15.3,
        "recentDeals": [],
        "topVendors": [],
        "savingsByCategory": []
    }

    return {"data": analytics}
```

### app/utils/matching.py

```python
def calculate_match_percentage(vendor: dict, categories: list, budget: int) -> int:
    """Calculate vendor match percentage based on criteria"""
    score = 0
    total_factors = 0

    # Category match (40% weight)
    if categories and vendor.get("category") in categories:
        score += 40
    total_factors += 40

    # Budget compatibility (30% weight)
    if budget:
        # TODO: Add logic based on vendor's typical pricing
        score += 30
    total_factors += 30

    # Other factors (30% weight)
    # TODO: Add more sophisticated matching logic
    score += 30
    total_factors += 30

    return int((score / total_factors) * 100) if total_factors > 0 else 0
```

---

## Environment Configuration

Create a `.env` file:

```bash
cp .env.example .env
```

Edit `.env` with your configuration:

```env
MONGODB_URL=mongodb://mongodb:27017
MONGODB_DB_NAME=askmeo
API_HOST=0.0.0.0
API_PORT=3000
CORS_ORIGINS=["http://localhost:5173"]
```

---

## Running the Application

### Option 1: Using Docker Compose (Recommended)

```bash
# Build and start all services
docker-compose up --build

# Or run in detached mode
docker-compose up -d

# View logs
docker-compose logs -f backend

# Stop services
docker-compose down

# Stop and remove volumes
docker-compose down -v
```

The API will be available at: `http://localhost:3000`

API documentation (Swagger): `http://localhost:3000/docs`

### Option 2: Local Development

```bash
# Install dependencies
pip install -r requirements.txt

# Start MongoDB locally
mongod --dbpath ./data

# Run the application
uvicorn app.main:app --host 0.0.0.0 --port 3000 --reload
```

---

## Testing the API

### Using curl

```bash
# Health check
curl http://localhost:3000/health

# Get all deals
curl http://localhost:3000/api/deals

# Create a vendor
curl -X POST http://localhost:3000/api/vendors \
  -H "Content-Type: application/json" \
  -d '{
    "name": "Test Vendor",
    "category": "Office Equipment",
    "region": "US",
    "contacts": [{"id": "c1", "email": "test@vendor.com"}]
  }'
```

### Using Swagger UI

Navigate to `http://localhost:3000/docs` for interactive API documentation.

---

## Database Collections

The MongoDB database will have the following collections:

1. **deals** - Negotiation deals
2. **vendors** - Vendor database
3. **sourcing** - Sourcing projects
4. **threads** - Communication threads
5. **messages** - Individual messages (embedded in threads)

---

## Implementation Phases

### Phase 1: Core Setup (Day 1)
- ✅ Docker Compose configuration
- ✅ FastAPI app structure
- ✅ MongoDB connection
- ✅ Basic models and schemas
- ✅ Health check endpoints

### Phase 2: Essential APIs (Day 2-3)
- ✅ Deal CRUD operations
- ✅ Vendor CRUD operations
- ✅ Thread and message endpoints
- ✅ Basic benchmarks calculation

### Phase 3: Advanced Features (Day 4-5)
- Vendor matching algorithm
- AI insights generation
- Analytics calculations
- Comparison table building

### Phase 4: Testing & Optimization (Day 6-7)
- Unit tests
- Integration tests
- Performance optimization
- Error handling improvements

---

## Security Considerations

### TODO: Implement Authentication

```python
from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials

security = HTTPBearer()

async def verify_token(credentials: HTTPAuthorizationCredentials = Depends(security)):
    # TODO: Implement JWT verification
    if not credentials:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid authentication credentials"
        )
    return credentials
```

### Add to protected routes:

```python
@router.get("", dependencies=[Depends(verify_token)])
async def protected_route():
    # Route implementation
    pass
```

---

## Monitoring & Logging

### Add logging configuration in `app/main.py`:

```python
import logging

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s"
)

logger = logging.getLogger(__name__)
```

---

## Next Steps

1. **Data Seeding**: Create seed data script to populate initial vendors and deals
2. **Authentication**: Implement JWT-based authentication
3. **Email Integration**: Connect email service for thread/message management
4. **AI Integration**: Connect to LLM for insights generation
5. **File Upload**: Implement attachment handling for quotes/documents
6. **Webhooks**: Add webhook support for external integrations
7. **Rate Limiting**: Add API rate limiting
8. **Caching**: Implement Redis caching for frequently accessed data

---

## Troubleshooting

### MongoDB Connection Issues

```bash
# Check MongoDB is running
docker-compose ps

# View MongoDB logs
docker-compose logs mongodb

# Connect to MongoDB shell
docker-compose exec mongodb mongosh
```

### Backend Issues

```bash
# View backend logs
docker-compose logs backend

# Restart backend
docker-compose restart backend

# Rebuild if code changes
docker-compose up --build backend
```

---

## Resources

- [FastAPI Documentation](https://fastapi.tiangolo.com/)
- [Motor (Async MongoDB) Documentation](https://motor.readthedocs.io/)
- [MongoDB Python Documentation](https://www.mongodb.com/docs/drivers/python/)
- [Pydantic Documentation](https://docs.pydantic.dev/)
- [Docker Compose Documentation](https://docs.docker.com/compose/)

---

**Last Updated:** 2024-01-20
**Version:** 1.0.0
