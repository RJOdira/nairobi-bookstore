from datetime import date

from django.contrib import messages
from django.contrib.admin.views.decorators import staff_member_required
from django.db import transaction
from django.db.models import F, Sum
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.utils import timezone
from django.views.decorators.http import require_POST

from .models import Book, Order

PAID_STATUSES = [Order.Status.PAID, Order.Status.DISPATCHED, Order.Status.DELIVERED]


@staff_member_required
def dashboard(request):
    day_str = request.GET.get("date")
    try:
        day = date.fromisoformat(day_str) if day_str else timezone.localdate()
    except ValueError:
        day = timezone.localdate()

    orders = (Order.objects.filter(created_at__date=day)
              .select_related("delivery_zone")
              .prefetch_related("items__book"))
    summary = {
        "count": orders.count(),
        "pending": orders.filter(status=Order.Status.PENDING).count(),
        "paid_total": orders.filter(status__in=PAID_STATUSES)
                            .aggregate(s=Sum("total"))["s"] or 0,
    }
    return render(request, "store/dashboard.html",
                  {"orders": orders, "day": day, "summary": summary})


@staff_member_required
@require_POST
def dashboard_set_status(request, pk):
    order = get_object_or_404(Order, pk=pk)
    new_status = request.POST.get("status")
    back = f"{reverse('store:dashboard')}?date={request.POST.get('date', '')}"

    if new_status not in Order.Status.values:
        return redirect(back)
    if order.status == Order.Status.CANCELLED:
        messages.error(request, f"{order.order_number} is cancelled and can't be changed.")
        return redirect(back)

    with transaction.atomic():
        if new_status == Order.Status.CANCELLED:
            # return the books to stock
            for item in order.items.all():
                Book.objects.filter(pk=item.book_id).update(stock=F("stock") + item.quantity)
        order.status = new_status
        order.save(update_fields=["status", "updated_at"])

    messages.success(request, f"{order.order_number} marked as {order.get_status_display()}.")
    return redirect(back)