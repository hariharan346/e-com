from django import template
from decimal import Decimal

register = template.Library()

@register.filter
def inr_currency(value):
    """
    Format value as Indian Rupees with proper comma separation
    Usage: {{ price|inr_currency }}
    """
    try:
        # Convert to float/decimal
        amount = float(value) if value else 0
        
        # Convert to integer to remove decimals
        amount_int = int(amount)
        
        # Convert to string for manipulation
        amount_str = str(amount_int)
        
        if len(amount_str) <= 3:
            return f"₹{amount_str}"
        
        # Indian numbering system: last 3 digits, then groups of 2
        last_three = amount_str[-3:]
        remaining = amount_str[:-3]
        
        if len(remaining) <= 2:
            return f"₹{remaining},{last_three}"
        
        # Add commas every 2 digits for remaining part (right to left)
        formatted = ""
        for i, digit in enumerate(reversed(remaining)):
            if i > 0 and i % 2 == 0:
                formatted = "," + formatted
            formatted = digit + formatted
        
        return f"₹{formatted},{last_three}"
        
    except (ValueError, TypeError):
        return f"₹0"

@register.filter
def inr_currency_short(value):
    """
    Format value as Indian Rupees with L/Cr abbreviations
    Usage: {{ price|inr_currency_short }}
    """
    try:
        # Convert to float/decimal
        amount = float(value) if value else 0
        
        # Format with Indian number system (lakhs/crores)
        if amount >= 10000000:  # 1 crore and above
            crores = amount / 10000000
            return f"₹{crores:,.2f} Cr"
        elif amount >= 100000:  # 1 lakh and above
            lakhs = amount / 100000
            return f"₹{lakhs:,.2f} L"
        else:
            # Regular formatting with commas
            return f"₹{amount:,.0f}"
    except (ValueError, TypeError):
        return f"₹0"

@register.filter
def usd_to_inr(value, rate=84.0):
    """
    Convert USD to INR and format
    Usage: {{ usd_price|usd_to_inr:84.5 }}
    """
    try:
        usd_amount = float(value) if value else 0
        inr_amount = usd_amount * rate
        return inr_currency(inr_amount)
    except (ValueError, TypeError):
        return f"₹0"

@register.filter
def format_indian_currency(value):
    """
    Format currency in Indian numbering system (same as inr_currency)
    """
    return inr_currency(value)