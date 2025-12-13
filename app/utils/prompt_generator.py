from typing import Dict, Any, Optional


def generate_vendor_email_prompt(
    deal_name: str,
    description: Optional[str],
    categories: list[str],
    budget: Optional[Dict[str, Any]],
    deadline: Optional[str],
    vendor_name: Optional[str] = None,
    contact_name: Optional[str] = None
) -> str:
    """
    Generate a professional email prompt for vendor outreach.

    This creates an email requesting quotes/proposals from vendors
    based on the deal information.
    """

    # Build budget string if available
    budget_str = ""
    if budget:
        min_budget = budget.get("min", "")
        max_budget = budget.get("max", "")
        currency = budget.get("currency", "USD")
        if min_budget and max_budget:
            budget_str = f"Our budget range is {currency} {min_budget} - {max_budget}."
        elif max_budget:
            budget_str = f"Our budget is up to {currency} {max_budget}."

    # Build categories string
    categories_str = ", ".join(categories) if categories else "general supplies"

    # Build deadline string
    deadline_str = ""
    if deadline:
        deadline_str = f"We would appreciate receiving your proposal by {deadline}."

    # Build greeting
    greeting = f"Dear {contact_name}," if contact_name else "Dear Sales Team,"

    # Build vendor reference
    vendor_ref = f"at {vendor_name}" if vendor_name else ""

    email_prompt = f"""{greeting}

I hope this message finds you well. We are reaching out to request a quotation for our procurement needs.

**Purchase Request: {deal_name}**

{f'**Description:** {description}' if description else ''}

**Categories:** {categories_str}

{budget_str}

We are looking for competitive pricing along with the following information in your proposal:
- Unit pricing and any volume discounts available
- Delivery timeline and shipping terms
- Warranty and support information
- Payment terms
- Minimum order quantities (if applicable)

{deadline_str}

Please feel free to reach out if you have any questions or need additional information to prepare your proposal.

Thank you for your time, and we look forward to hearing from you.

Best regards,
Procurement Team"""

    return email_prompt


def generate_vendor_email_prompts_for_deal(
    deal_data: Dict[str, Any],
    vendors: list[Dict[str, Any]]
) -> list[Dict[str, Any]]:
    """
    Generate email prompts for all vendors associated with a deal.

    Returns a list of dicts with vendor_id and the generated prompt.
    """
    prompts = []

    for vendor in vendors:
        vendor_name = vendor.get("name")
        contacts = vendor.get("contacts", [])
        contact_name = contacts[0].get("name") if contacts else None

        prompt = generate_vendor_email_prompt(
            deal_name=deal_data.get("title", ""),
            description=deal_data.get("description"),
            categories=deal_data.get("selectedCategories", []),
            budget=deal_data.get("budget"),
            deadline=deal_data.get("deadline"),
            vendor_name=vendor_name,
            contact_name=contact_name
        )

        prompts.append({
            "vendor_id": str(vendor.get("_id", vendor.get("id", ""))),
            "vendor_name": vendor_name,
            "prompt": prompt
        })

    return prompts
