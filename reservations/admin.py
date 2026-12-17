"""Django Admin configuration for Customer and Reservation models."""

from django.contrib import admin

from .models import Customer, Reservation


@admin.register(Customer)
class CustomerAdmin(admin.ModelAdmin):
    """Display and search customer records in the built-in Django admin."""

    list_display = ("id", "customer_name", "email", "phone")
    search_fields = ("customer_name", "email", "phone")
    ordering = ("customer_name",)


@admin.register(Reservation)
class ReservationAdmin(admin.ModelAdmin):
    """Manage reservations and table assignments in the built-in Django admin."""

    list_display = (
        "booking_reference",
        "customer",
        "booking_date",
        "booking_time",
        "guests",
        "table_number",
        "status",
        "created_at",
    )
    list_filter = ("status", "booking_date")
    search_fields = (
        "booking_reference",
        "customer__customer_name",
        "customer__email",
        "customer__phone",
    )
    readonly_fields = ("booking_reference", "created_at")
    autocomplete_fields = ("customer",)
    ordering = ("-created_at",)
