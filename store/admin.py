from django.contrib import admin
from .models import Book, DeliveryZone, Order, OrderItem

admin.site.site_header = "Nairobi Affordable Bookstore"
admin.site.site_title = "Nairobi Affordable Bookstore"
admin.site.index_title = "Shop dashboard"


@admin.register(Book)
class BookAdmin(admin.ModelAdmin):
    list_display = ("title", "author", "price", "stock", "is_available")
    list_editable = ("price", "stock", "is_available")
    search_fields = ("title", "author")


@admin.register(DeliveryZone)
class DeliveryZoneAdmin(admin.ModelAdmin):
    list_display = ("name", "fee", "is_active")
    list_editable = ("fee", "is_active")


class OrderItemInline(admin.TabularInline):
    model = OrderItem
    extra = 0
    readonly_fields = ("unit_price", "line_total")


@admin.register(Order)
class OrderAdmin(admin.ModelAdmin):
    inlines = [OrderItemInline]
    list_display = ("order_number", "created_at", "customer_name", "phone",
                    "books_ordered", "total", "delivery_zone", "payment_method",
                    "mpesa_code", "status")
    list_filter = ("status", "payment_method", "created_at", "delivery_zone")
    list_editable = ("status",)
    search_fields = ("order_number", "customer_name", "phone", "mpesa_code")
    date_hierarchy = "created_at"
    readonly_fields = ("order_number", "subtotal", "delivery_fee", "total",
                       "created_at", "updated_at")

    def get_queryset(self, request):
        return super().get_queryset(request).prefetch_related("items__book")

    @admin.display(description="Books")
    def books_ordered(self, obj):
        return ", ".join(f"{i.book.title} x{i.quantity}" for i in obj.items.all())

    def save_related(self, request, form, formsets, change):
        super().save_related(request, form, formsets, change)
        form.instance.recalculate_totals()   # keep totals right if John edits items