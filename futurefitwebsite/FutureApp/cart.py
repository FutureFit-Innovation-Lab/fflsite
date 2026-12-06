"""Session-based shopping cart. The session stores only {product_id: quantity};
names and prices are always read fresh from the database."""
from decimal import Decimal

from .models import Store
from .templatetags.store_extras import format_naira

SESSION_KEY = 'cart'
MAX_QUANTITY = 99


def parse_quantity(value, default=1):
    try:
        return int(value)
    except (TypeError, ValueError):
        return default


class Cart:
    def __init__(self, request):
        self.session = request.session
        raw = self.session.get(SESSION_KEY) or {}
        data = {}
        if isinstance(raw, dict):
            for key, value in raw.items():
                # Older versions stored {'name':..., 'price':..., 'quantity':...}
                qty = value.get('quantity', 0) if isinstance(value, dict) else value
                qty = parse_quantity(qty, 0)
                if qty > 0:
                    data[str(key)] = min(qty, MAX_QUANTITY)
        self.data = data

    def save(self):
        self.session[SESSION_KEY] = self.data
        self.session.modified = True

    def add(self, product, quantity=1):
        key = str(product.pk)
        self.data[key] = max(1, min(self.data.get(key, 0) + quantity, MAX_QUANTITY))
        self.save()

    def set(self, product_id, quantity):
        key = str(product_id)
        if quantity <= 0:
            self.data.pop(key, None)
        else:
            self.data[key] = min(quantity, MAX_QUANTITY)
        self.save()

    def remove(self, product_id):
        self.set(product_id, 0)

    def clear(self):
        self.data = {}
        self.save()

    def lines(self):
        """[(product, quantity, line_total)], skipping products that were deleted."""
        products = Store.objects.filter(pk__in=self.data.keys())
        by_id = {str(p.pk): p for p in products}
        result = []
        for key, qty in self.data.items():
            product = by_id.get(key)
            if product:
                result.append((product, qty, product.price * qty))
        return result

    @property
    def count(self):
        return sum(qty for _, qty, _ in self.lines())

    @property
    def total(self):
        return sum((line for _, _, line in self.lines()), Decimal('0'))

    def as_dict(self):
        lines = self.lines()
        total = sum((line for _, _, line in lines), Decimal('0'))
        return {
            'count': sum(qty for _, qty, _ in lines),
            'total': str(total),
            'total_display': format_naira(total),
            'items': [
                {
                    'id': p.pk,
                    'name': p.name,
                    'url': p.get_absolute_url(),
                    'image': p.image.url if p.image else '',
                    'price_display': format_naira(p.price),
                    'quantity': qty,
                    'line_total_display': format_naira(line),
                }
                for p, qty, line in lines
            ],
        }
