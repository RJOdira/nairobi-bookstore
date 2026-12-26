from django.urls import path
from . import views, dashboard_views

app_name = "store"

urlpatterns = [
    path("", views.book_list, name="book_list"),
    path("cart/", views.cart_detail, name="cart_detail"),
    path("cart/add/<int:book_id>/", views.cart_add, name="cart_add"),
    path("cart/update/<int:book_id>/", views.cart_update, name="cart_update"),
    path("cart/remove/<int:book_id>/", views.cart_remove, name="cart_remove"),
    path("checkout/", views.checkout, name="checkout"),
    path("order/<str:order_number>/", views.order_detail, name="order_detail"),
    path("dashboard/", dashboard_views.dashboard, name="dashboard"),
    path("dashboard/order/<int:pk>/status/", dashboard_views.dashboard_set_status,
         name="dashboard_set_status"),
]