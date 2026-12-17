"""Application configuration for the reservations Django app."""

from django.apps import AppConfig


class ReservationsConfig(AppConfig):
    """Configure the reservations application."""

    default_auto_field = "django.db.models.BigAutoField"
    name = "reservations"
    verbose_name = "Table Reservations"
