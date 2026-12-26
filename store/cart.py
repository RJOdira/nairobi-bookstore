from decimal import Decimal
from .models import Book

CART_SESSION_KEY = "cart"


class Cart:
    def __init__(self, request):
        self.session = request.session
        self.cart = self.session.get(CART_SESSION_KEY, {})

    def add(self, book, quantity=1):
        key = str(book.id)
        new_qty = min(self.cart.get(key, 0) + quantity, book.stock)
        if new_qty > 0:
            self.cart[key] = new_qty
            self.save()

    def set(self, book, quantity):
        key = str(book.id)
        qty = min(quantity, book.stock)
        if qty <= 0:
            self.cart.pop(key, None)
        else:
            self.cart[key] = qty
        self.save()

    def remove(self, book_id):
        self.cart.pop(str(book_id), None)
        self.save()

    def clear(self):
        self.cart = {}
        self.save()

    def save(self):
        self.session[CART_SESSION_KEY] = self.cart
        self.session.modified = True

    def items(self):
        books = Book.objects.filter(id__in=self.cart.keys(), is_available=True)
        return [
            {"book": b, "quantity": self.cart[str(b.id)],
             "line_total": b.price * self.cart[str(b.id)]}
            for b in books
        ]

    @property
    def subtotal(self):
        return sum((i["line_total"] for i in self.items()), Decimal("0"))

    def __len__(self):
        return sum(self.cart.values())