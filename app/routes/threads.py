from fastapi import APIRouter, HTTPException
from typing import List
from app.database import get_database
from app.schemas.thread import MessageCreate, ThreadListItem
from app.utils.vendor_extraction import extract_vendor_info, update_vendor_offer
from datetime import datetime
from bson import ObjectId
import uuid

router = APIRouter()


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
            "status": thread.get("status", "sent"),
            "lastActivityAt": thread.get("lastActivityAt", datetime.utcnow().isoformat()),
            "unreads": thread.get("unreads", 0),
            "messages": messages
        })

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

    now = datetime.utcnow().isoformat()
    message_id = f"msg{uuid.uuid4().hex[:6]}"

    message_dict = {
        "id": message_id,
        "threadId": thread_id,
        "from": message.from_email,
        "to": message.to,
        "subject": message.subject,
        "body": message.body,
        "attachments": [att.dict() for att in message.attachments],
        "sentAt": now,
        "type": message.type
    }

    # Add message to thread
    await db.threads.update_one(
        {"_id": ObjectId(thread_id)},
        {
            "$push": {"messages": message_dict},
            "$set": {
                "lastActivityAt": now,
                "status": "replied"
            }
        }
    )

    # Extract vendor information from message if it's from a vendor (incoming message)
    if message.type == "incoming":
        try:
            vendor_id = thread.get("vendorId")
            extracted_info = extract_vendor_info(message.body)
            if extracted_info:  # Only update if extraction found something
                await update_vendor_offer(db, vendor_id, deal_id, extracted_info, message.body)
        except Exception as e:
            # Log error but don't fail the message send
            print(f"Error extracting vendor info: {str(e)}")

    return {"data": message_dict}


@router.post("/{deal_id}/threads")
async def create_thread(deal_id: str, vendor_id: str):
    """Create a new thread for a deal"""
    db = get_database()

    now = datetime.utcnow().isoformat()

    thread_dict = {
        "dealId": deal_id,
        "vendorId": vendor_id,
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
            "status": "created",
            "messages": [],
            "lastActivityAt": now,
            "unreads": 0
        }
    }
