from fastapi import APIRouter, HTTPException
from typing import List, Dict, Any
from app.database import get_database
from app.schemas.thread import MessageCreate, ThreadListItem
from app.utils.vendor_extraction import extract_vendor_info, update_deal_benchmarks, extract_full_comparison_info, update_deal_full_comparison, invalidate_deal_insights
from app.services.negotiation import get_negotiation_service, NegotiationService
from datetime import datetime
from bson import ObjectId
import uuid

router = APIRouter()


async def _create_and_send_initial_message(
    db: Any,
    deal_id: str,
    deal_title: str,
    vendor_id: str,
    vendor: Dict[str, Any],
    message_body: str,
    negotiation_service: NegotiationService,
    from_email: str = "procurement@company.com"
) -> Dict[str, Any]:
    """
    Creates a thread, external conversation, and sends initial message to a vendor.

    Args:
        db: Database instance
        deal_id: The deal ID
        deal_title: Title of the deal for conversation creation
        vendor_id: The vendor ID
        vendor: Vendor document from database
        message_body: The message content to send
        negotiation_service: The negotiation service instance
        from_email: Email address of the sender

    Returns:
        Dict with:
        - thread_id: The created thread ID
        - thread: The complete thread object
        - error: Error message if any step failed (optional)
    """
    try:
        now = datetime.utcnow().isoformat()

        # Get external vendor ID
        external_vendor_id = vendor.get("external_vendor_id")
        if not external_vendor_id:
            external_vendor_id = str(vendor.get("_id", vendor_id))

        # Get vendor name and email
        vendor_name = vendor.get("name", f"Vendor {vendor_id[:6]}")
        vendor_email = "vendor@example.com"
        if vendor and vendor.get("contacts"):
            vendor_email = vendor["contacts"][0].get("email", vendor_email)

        # Create thread
        thread_dict = {
            "dealId": deal_id,
            "vendorId": vendor_id,
            "externalVendorId": external_vendor_id,
            "externalConversationId": None,  # Will be set after conversation creation
            "status": "created",
            "messages": [],
            "lastActivityAt": now,
            "unreads": 0
        }

        result = await db.threads.insert_one(thread_dict)
        thread_id = str(result.inserted_id)

        # Create external conversation
        conversation_response = await negotiation_service.create_conversation(
            vendor_id=external_vendor_id,
            title=deal_title
        )
        external_conversation_id = conversation_response.get("id")

        # Update thread with conversation ID
        await db.threads.update_one(
            {"_id": ObjectId(thread_id)},
            {"$set": {"externalConversationId": str(external_conversation_id)}}
        )

        # Create outgoing message
        message_id = f"msg{uuid.uuid4().hex[:6]}"
        outgoing_message = {
            "id": message_id,
            "threadId": thread_id,
            "from": from_email,
            "to": vendor_email,
            "subject": f"RFQ: {deal_title}",
            "body": message_body,
            "attachments": [],
            "sentAt": now,
            "type": "outreach"
        }

        # Add outgoing message to thread
        await db.threads.update_one(
            {"_id": ObjectId(thread_id)},
            {
                "$push": {"messages": outgoing_message},
                "$set": {
                    "lastActivityAt": now,
                    "status": "waiting"
                }
            }
        )

        # Send message to external API and get AI response
        ai_response = await negotiation_service.send_message(
            conversation_id=str(external_conversation_id),
            content=message_body
        )

        # Create incoming message from AI vendor response
        response_message_id = f"msg{uuid.uuid4().hex[:6]}"
        response_now = datetime.utcnow().isoformat()

        incoming_message = {
            "id": response_message_id,
            "threadId": thread_id,
            "from": vendor_email,
            "to": from_email,
            "subject": f"RE: RFQ: {deal_title}",
            "body": ai_response.get("content", ""),
            "attachments": [],
            "sentAt": response_now,
            "type": "incoming"
        }

        # Add incoming message to thread
        await db.threads.update_one(
            {"_id": ObjectId(thread_id)},
            {
                "$push": {"messages": incoming_message},
                "$set": {
                    "lastActivityAt": response_now,
                    "status": "replied",
                    "unreads": 1
                }
            }
        )

        # Extract vendor information from AI response and update deal benchmarks
        try:
            extracted_info = extract_vendor_info(incoming_message["body"])
            if extracted_info:
                await update_deal_benchmarks(db, deal_id, vendor_id, extracted_info)

                # Extract full comparison info and update deal comparison table
                full_comparison_info = extract_full_comparison_info(incoming_message["body"])
                if full_comparison_info:
                    await update_deal_full_comparison(db, deal_id, vendor_id, vendor_name, full_comparison_info)

                # Invalidate cached insights so they're regenerated on next request
                await invalidate_deal_insights(db, deal_id)
        except Exception as e:
            print(f"Error extracting vendor info: {str(e)}")

        # Fetch the updated thread to return
        thread = await db.threads.find_one({"_id": ObjectId(thread_id)})

        return {
            "thread_id": thread_id,
            "thread": thread,
            "error": None
        }

    except Exception as e:
        error_msg = str(e)
        print(f"Error creating conversation for vendor {vendor_id}: {error_msg}")
        return {
            "thread_id": None,
            "thread": None,
            "error": error_msg
        }


@router.get("/{deal_id}/threads")
async def get_threads(deal_id: str):
    """Get all threads for a deal"""
    db = get_database()
    threads = []

    async for thread in db.threads.find({"dealId": deal_id}):
        # Convert 'from' field in messages to use 'from' key properly
        messages = []
        for msg in thread.get("messages", []):
            messages.append({
                "id": msg.get("id"),
                "threadId": msg.get("threadId"),
                "from": msg.get("from") or msg.get("from_email"),
                "to": msg.get("to"),
                "subject": msg.get("subject"),
                "body": msg.get("body"),
                "attachments": msg.get("attachments", []),
                "sentAt": msg.get("sentAt"),
                "type": msg.get("type")
            })

        threads.append({
            "id": str(thread["_id"]),
            "dealId": thread.get("dealId"),
            "vendorId": thread.get("vendorId"),
            "externalConversationId": thread.get("externalConversationId"),
            "status": thread.get("status", "sent"),
            "lastActivityAt": thread.get("lastActivityAt", datetime.utcnow().isoformat()),
            "unreads": thread.get("unreads", 0),
            "messages": messages
        })

    return {"data": threads}


@router.post("/{deal_id}/threads/{thread_id}/messages")
async def send_message(deal_id: str, thread_id: str, message: MessageCreate):
    """
    Send a message in a thread.

    This endpoint integrates with the external negotiation API:
    1. If no external conversation exists, creates one first
    2. Sends the message to the external API and gets AI vendor response
    3. Saves both outgoing and incoming messages to the local database
    """
    db = get_database()

    if not ObjectId.is_valid(thread_id):
        raise HTTPException(status_code=400, detail="Invalid thread ID")

    thread = await db.threads.find_one({"_id": ObjectId(thread_id)})

    if not thread:
        raise HTTPException(status_code=404, detail="Thread not found")

    now = datetime.utcnow().isoformat()
    message_id = f"msg{uuid.uuid4().hex[:6]}"

    # Get vendor info for the conversation
    vendor_id = thread.get("vendorId")
    vendor = await db.vendors.find_one({"_id": ObjectId(vendor_id)}) if ObjectId.is_valid(vendor_id) else None
    vendor_email = "vendor@example.com"
    if vendor and vendor.get("contacts"):
        vendor_email = vendor["contacts"][0].get("email", vendor_email)

    # Create outgoing message
    outgoing_message = {
        "id": message_id,
        "threadId": thread_id,
        "from": message.from_email,
        "to": message.to or vendor_email,
        "subject": message.subject,
        "body": message.body,
        "attachments": [att.dict() for att in message.attachments],
        "sentAt": now,
        "type": message.type or "outgoing"
    }

    # Add outgoing message to thread
    await db.threads.update_one(
        {"_id": ObjectId(thread_id)},
        {
            "$push": {"messages": outgoing_message},
            "$set": {
                "lastActivityAt": now,
                "status": "waiting"
            }
        }
    )

    # Get negotiation service
    negotiation_service = await get_negotiation_service()

    try:
        # Check if thread has an external conversation ID
        external_conversation_id = thread.get("externalConversationId")

        if not external_conversation_id:
            # Create new conversation with external API
            # Use vendor's external_vendor_id if available, otherwise fall back to thread's externalVendorId
            external_vendor_id = thread.get("externalVendorId")
            if not external_vendor_id and vendor:
                external_vendor_id = vendor.get("external_vendor_id")
            if not external_vendor_id:
                external_vendor_id = vendor_id  # Last resort: use local vendor ID

            # Get deal info for conversation title
            deal = await db.deals.find_one({"_id": ObjectId(deal_id)}) if ObjectId.is_valid(deal_id) else None
            deal_title = deal.get("title", "Price Negotiation") if deal else "Price Negotiation"

            conversation_response = await negotiation_service.create_conversation(
                vendor_id=external_vendor_id,
                title=deal_title
            )
            external_conversation_id = conversation_response.get("id")

            # Save conversation ID to thread
            await db.threads.update_one(
                {"_id": ObjectId(thread_id)},
                {"$set": {"externalConversationId": str(external_conversation_id)}}
            )

        # Send message to external API and get AI response
        ai_response = await negotiation_service.send_message(
            conversation_id=str(external_conversation_id),
            content=message.body
        )

        # Create incoming message from AI vendor response
        response_message_id = f"msg{uuid.uuid4().hex[:6]}"
        response_now = datetime.utcnow().isoformat()

        incoming_message = {
            "id": response_message_id,
            "threadId": thread_id,
            "from": vendor_email,
            "to": message.from_email,
            "subject": f"RE: {message.subject}",
            "body": ai_response.get("content", ""),
            "attachments": [],
            "sentAt": response_now,
            "type": "incoming"
        }

        # Add incoming message to thread
        await db.threads.update_one(
            {"_id": ObjectId(thread_id)},
            {
                "$push": {"messages": incoming_message},
                "$set": {
                    "lastActivityAt": response_now,
                    "status": "replied",
                    "unreads": thread.get("unreads", 0) + 1
                }
            }
        )

        # Extract vendor information from AI response and update deal benchmarks
        try:
            extracted_info = extract_vendor_info(incoming_message["body"])
            print(f"DEBUG threads.py: extracted_info={extracted_info}")
            if extracted_info:
                await update_deal_benchmarks(db, deal_id, vendor_id, extracted_info)

                # Extract full comparison info and update deal comparison table
                full_comparison_info = extract_full_comparison_info(incoming_message["body"])
                if full_comparison_info:
                    vendor = await db.vendors.find_one({"_id": ObjectId(vendor_id)}) if ObjectId.is_valid(vendor_id) else None
                    vendor_name = vendor.get("name", f"Vendor {vendor_id[:6]}") if vendor else f"Vendor {vendor_id[:6]}"
                    await update_deal_full_comparison(db, deal_id, vendor_id, vendor_name, full_comparison_info)

                # Invalidate cached insights so they're regenerated on next request
                await invalidate_deal_insights(db, deal_id)
        except Exception as e:
            print(f"Error extracting vendor info: {str(e)}")

        # Return both messages
        return {
            "data": {
                "outgoing": outgoing_message,
                "incoming": incoming_message
            }
        }

    except Exception as e:
        # If external API fails, still keep the outgoing message but mark as error
        print(f"External API error: {str(e)}")

        # Update thread status to indicate error
        await db.threads.update_one(
            {"_id": ObjectId(thread_id)},
            {"$set": {"status": "error", "lastError": str(e)}}
        )

        # Return the outgoing message with error info
        return {
            "data": {
                "outgoing": outgoing_message,
                "error": str(e)
            }
        }


@router.post("/{deal_id}/threads")
async def create_thread(deal_id: str, vendor_id: str, external_vendor_id: str = None):
    """
    Create a new thread for a deal.

    Args:
        deal_id: The deal ID
        vendor_id: The local vendor ID (MongoDB ObjectId)
        external_vendor_id: Optional external vendor ID for the negotiation API
    """
    db = get_database()

    now = datetime.utcnow().isoformat()

    thread_dict = {
        "dealId": deal_id,
        "vendorId": vendor_id,
        "externalVendorId": external_vendor_id,  # Store external vendor ID for API calls
        "externalConversationId": None,  # Will be set when first message is sent
        "status": "created",
        "messages": [],
        "lastActivityAt": now,
        "unreads": 0
    }

    result = await db.threads.insert_one(thread_dict)

    return {
        "data": {
            "id": str(result.inserted_id),
            "dealId": deal_id,
            "vendorId": vendor_id,
            "externalVendorId": external_vendor_id,
            "externalConversationId": None,
            "status": "created",
            "messages": [],
            "lastActivityAt": now,
            "unreads": 0
        }
    }


@router.post("/{deal_id}/threads/{thread_id}/start-negotiation")
async def start_negotiation(deal_id: str, thread_id: str, initial_message: str = None):
    """
    Start negotiation with a vendor by sending the first message.

    This creates an external conversation and sends the initial outreach message.
    """
    db = get_database()

    if not ObjectId.is_valid(thread_id):
        raise HTTPException(status_code=400, detail="Invalid thread ID")

    thread = await db.threads.find_one({"_id": ObjectId(thread_id)})
    if not thread:
        raise HTTPException(status_code=404, detail="Thread not found")

    # Get vendor info
    vendor_id = thread.get("vendorId")
    vendor = await db.vendors.find_one({"_id": ObjectId(vendor_id)}) if ObjectId.is_valid(vendor_id) else None

    if not vendor:
        raise HTTPException(status_code=404, detail="Vendor not found")

    vendor_name = vendor.get("name", "Vendor")
    vendor_email = vendor["contacts"][0].get("email", "vendor@example.com") if vendor.get("contacts") else "vendor@example.com"

    # Get deal info
    deal = await db.deals.find_one({"_id": ObjectId(deal_id)}) if ObjectId.is_valid(deal_id) else None
    deal_title = deal.get("title", "Quote Request") if deal else "Quote Request"
    deal_description = deal.get("description", "") if deal else ""

    # Default initial message if not provided
    if not initial_message:
        initial_message = f"""Hello {vendor_name},

We are reaching out regarding {deal_title}.

{deal_description}

We would like to request a quote for your products/services. Please provide:
1. Pricing details
2. Delivery timeline
3. Warranty terms
4. Payment terms

We look forward to your response.

Best regards,
Procurement Team"""

    # Create message request
    from app.schemas.thread import MessageCreate, Attachment

    message = MessageCreate(
        from_email="procurement@company.com",
        to=vendor_email,
        subject=f"RFQ: {deal_title}",
        body=initial_message,
        type="outreach",
        attachments=[]
    )

    # Use the send_message endpoint logic
    return await send_message(deal_id, thread_id, message)
