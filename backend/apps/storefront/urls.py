from django.urls import path

from . import views

urlpatterns = [
    path("config/", views.StoreConfigView.as_view()),
    path("categories/", views.CategoryListView.as_view()),
    path("products/", views.ProductListView.as_view()),
    path("products/<str:sku>/", views.ProductDetailView.as_view()),
    path("quote/", views.QuoteView.as_view()),
    path("checkout/", views.CheckoutView.as_view()),
    path("checkout/verify/", views.VerifyPaymentView.as_view()),
    path("track/", views.TrackOrderView.as_view()),
    path("paystack/webhook/", views.PaystackWebhookView.as_view()),
]
