from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from contextlib import asynccontextmanager
import logging

from app.routes import deals, vendors, sourcing, threads, analytics
from app.database import connect_to_mongo, close_mongo_connection
from app.config import settings
from app.utils.exceptions import APIException, api_exception_handler, http_exception_handler

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s"
)
logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    # Startup
    await connect_to_mongo()
    yield
    # Shutdown
    await close_mongo_connection()


app = FastAPI(
    title="askMeo Backend API",
    description="Procurement negotiation platform backend",
    version="1.0.0",
    lifespan=lifespan
)

# CORS Configuration - Allow all origins for development
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
    expose_headers=["*"],
)


# Health Check Endpoints
@app.get("/")
async def root():
    return {"message": "askMeo Backend API", "status": "running"}


@app.get("/health")
async def health_check():
    return {"status": "healthy"}


# Exception Handlers
app.add_exception_handler(APIException, api_exception_handler)
app.add_exception_handler(HTTPException, http_exception_handler)

# Include Routers
app.include_router(deals.router, prefix="/api/deals", tags=["Deals"])
app.include_router(vendors.router, prefix="/api/vendors", tags=["Vendors"])
app.include_router(sourcing.router, prefix="/api/sourcing", tags=["Sourcing"])
app.include_router(threads.router, prefix="/api/deals", tags=["Threads"])
app.include_router(analytics.router, prefix="/api/analytics", tags=["Analytics"])
