from typing import List, Dict, Any


def generate_price_insights(comparison_data: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    """Generate AI-style price insights from comparison data"""
    insights = []

    if not comparison_data:
        return insights

    # Find price statistics
    prices = []
    for item in comparison_data:
        if "currentVersion" in item and "price" in item["currentVersion"]:
            prices.append({
                "vendorId": item["vendorId"],
                "vendorName": item["vendorName"],
                "amount": item["currentVersion"]["price"]["amount"]
            })

    if len(prices) < 2:
        return insights

    prices.sort(key=lambda x: x["amount"])
    min_price = prices[0]
    max_price = prices[-1]
    median_price = prices[len(prices) // 2]["amount"]

    # Generate insight for expensive vendors
    for vendor in prices:
        if vendor["amount"] > median_price:
            gap = vendor["amount"] - median_price
            insights.append({
                "id": f"insight_{vendor['vendorId']}",
                "type": "price_gap",
                "vendorId": vendor["vendorId"],
                "title": f"Price Gap for {vendor['vendorName']}",
                "description": f"${gap:,.0f} above median (${vendor['amount']:,.0f} vs ${median_price:,.0f}). {min_price['vendorName']} is best price.",
                "draftMessage": f"Hi {vendor['vendorName']},\n\nThank you for your proposal. We noticed your pricing is ${gap:,.0f} above market median. Would you be able to revise pricing to match ${median_price:,.0f}?\n\nBest regards,\nProcurement Team",
                "suggestedAction": "Request price match"
            })

    return insights
