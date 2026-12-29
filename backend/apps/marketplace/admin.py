from django.contrib import admin

from .models import Session


@admin.register(Session)
class SessionAdmin(admin.ModelAdmin):
    list_display = ("title", "creator", "category", "price_inr", "capacity", "start_time", "status")
    list_filter = ("status", "category", "language")
    search_fields = ("title", "subtitle", "creator__email", "creator__name")
    readonly_fields = ("id", "duration_minutes", "created_at", "updated_at")
