# askMeo API - Frontend Integration Guide

This document provides all the information needed for frontend developers to integrate with the askMeo backend API.

**Base URL:** `http://localhost:3000/api`

---

## Table of Contents
1. [Getting Started](#getting-started)
2. [Authentication](#authentication)
3. [Response Format](#response-format)
4. [Error Handling](#error-handling)
5. [New Feature: Vendor Offers Extraction](#new-feature-vendor-offers-extraction)
6. [API Endpoints](#api-endpoints)
   - [Deals](#deals)
   - [Vendors](#vendors)
   - [Sourcing Projects](#sourcing-projects)
   - [Threads & Messages](#threads--messages)
   - [Analytics](#analytics)
7. [TypeScript Types](#typescript-types)
8. [Example Usage](#example-usage)

---

## Getting Started

### Base Configuration

```typescript
const API_BASE_URL = 'http://localhost:3000/api';

const apiClient = {
  get: async (endpoint: string) => {
    const response = await fetch(`${API_BASE_URL}${endpoint}`, {
      headers: { 'Content-Type': 'application/json' }
    });
    return response.json();
  },
  post: async (endpoint: string, data: any) => {
    const response = await fetch(`${API_BASE_URL}${endpoint}`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(data)
    });
    return response.json();
  }
};
```

---

## Authentication

Currently, the API does not require authentication. When authentication is implemented, include the token in headers:

```typescript
headers: {
  'Content-Type': 'application/json',
  'Authorization': 'Bearer <token>'
}
```

---

## Response Format

### Success Response
All successful responses wrap data in a `data` field:

```json
{
  "data": { ... }
}
```

For list endpoints:
```json
{
  "data": [ ... ]
}
```

### Pagination (when applicable)
```json
{
  "data": [ ... ],
  "pagination": {
    "page": 1,
    "limit": 20,
    "total": 150,
    "totalPages": 8
  }
}
```

---

## Error Handling

All errors follow this format:

```json
{
  "error": {
    "code": "ERROR_CODE",
    "message": "Human readable message",
    "details": {}
  }
}
```

### Common Error Codes
| Code | HTTP Status | Description |
|------|-------------|-------------|
| `INVALID_REQUEST` | 400 | Invalid request parameters |
| `NOT_FOUND` | 404 | Resource not found |
| `HTTP_ERROR` | Various | General HTTP error |

### Frontend Error Handling Example

```typescript
async function apiRequest<T>(endpoint: string): Promise<T> {
  const response = await fetch(`${API_BASE_URL}${endpoint}`);
  const json = await response.json();

  if (json.error) {
    throw new Error(json.error.message);
  }

  return json.data;
}
```

---

## New Feature: Vendor Offers Extraction

### Overview

The API now includes **intelligent vendor offer extraction** that automatically analyzes incoming vendor messages and extracts key procurement terms using AI. This allows your frontend to display structured vendor offers without manual data entry.

### How It Works

1. **Automatic Extraction**: When a vendor sends a message via email/thread, the system automatically extracts key terms
2. **Structured Data**: Terms are parsed into structured fields (unit price, delivery, warranty, etc.)
3. **Offer Tracking**: System maintains both initial and current offers, plus full history
4. **Real-Time Updates**: Offer data is available immediately via API endpoints

### Key Endpoints

- `GET /api/deals/:dealId/vendor-offers` - Get all vendor offers for a deal
- `GET /api/vendors/:vendorId/offers/:dealId` - Get vendor's offers for specific deal
- `GET /api/vendors/:vendorId/offers` - Get vendor's offers across all deals

### Data Structure

```typescript
interface VendorOffer {
  vendorId: string;
  dealId: string;
  initialOffer: {
    unitPrice?: string;
    delivery?: string;
    warranty?: string;
    maintenance?: string;
    payment_terms?: string;
    min_order?: string;
    lead_time?: string;
    quality_certifications?: string;
    support?: string;
    other_terms?: string;
  };
  currentOffer: {
    // Same fields as initialOffer, updated with latest terms
  };
  offerHistory: Array<{
    timestamp: string;          // ISO 8601 date
    offer: Record<string, any>; // Terms at this point
    messageBody: string;        // Original vendor message
  }>;
}
```

### Frontend Usage Example

```typescript
// Fetch all vendor offers for a deal
const vendorOffers = await fetch(`/api/deals/${dealId}/vendor-offers`).then(r => r.json());

// Display current offers with change tracking
vendorOffers.data.forEach(offer => {
  console.log(`Vendor: ${offer.vendorId}`);
  console.log(`Current Price: ${offer.currentOffer.unitPrice}`);
  console.log(`Initial Price: ${offer.initialOffer.unitPrice}`);
  console.log(`Delivery: ${offer.currentOffer.delivery}`);
  console.log(`Change History: ${offer.offerHistory.length} updates`);
});

// Track offer evolution
const priceHistory = offer.offerHistory.map(h => ({
  date: h.timestamp,
  price: h.offer.unitPrice
}));
```

---

## API Endpoints

### Deals

#### List All Deals
```
GET /api/deals
```

**Response:**
```typescript
interface DealListItem {
  id: string;
  title: string;
  stage: 'setup' | 'collection' | 'negotiation' | 'complete';
  deadline: string | null;  // ISO 8601 date
  vendorCount: number;
  bestPrice: number;
  currency: string;
}

// Response: { data: DealListItem[] }
```

**Example:**
```typescript
const deals = await apiClient.get('/deals');
// deals.data = [{ id: "abc123", title: "Office Supplies", stage: "negotiation", ... }]
```

---

#### Get Single Deal
```
GET /api/deals/:dealId
```

**Response:**
```typescript
interface Deal {
  id: string;
  title: string;
  purchaseRequestId: string | null;
  status: string;
  shortlistedVendors: string[];  // Array of vendor IDs
  priorities: {
    deliveryUrgency: 'low' | 'medium' | 'high';
    priceSensitivity: 'low' | 'medium' | 'high';
    serviceLevel: 'basic' | 'standard' | 'premium';
    riskTolerance: 'low' | 'medium' | 'high';
  };
  completionRule: {
    type: 'minimum_quotes';
    minimumQuotes: number;
    metAt?: string;
  };
  deadline: string | null;
  createdAt: string;
  updatedAt: string;
}

// Response: { data: Deal }
```

---

#### Create Deal
```
POST /api/deals
```

**Request Body:**
```typescript
interface CreateDealRequest {
  dealName: string;
  selectedCategories: string[];
  description?: string;
  quotesNeeded: number;
  selectedVendors: string[];  // Array of vendor IDs
  comparisonCategories: string[];
  budget?: {
    min: string;
    max: string;
    currency: string;
  };
  deadline?: string;  // ISO 8601 date
}
```

**Example:**
```typescript
const newDeal = await apiClient.post('/deals', {
  dealName: "Cloud Services Procurement",
  selectedCategories: ["Cloud Services"],
  quotesNeeded: 3,
  selectedVendors: ["vendor-id-1", "vendor-id-2"],
  comparisonCategories: ["Price", "Delivery Time"],
  budget: { min: "50000", max: "200000", currency: "USD" },
  deadline: "2024-03-01"
});
```

---

#### Get Deal Benchmarks
```
GET /api/deals/:dealId/benchmarks
```

**Response:**
```typescript
interface Benchmarks {
  minPrice: { vendor: string; amount: number; currency: string };
  medianPrice: { amount: number; currency: string };
  maxPrice: { vendor: string; amount: number; currency: string };
  bestDelivery: { vendor: string; days: number };
  bestWarranty: { vendor: string; terms: string };
  bestService: { vendor: string; description: string };
}

// Response: { data: Benchmarks }
```

---

#### Get Collection Status
```
GET /api/deals/:dealId/collection-status
```

**Response:**
```typescript
interface CollectionStatus {
  dealId: string;
  received: number;
  total: number;
  rule: string;
  minimumQuotes: number;
  deadline: string;
  met: boolean;
}

// Response: { data: CollectionStatus }
```

---

#### Get Deal Comparison
```
GET /api/deals/:dealId/comparison
```

**Response:**
```typescript
interface ComparisonItem {
  vendorId: string;
  vendorName: string;
  currentVersion: {
    price: { amount: number; currency: string };
    deliveryTime: string;
    warranty: string;
    paymentTerms: string;
    version: number;
  };
  evidenceLinks: {
    [key: string]: Array<{
      type: 'email_snippet' | 'pdf_page';
      threadId?: string;
      messageId?: string;
      attachmentId?: string;
      pageNumber?: number;
    }>;
  };
}

// Response: { data: ComparisonItem[] }
```

---

#### Get Deal Insights
```
GET /api/deals/:dealId/insights
```

**Response:**
```typescript
interface Insight {
  id: string;
  type: 'price_gap' | 'term_gap';
  vendorId: string;
  title: string;
  description: string;
  draftMessage?: string;
  suggestedAction: string;
}

// Response: { data: Insight[] }
```

---

#### Get Vendor Offers for Deal
```
GET /api/deals/:dealId/vendor-offers
```

**Response:**
```typescript
interface VendorOffer {
  vendorId: string;
  dealId: string;
  initialOffer: Record<string, any>;      // First offer terms (never updated)
  currentOffer: Record<string, any>;      // Latest offer terms
  offerHistory: Array<{
    timestamp: string;
    offer: Record<string, any>;
    messageBody: string;                  // Original message text
  }>;
}

// Response: { data: VendorOffer[] }
```

**Description:**
Retrieves all vendor offers for a deal. Offers are automatically extracted from vendor messages and updated in real-time using AI analysis. Each offer contains:
- **initialOffer**: The terms from the vendor's first message (preserved for reference)
- **currentOffer**: The latest terms after any negotiations
- **offerHistory**: Complete history of all offers with timestamps

Extracted fields include: unitPrice, delivery, warranty, maintenance, payment_terms, min_order, lead_time, quality_certifications, support, and other_terms.

---

### Vendors

#### List All Vendors
```
GET /api/vendors
```

**Response:**
```typescript
interface VendorListItem {
  id: string;
  name: string;
  category: string;
  region: string | null;
  contacts: Array<{
    id: string;
    name: string | null;
    email: string;
    title?: string;
    phone?: string;
  }>;
}

// Response: { data: VendorListItem[] }
```

---

#### Get Single Vendor
```
GET /api/vendors/:vendorId
```

**Response:**
```typescript
interface Vendor {
  id: string;
  name: string;
  website: string | null;
  category: string;
  region: string | null;
  tags: string[];
  contacts: Array<{
    id: string;
    name: string | null;
    email: string;
    title?: string;
    phone?: string;
  }>;
  criteria: {
    location?: string[];
    companySize?: string;
    certifications?: string[];
    sustainability?: boolean;
    paymentTerms?: string[];
  } | null;
  notes: string | null;
  createdAt: string;
  updatedAt: string;
}

// Response: { data: Vendor }
```

---

#### Get Vendor Matches
```
GET /api/vendors/matches?categories[]=Office Equipment&budget=50000
```

**Query Parameters:**
| Parameter | Type | Description |
|-----------|------|-------------|
| `categories[]` | string[] | Filter by categories |
| `budget` | number | Budget amount for matching |

**Response:**
```typescript
interface VendorMatch {
  id: string;
  name: string;
  category: string;
  matchPercentage: number;  // 0-100
}

// Response: { data: VendorMatch[] }
```

---

#### Create Vendor
```
POST /api/vendors
```

**Request Body:**
```typescript
interface CreateVendorRequest {
  name: string;
  website?: string;
  category: string;
  region?: string;
  tags?: string[];
  contacts: Array<{
    name?: string;
    email: string;
    title?: string;
    phone?: string;
  }>;
  criteria?: {
    location?: string[];
    companySize?: string;
    certifications?: string[];
    sustainability?: boolean;
    paymentTerms?: string[];
  };
  notes?: string;
}
```

---

#### Get Vendor Offers (Specific Deal)
```
GET /api/vendors/:vendorId/offers/:dealId
```

**Response:**
```typescript
interface VendorOffer {
  vendorId: string;
  dealId: string;
  initialOffer: Record<string, any>;      // First offer terms
  currentOffer: Record<string, any>;      // Latest offer terms
  offerHistory: Array<{
    timestamp: string;
    offer: Record<string, any>;
    messageBody: string;
  }>;
}

// Response: { data: VendorOffer }
```

**Description:**
Retrieves a specific vendor's offers for a deal. Returns the initial offer, current offer, and full history of how terms have evolved during negotiations.

---

#### Get Vendor Offers (All Deals)
```
GET /api/vendors/:vendorId/offers
```

**Response:**
```typescript
// Response: { data: VendorOffer[] }
```

**Description:**
Retrieves all of a vendor's offers across all deals they're involved in. Useful for analyzing vendor patterns and negotiation history.

---

### Sourcing Projects

#### List Sourcing Projects
```
GET /api/sourcing
```

**Response:**
```typescript
interface SourcingListItem {
  id: string;
  title: string;
  category: string;
  status: 'active' | 'complete';
  vendorsContacted: number;
  usableQuotes: number;
  createdAt: string;
}

// Response: { data: SourcingListItem[] }
```

---

#### Get Single Sourcing Project
```
GET /api/sourcing/:id
```

**Response:**
```typescript
interface SourcingProject {
  id: string;
  title: string;
  category: string;
  status: string;
  vendorsContacted: number;
  usableQuotes: number;
  createdAt: string;
  purchaseRequest?: {
    id: string;
    useCase: string;
    budget: {
      min: number;
      max: number;
      currency: string;
    };
    priorities: string[];
    vendorCriteria: {
      location?: string[];
      companySize?: string;
    };
  };
}

// Response: { data: SourcingProject }
```

---

#### Create Sourcing Project
```
POST /api/sourcing
```

**Request Body:**
```typescript
interface CreateSourcingRequest {
  title: string;
  selectedCategories: string[];
  useCase: string;
  budgetMin: number;
  budgetMax: number;
  currency: string;
  priorities: string[];
  vendorCriteria?: {
    location?: string;
    companySize?: string;
  };
}
```

---

### Threads & Messages

#### Get Threads for Deal
```
GET /api/deals/:dealId/threads
```

**Response:**
```typescript
interface Message {
  id: string;
  threadId: string;
  from: string;  // Email address
  to: string;    // Email address
  subject: string;
  body: string;
  attachments: Array<{
    id: string;
    filename: string;
    contentType: string;
    size: number;
    url: string;
    type: string;
  }>;
  sentAt: string;
  type: 'outreach' | 'reply' | 'counter';
}

interface Thread {
  id: string;
  dealId: string;
  vendorId: string;
  status: 'created' | 'sent' | 'waiting' | 'replied';
  lastActivityAt: string;
  unreads: number;
  messages: Message[];
}

// Response: { data: Thread[] }
```

---

#### Send Message
```
POST /api/deals/:dealId/threads/:threadId/messages
```

**Request Body:**
```typescript
interface SendMessageRequest {
  from: string;   // Your email
  to: string;     // Recipient email
  subject: string;
  body: string;
  type: 'reply' | 'counter' | 'outreach';
}
```

**Example:**
```typescript
const message = await apiClient.post(
  `/deals/${dealId}/threads/${threadId}/messages`,
  {
    from: "procurement@company.com",
    to: "sales@vendor.com",
    subject: "RE: Quote Request",
    body: "Thank you for your proposal...",
    type: "reply"
  }
);
```

---

### Analytics

#### Get Analytics Dashboard
```
GET /api/analytics
```

**Response:**
```typescript
interface Analytics {
  totalSavings: number;
  avgNegotiationTime: number;  // Days
  dealsCompleted: number;
  vendorsEngaged: number;
  successRate: number;         // Percentage
  avgDiscount: number;         // Percentage
  recentDeals: Array<{
    id: string;
    title: string;
    savings: number;
    completedAt: string;
  }>;
  topVendors: Array<{
    vendorId: string;
    name: string;
    deals: number;
    totalSavings: number;
    avgSavingsPercent: number;
  }>;
  savingsByCategory: Array<{
    category: string;
    savings: number;
    deals: number;
  }>;
}

// Response: { data: Analytics }
```

---

## TypeScript Types

Complete TypeScript type definitions for the API:

```typescript
// api-types.ts

// Common Types
export interface ApiResponse<T> {
  data: T;
}

export interface ApiError {
  error: {
    code: string;
    message: string;
    details: Record<string, any>;
  };
}

export interface PaginationMeta {
  page: number;
  limit: number;
  total: number;
  totalPages: number;
}

// Deal Types
export interface DealListItem {
  id: string;
  title: string;
  stage: 'setup' | 'collection' | 'negotiation' | 'complete';
  deadline: string | null;
  vendorCount: number;
  bestPrice: number;
  currency: string;
}

export interface DealPriorities {
  deliveryUrgency: 'low' | 'medium' | 'high';
  priceSensitivity: 'low' | 'medium' | 'high';
  serviceLevel: 'basic' | 'standard' | 'premium';
  riskTolerance: 'low' | 'medium' | 'high';
}

export interface CompletionRule {
  type: 'minimum_quotes';
  minimumQuotes: number;
  metAt?: string;
}

export interface Deal {
  id: string;
  title: string;
  purchaseRequestId: string | null;
  status: string;
  shortlistedVendors: string[];
  priorities: DealPriorities;
  completionRule: CompletionRule;
  deadline: string | null;
  createdAt: string;
  updatedAt: string;
}

export interface CreateDealRequest {
  dealName: string;
  selectedCategories: string[];
  description?: string;
  quotesNeeded: number;
  selectedVendors: string[];
  comparisonCategories: string[];
  budget?: {
    min: string;
    max: string;
    currency: string;
  };
  deadline?: string;
}

// Vendor Types
export interface VendorContact {
  id: string;
  name: string | null;
  email: string;
  title?: string;
  phone?: string;
}

export interface VendorCriteria {
  location?: string[];
  companySize?: string;
  certifications?: string[];
  sustainability?: boolean;
  paymentTerms?: string[];
}

export interface VendorListItem {
  id: string;
  name: string;
  category: string;
  region: string | null;
  contacts: VendorContact[];
}

export interface Vendor extends VendorListItem {
  website: string | null;
  tags: string[];
  criteria: VendorCriteria | null;
  notes: string | null;
  createdAt: string;
  updatedAt: string;
}

export interface VendorMatch {
  id: string;
  name: string;
  category: string;
  matchPercentage: number;
}

export interface CreateVendorRequest {
  name: string;
  website?: string;
  category: string;
  region?: string;
  tags?: string[];
  contacts: Omit<VendorContact, 'id'>[];
  criteria?: VendorCriteria;
  notes?: string;
}

// Thread Types
export interface Attachment {
  id: string;
  filename: string;
  contentType: string;
  size: number;
  url: string;
  type: string;
}

export interface Message {
  id: string;
  threadId: string;
  from: string;
  to: string;
  subject: string;
  body: string;
  attachments: Attachment[];
  sentAt: string;
  type: 'outreach' | 'reply' | 'counter';
}

export interface Thread {
  id: string;
  dealId: string;
  vendorId: string;
  status: 'created' | 'sent' | 'waiting' | 'replied';
  lastActivityAt: string;
  unreads: number;
  messages: Message[];
}

export interface SendMessageRequest {
  from: string;
  to: string;
  subject: string;
  body: string;
  type: 'reply' | 'counter' | 'outreach';
}

// Sourcing Types
export interface SourcingListItem {
  id: string;
  title: string;
  category: string;
  status: 'active' | 'complete';
  vendorsContacted: number;
  usableQuotes: number;
  createdAt: string;
}

export interface PurchaseRequest {
  id: string;
  useCase: string;
  budget: {
    min: number;
    max: number;
    currency: string;
  };
  priorities: string[];
  vendorCriteria: {
    location?: string[];
    companySize?: string;
  };
}

export interface SourcingProject extends SourcingListItem {
  purchaseRequest?: PurchaseRequest;
}

// Analytics Types
export interface RecentDeal {
  id: string;
  title: string;
  savings: number;
  completedAt: string;
}

export interface TopVendor {
  vendorId: string;
  name: string;
  deals: number;
  totalSavings: number;
  avgSavingsPercent: number;
}

export interface CategorySavings {
  category: string;
  savings: number;
  deals: number;
}

export interface Analytics {
  totalSavings: number;
  avgNegotiationTime: number;
  dealsCompleted: number;
  vendorsEngaged: number;
  successRate: number;
  avgDiscount: number;
  recentDeals: RecentDeal[];
  topVendors: TopVendor[];
  savingsByCategory: CategorySavings[];
}

// Benchmark Types
export interface Benchmarks {
  minPrice: { vendor: string; amount: number; currency: string };
  medianPrice: { amount: number; currency: string };
  maxPrice: { vendor: string; amount: number; currency: string };
  bestDelivery: { vendor: string; days: number };
  bestWarranty: { vendor: string; terms: string };
  bestService: { vendor: string; description: string };
}

// Collection Status
export interface CollectionStatus {
  dealId: string;
  received: number;
  total: number;
  rule: string;
  minimumQuotes: number;
  deadline: string;
  met: boolean;
}

// Comparison Types
export interface ComparisonItem {
  vendorId: string;
  vendorName: string;
  currentVersion: {
    price: { amount: number; currency: string };
    deliveryTime: string;
    warranty: string;
    paymentTerms: string;
    version: number;
  };
  evidenceLinks: Record<string, Array<{
    type: 'email_snippet' | 'pdf_page';
    threadId?: string;
    messageId?: string;
    attachmentId?: string;
    pageNumber?: number;
  }>>;
}

// Insight Types
export interface Insight {
  id: string;
  type: 'price_gap' | 'term_gap';
  vendorId: string;
  title: string;
  description: string;
  draftMessage?: string;
  suggestedAction: string;
}
```

---

## Example Usage

### React Hook Example

```typescript
// hooks/useDeals.ts
import { useState, useEffect } from 'react';
import { Deal, DealListItem, ApiResponse } from './api-types';

const API_BASE = 'http://localhost:3000/api';

export function useDeals() {
  const [deals, setDeals] = useState<DealListItem[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    fetchDeals();
  }, []);

  const fetchDeals = async () => {
    try {
      setLoading(true);
      const response = await fetch(`${API_BASE}/deals`);
      const json: ApiResponse<DealListItem[]> = await response.json();
      setDeals(json.data);
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to fetch deals');
    } finally {
      setLoading(false);
    }
  };

  return { deals, loading, error, refetch: fetchDeals };
}

export function useDeal(dealId: string) {
  const [deal, setDeal] = useState<Deal | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    if (dealId) {
      fetchDeal();
    }
  }, [dealId]);

  const fetchDeal = async () => {
    try {
      setLoading(true);
      const response = await fetch(`${API_BASE}/deals/${dealId}`);
      const json = await response.json();

      if (json.error) {
        throw new Error(json.error.message);
      }

      setDeal(json.data);
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to fetch deal');
    } finally {
      setLoading(false);
    }
  };

  return { deal, loading, error, refetch: fetchDeal };
}
```

### API Service Example

```typescript
// services/api.ts
const API_BASE = 'http://localhost:3000/api';

class ApiService {
  private async request<T>(
    endpoint: string,
    options?: RequestInit
  ): Promise<T> {
    const response = await fetch(`${API_BASE}${endpoint}`, {
      headers: {
        'Content-Type': 'application/json',
      },
      ...options,
    });

    const json = await response.json();

    if (json.error) {
      throw new Error(json.error.message);
    }

    return json.data;
  }

  // Deals
  getDeals = () => this.request<DealListItem[]>('/deals');
  getDeal = (id: string) => this.request<Deal>(`/deals/${id}`);
  createDeal = (data: CreateDealRequest) =>
    this.request<Deal>('/deals', {
      method: 'POST',
      body: JSON.stringify(data),
    });
  getDealBenchmarks = (id: string) =>
    this.request<Benchmarks>(`/deals/${id}/benchmarks`);
  getDealComparison = (id: string) =>
    this.request<ComparisonItem[]>(`/deals/${id}/comparison`);
  getDealInsights = (id: string) =>
    this.request<Insight[]>(`/deals/${id}/insights`);
  getCollectionStatus = (id: string) =>
    this.request<CollectionStatus>(`/deals/${id}/collection-status`);

  // Vendors
  getVendors = () => this.request<VendorListItem[]>('/vendors');
  getVendor = (id: string) => this.request<Vendor>(`/vendors/${id}`);
  createVendor = (data: CreateVendorRequest) =>
    this.request<Vendor>('/vendors', {
      method: 'POST',
      body: JSON.stringify(data),
    });
  getVendorMatches = (categories: string[], budget?: number) => {
    const params = new URLSearchParams();
    categories.forEach(c => params.append('categories[]', c));
    if (budget) params.append('budget', budget.toString());
    return this.request<VendorMatch[]>(`/vendors/matches?${params}`);
  };

  // Threads
  getThreads = (dealId: string) =>
    this.request<Thread[]>(`/deals/${dealId}/threads`);
  sendMessage = (dealId: string, threadId: string, data: SendMessageRequest) =>
    this.request<Message>(`/deals/${dealId}/threads/${threadId}/messages`, {
      method: 'POST',
      body: JSON.stringify(data),
    });

  // Sourcing
  getSourcingProjects = () =>
    this.request<SourcingListItem[]>('/sourcing');
  getSourcingProject = (id: string) =>
    this.request<SourcingProject>(`/sourcing/${id}`);

  // Analytics
  getAnalytics = () => this.request<Analytics>('/analytics');
}

export const api = new ApiService();
```

---

## Endpoint Summary

| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/api/deals` | List all deals |
| GET | `/api/deals/:id` | Get deal details |
| POST | `/api/deals` | Create new deal |
| GET | `/api/deals/:id/benchmarks` | Get deal benchmarks |
| GET | `/api/deals/:id/collection-status` | Get quote collection status |
| GET | `/api/deals/:id/comparison` | Get vendor comparison |
| GET | `/api/deals/:id/insights` | Get AI insights |
| GET | `/api/deals/:id/vendor-offers` | Get all vendor offers for deal |
| GET | `/api/deals/:id/threads` | Get deal threads |
| POST | `/api/deals/:id/threads/:threadId/messages` | Send message |
| GET | `/api/vendors` | List all vendors |
| GET | `/api/vendors/:id` | Get vendor details |
| GET | `/api/vendors/matches` | Get matched vendors |
| GET | `/api/vendors/:id/offers/:dealId` | Get vendor offers for specific deal |
| GET | `/api/vendors/:id/offers` | Get all vendor offers |
| POST | `/api/vendors` | Create vendor |
| GET | `/api/sourcing` | List sourcing projects |
| GET | `/api/sourcing/:id` | Get sourcing project |
| POST | `/api/sourcing` | Create sourcing project |
| GET | `/api/analytics` | Get analytics dashboard |

---

## Health Check

```
GET /health
```

Response:
```json
{ "status": "healthy" }
```

---

## Notes

- All dates are in ISO 8601 format: `2024-01-20T14:30:00Z`
- All monetary amounts are in the specified currency (default: USD)
- IDs are MongoDB ObjectId strings (24 character hex)

---

**Last Updated:** 2024-12-13
**API Version:** 1.0.0
