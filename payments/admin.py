from django.contrib import admin
from .models import MpesaTransaction


@admin.register(MpesaTransaction)
class MpesaTransactionAdmin(admin.ModelAdmin):
    list_display = ("created_at", "order", "phone", "amount", "mpesa_receipt",
                    "result_code", "result_desc")
    search_fields = ("mpesa_receipt", "phone", "checkout_request_id")
    readonly_fields = [f.name for f in MpesaTransaction._meta.fields]