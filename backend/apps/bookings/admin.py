from django.contrib import admin

from .models import Booking, Payment, WebhookEvent


@admin.register(Booking)
class BookingAdmin(admin.ModelAdmin):
    list_display = ("id", "user", "session", "status", "payment_status", "amount_inr", "created_at")
    list_filter = ("status", "payment_status")
    search_fields = ("user__email", "session__title")
    readonly_fields = ("id", "created_at", "updated_at")


@admin.register(Payment)
class PaymentAdmin(admin.ModelAdmin):
    list_display = ("id", "booking", "provider", "razorpay_order_id", "razorpay_payment_id", "status", "amount_paise")
    list_filter = ("provider", "status")
    search_fields = ("razorpay_order_id", "razorpay_payment_id")
    readonly_fields = ("id", "created_at", "updated_at")


@admin.register(WebhookEvent)
class WebhookEventAdmin(admin.ModelAdmin):
    list_display = ("event_id", "event_type", "processed", "created_at")
    list_filter = ("event_type", "processed")
    search_fields = ("event_id",)
    readonly_fields = ("id", "created_at")
