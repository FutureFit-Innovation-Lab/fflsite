from decimal import Decimal, InvalidOperation

from django import template

register = template.Library()


def format_naira(value):
    try:
        return f'\u20a6{Decimal(value):,.2f}'
    except (InvalidOperation, TypeError, ValueError):
        return value


@register.filter
def naira(value):
    """Format a number as Naira, e.g. 200000 -> ₦200,000.00"""
    return format_naira(value)
