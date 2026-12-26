from django.conf import settings
from django.contrib import messages
from django.db import transaction
from django.db.models import Q
from django.http import Http404
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST

from .cart import Cart
from .forms import CheckoutForm, MpesaCodeForm
from .models import Book, Order, OrderItem


def book_list(request):
    query = request.GET.get("q", "").strip()
    books = Book.objects.filter(is_available=True)
    if query:
        books = books.filter(Q(title__icontains=query) | Q(author__icontains=query))
    return render(request, "store/book_list.html", {"books": books, "query": query})


@require_POST
def cart_add(request, book_id):
    book = get_object_or_404(Book, id=book_id, is_available=True)
    if book.stock <= 0:
        messages.error(request, f"Sorry, {book.title} is out of stock.")
        return redirect("store:book_list")
    Cart(request).add(book)
    messages.success(request, f"{book.title} added to your cart.")
    if request.POST.get("go") == "cart":
        return redirect("store:cart_detail")
    return redirect("store:book_list")


@require_POST
def cart_update(request, book_id):
    book = get_object_or_404(Book, id=book_id)
    try:
        qty = int(request.POST.get("quantity", 1))
    except ValueError:
        qty = 1
    if qty > book.stock:
        messages.warning(request, f"Only {book.stock} copies of {book.title} available.")
    Cart(request).set(book, qty)
    return redirect("store:cart_detail")


@require_POST
def cart_remove(request, book_id):
    Cart(request).remove(book_id)
    return redirect("store:cart_detail")


def cart_detail(request):
    cart = Cart(request)
    return render(request, "store/cart.html",
                  {"items": cart.items(), "subtotal": cart.subtotal})


def checkout(request):
    cart = Cart(request)
    items = cart.items()
    if not items:
        messages.info(request, "Your cart is empty.")
        return redirect("store:book_list")

    if request.method == "POST":
        form = CheckoutForm(request.POST)
        if form.is_valid():
            try:
                with transaction.atomic():
                    order = form.save(commit=False)
                    order.payment_method = Order.PaymentMethod.MANUAL
                    order.save()
                    for item in items:
                        # lock the row so two customers can't buy the same last copy
                        book = Book.objects.select_for_update().get(pk=item["book"].pk)
                        if book.stock < item["quantity"]:
                            raise ValueError(f"Sorry, only {book.stock} copies of {book.title} left.")
                        OrderItem.objects.create(order=order, book=book, quantity=item["quantity"])
                        book.stock -= item["quantity"]
                        book.save(update_fields=["stock"])
                    order.recalculate_totals()
            except ValueError as e:
                messages.error(request, str(e))
                return redirect("store:cart_detail")

            cart.clear()
            my_orders = request.session.get("my_orders", [])
            my_orders.append(order.order_number)
            request.session["my_orders"] = my_orders
            messages.success(request, f"Order {order.order_number} placed. Please complete payment below.")
            return redirect("store:order_detail", order_number=order.order_number)
    else:
        form = CheckoutForm()

    return render(request, "store/checkout.html",
                  {"form": form, "items": items, "subtotal": cart.subtotal})


def order_detail(request, order_number):
    # customers can only open orders placed from their own browser
    if order_number not in request.session.get("my_orders", []):
        raise Http404
    order = get_object_or_404(Order.objects.prefetch_related("items__book"),
                              order_number=order_number)

    code_form = MpesaCodeForm()
    if request.method == "POST" and order.status == Order.Status.PENDING:
        code_form = MpesaCodeForm(request.POST)
        if code_form.is_valid():
            order.mpesa_code = code_form.cleaned_data["mpesa_code"]
            order.save(update_fields=["mpesa_code", "updated_at"])
            messages.success(request, "Thank you! Your payment will be confirmed shortly.")
            return redirect("store:order_detail", order_number=order.order_number)

    return render(request, "store/order_detail.html",
                  {"order": order, "code_form": code_form,
                   "paybill": settings.MPESA_PAYBILL,
                   "account": settings.MPESA_ACCOUNT})