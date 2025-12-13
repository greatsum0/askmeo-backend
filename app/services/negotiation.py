"""
External Negotiation API Service

Integrates with the external vendor negotiation bot API for AI-powered conversations.
"""

import httpx
from typing import Optional, Dict, Any
import os

# External API configuration
API_BASE = "https://negbot-backend-ajdxh9axb0ddb0e9.westeurope-01.azurewebsites.net/api"
TEAM_ID = 905208  # Team ID must be an integer


class NegotiationService:
    """Service for interacting with the external negotiation bot API."""

    def __init__(self):
        self.api_base = API_BASE
        self.team_id = TEAM_ID
        self.client = httpx.AsyncClient(timeout=60.0)

    async def create_conversation(self, vendor_id: str, title: str = "Price Negotiation") -> Dict[str, Any]:
        """
        Create a new conversation with a vendor.

        Args:
            vendor_id: The ID of the vendor to negotiate with
            title: Title for the conversation

        Returns:
            Conversation data including the conversation_id
        """
        print(f"DEBUG negotiation.py: create_conversation called with vendor_id={vendor_id} (type={type(vendor_id)})")
        payload = {
            "vendor_id": int(vendor_id) if vendor_id.isdigit() else vendor_id,
            "title": title
        }
        print(f"DEBUG negotiation.py: sending payload={payload}")
        response = await self.client.post(
            f"{self.api_base}/conversations/",
            params={"team_id": self.team_id},
            json=payload
        )
        print(f"DEBUG negotiation.py: response status={response.status_code}")
        if response.status_code != 200:
            print(f"DEBUG negotiation.py: response body={response.text}")
        response.raise_for_status()
        return response.json()

    async def send_message(
        self,
        conversation_id: str,
        content: str,
        files: Optional[list] = None
    ) -> Dict[str, Any]:
        """
        Send a message to an existing conversation and get AI vendor response.

        Args:
            conversation_id: The conversation ID from create_conversation
            content: The message content to send
            files: Optional list of files to attach

        Returns:
            AI vendor response data
        """
        # Use multipart/form-data for file support
        data = {"content": content}

        if files:
            # Handle file uploads
            files_dict = {}
            for i, file_path in enumerate(files):
                with open(file_path, "rb") as f:
                    files_dict[f"files[{i}]"] = f.read()
            response = await self.client.post(
                f"{self.api_base}/messages/{conversation_id}",
                data=data,
                files=files_dict
            )
        else:
            response = await self.client.post(
                f"{self.api_base}/messages/{conversation_id}",
                data=data
            )

        response.raise_for_status()
        return response.json()

    async def get_conversation(self, conversation_id: str) -> Dict[str, Any]:
        """
        Get conversation details.

        Args:
            conversation_id: The conversation ID

        Returns:
            Conversation data
        """
        response = await self.client.get(
            f"{self.api_base}/conversations/{conversation_id}",
            params={"team_id": self.team_id}
        )
        response.raise_for_status()
        return response.json()

    async def close(self):
        """Close the HTTP client."""
        await self.client.aclose()


# Singleton instance
negotiation_service = NegotiationService()


async def get_negotiation_service() -> NegotiationService:
    """Get the negotiation service instance."""
    return negotiation_service
