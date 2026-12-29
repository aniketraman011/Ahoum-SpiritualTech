from django.urls import path

from .views import (
    BookingCancelView,
    BookingListCreateView,
    CreatorAnalyticsView,
    CreatorBookingListView,
    PaymentVerifyView,
    RazorpayWebhookView,
)

urlpatterns = [
    path("bookings/", BookingListCreateView.as_view(), name="booking-list-create"),
    path("bookings/<uuid:pk>/cancel/", BookingCancelView.as_view(), name="booking-cancel"),
    path("payments/verify/", PaymentVerifyView.as_view(), name="payment-verify"),
    path("payments/webhook/razorpay/", RazorpayWebhookView.as_view(), name="razorpay-webhook"),
    path("creator/bookings/", CreatorBookingListView.as_view(), name="creator-booking-list"),
    path("creator/analytics/", CreatorAnalyticsView.as_view(), name="creator-analytics"),
]
