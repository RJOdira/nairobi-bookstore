from django.db import models


class Book(models.Model):
    title = models.CharField(max_length=200)
    author = models.CharField(max_length=150)
    description = models.TextField(blank=True)
    price = models.DecimalField(max_digits=8, decimal_places=2, default=500)
    cover = models.ImageField(upload_to="covers/", blank=True, null=True)
    stock = models.PositiveIntegerField(default=0)
    is_available = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["title"]

    def __str__(self):
        return f"{self.title} - {self.author}"

    @property
    def in_stock(self):
        return self.is_available and self.stock > 0


class DeliveryZone(models.Model):
    name = models.CharField(max_length=100, unique=True)
    fee = models.DecimalField(max_digits=8, decimal_places=2, default=0)
    is_active = models.BooleanField(default=True)

    class Meta:
        ordering = ["fee", "name"]

    def __str__(self):
        return f"{self.name} (KES {self.fee:,.0f})"


class Order(models.Model):
    class Status(models.TextChoices):
        PENDING = "PENDING", "Pending payment"
        PAID = "PAID", "Paid"
        DISPATCHED = "DISPATCHED", "Dispatched"
        DELIVERED = "DELIVERED", "Delivered"
        CANCELLED = "CANCELLED", "Cancelled"

    class PaymentMethod(models.TextChoices):
        STK = "STK", "M-Pesa prompt (STK Push)"
        MANUAL = "MANUAL", "M-Pesa Paybill"

    order_number = models.CharField(max_length=20, unique=True, null=True, blank=True)
    customer_name = models.CharField(max_length=150)
    phone = models.CharField(max_length=15)
    delivery_zone = models.ForeignKey(DeliveryZone, on_delete=models.PROTECT)
    delivery_address = models.TextField()
    subtotal = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    delivery_fee = models.DecimalField(max_digits=8, decimal_places=2, default=0)
    total = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    payment_method = models.CharField(max_length=10, choices=PaymentMethod.choices)
    mpesa_code = models.CharField(max_length=20, blank=True)
    status = models.CharField(max_length=12, choices=Status.choices, default=Status.PENDING)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return self.order_number or f"Order {self.pk}"

    def save(self, *args, **kwargs):
        if not self.pk:
            self.delivery_fee = self.delivery_zone.fee   # lock fee at order time
        self.total = self.subtotal + self.delivery_fee
        super().save(*args, **kwargs)
        if not self.order_number:
            self.order_number = f"NAB{self.pk:05d}"      # e.g. NAB00012
            super().save(update_fields=["order_number"])

    def recalculate_totals(self):
        self.subtotal = sum(item.line_total for item in self.items.all())
        self.total = self.subtotal + self.delivery_fee
        self.save(update_fields=["subtotal", "total", "updated_at"])


class OrderItem(models.Model):
    order = models.ForeignKey(Order, on_delete=models.CASCADE, related_name="items")
    book = models.ForeignKey(Book, on_delete=models.PROTECT, related_name="order_items")
    quantity = models.PositiveIntegerField(default=1)
    unit_price = models.DecimalField(max_digits=8, decimal_places=2, default=0)

    def __str__(self):
        return f"{self.book.title} x{self.quantity}"

    @property
    def line_total(self):
        return (self.unit_price or 0) * (self.quantity or 0)

    def save(self, *args, **kwargs):
        if not self.pk:
            self.unit_price = self.book.price            # lock price at order time
        super().save(*args, **kwargs)