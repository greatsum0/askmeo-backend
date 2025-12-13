#!/usr/bin/env python3
"""
Test script for vendor information extraction feature.
Run this to verify the extraction works with your Anthropic API key.
"""

import asyncio
from app.utils.vendor_extraction import extract_vendor_info
from app.config import settings

# Sample vendor messages for testing
SAMPLE_MESSAGES = [
    """
    Hello,

    Thank you for your inquiry. We are pleased to provide our quote for 1000 units:

    - Unit Price: $45.50 per unit
    - Minimum Order: 500 units
    - Delivery Timeline: 10-15 business days from order confirmation
    - Warranty: 24-month limited warranty
    - Payment Terms: Net 30 days from invoice
    - Lead Time: 2-3 weeks for custom configurations
    - Quality Certifications: ISO 9001:2015, ISO 14001:2015

    Our support team is available 24/7 for any questions.

    Best regards,
    Vendor A Sales Team
    """,

    """
    Hi,

    Revised quote based on your feedback:

    We can now offer:
    - $42.75 per unit (10% volume discount)
    - Express delivery: 5 business days for orders over 1000 units
    - Extended warranty: 3 years with maintenance plan
    - Net 45 payment terms available for qualified buyers
    - Premium support package included at no extra cost

    Let us know if this works better for your timeline.

    Thanks,
    Vendor B
    """,

    """
    Thank you for considering us.

    Our standard offering:
    Unit Price: $38 per unit
    MOQ: 2000 units
    Delivery: 20 days standard
    Warranty: 1 year
    Payment: Net 60 COD available

    We also offer bulk discounts starting at 5000 units.
    """
]


async def test_extraction():
    """Test the vendor extraction on sample messages."""
    print("=" * 60)
    print("Vendor Information Extraction Test")
    print("=" * 60)
    print(f"\nAPI Key configured: {bool(settings.ANTHROPIC_API_KEY)}")

    for i, message in enumerate(SAMPLE_MESSAGES, 1):
        print(f"\n{'─' * 60}")
        print(f"Test Message {i}:")
        print(f"{'─' * 60}")
        print(message[:200] + "..." if len(message) > 200 else message)

        print(f"\nExtracting information...")
        extracted = extract_vendor_info(message)

        print("\nExtracted Information:")
        print("─" * 60)
        if extracted:
            for key, value in extracted.items():
                print(f"  • {key}: {value}")
        else:
            print("  (No information extracted)")


if __name__ == "__main__":
    asyncio.run(test_extraction())
    print("\n" + "=" * 60)
    print("Test completed!")
    print("=" * 60)
