"""Database models for the Restaurant Table Reservation System."""

from django.contrib.postgres.constraints import ExclusionConstraint
from django.contrib.postgres.fields import RangeOperators
from django.core.exceptions import ValidationError
from django.core.validators import MinValueValidator
from django.db import models
from django.db.models import Q
from django.utils import timezone


class Customer(models.Model):
    """Represents a restaurant guest who submits a table reservation."""

    customer_name = models.CharField(max_length=120, verbose_name="Customer Name")
    email = models.EmailField(verbose_name="Email Address")
    phone = models.CharField(max_length=30, verbose_name="Phone Number")

    class Meta:
        ordering = ["customer_name"]
        verbose_name = "Customer"
        verbose_name_plural = "Customers"

    def __str__(self) -> str:
        return f"{self.customer_name} ({self.email})"


class Reservation(models.Model):
    """Represents a single table reservation linked to a Customer."""

    class Status(models.TextChoices):
        PENDING = "Pending", "Pending"
        CONFIRMED = "Confirmed", "Confirmed"
        REJECTED = "Rejected", "Rejected"
        CANCELLED = "Cancelled", "Cancelled"

    booking_reference = models.CharField(
        max_length=24,
        unique=True,
        editable=False,
        db_index=True,
        verbose_name="Booking Reference",
    )
    customer = models.ForeignKey(
        Customer,
        on_delete=models.CASCADE,
        related_name="reservations",
        verbose_name="Customer",
    )
    booking_date = models.DateField(db_index=True, verbose_name="Booking Date")
    booking_time = models.TimeField(verbose_name="Booking Time")
    guests = models.PositiveIntegerField(
        validators=[MinValueValidator(1)],
        verbose_name="Number of Guests",
    )
    table_number = models.PositiveIntegerField(
        null=True,
        blank=True,
        validators=[MinValueValidator(1)],
        verbose_name="Assigned Table Number",
    )
    special_request = models.TextField(blank=True, verbose_name="Special Request")
    status = models.CharField(
        max_length=20,
        choices=Status.choices,
        default=Status.PENDING,
        db_index=True,
        verbose_name="Status",
    )
    created_at = models.DateTimeField(auto_now_add=True, verbose_name="Created At")

    class Meta:
        ordering = ["-created_at"]
        verbose_name = "Reservation"
        verbose_name_plural = "Reservations"
        indexes = [
            models.Index(
                fields=["booking_date", "booking_time", "table_number"],
                name="res_date_time_table_idx",
            ),
        ]
        constraints = [
            ExclusionConstraint(
                name="exclude_overlapping_active_table_reservations",
                expressions=[
                    ("table_number", RangeOperators.EQUAL),
                    ("booking_date", RangeOperators.EQUAL),
                    ("booking_time", RangeOperators.EQUAL),
                ],
                condition=Q(table_number__isnull=False)
                & ~Q(status__in=["Cancelled", "Rejected"]),
            ),
        ]

    def __str__(self) -> str:
        formatted_time = self.booking_time.strftime("%H:%M") if self.booking_time else ""
        return f"{self.booking_reference} — {self.customer.customer_name} ({self.booking_date} {formatted_time})"

    @property
    def can_be_cancelled_by_customer(self) -> bool:
        """
        Return True if the booking satisfies simple customer cancellation rules:
        status must be Pending or Confirmed and booking_date must not be in the past.
        """
        cancellable_statuses = {self.Status.PENDING, self.Status.CONFIRMED}
        return (
            self.status in cancellable_statuses
            and self.booking_date >= timezone.localdate()
        )

    def clean(self) -> None:
        """Validate core business rules at the model level."""
        errors = {}

        if self.guests is not None and self.guests < 1:
            errors["guests"] = "Number of guests must be at least 1."

        if self.table_number is not None and self.table_number < 1:
            errors["table_number"] = "Table number must be a positive number."

        if self._state.adding and self.booking_date and self.booking_date < timezone.localdate():
            errors["booking_date"] = "Booking date cannot be in the past."

        if (
            self.status == self.Status.CONFIRMED
            and self.table_number is not None
            and self.booking_date
            and self.booking_time
        ):
            from .services import find_table_conflict

            conflict = find_table_conflict(
                booking_date=self.booking_date,
                booking_time=self.booking_time,
                table_number=self.table_number,
                exclude_reservation_id=self.pk,
            )
            if conflict is not None:
                errors["table_number"] = (
                    f"Table {self.table_number} is already confirmed for "
                    f"{conflict.booking_reference} on {self.booking_date} at "
                    f"{self.booking_time.strftime('%H:%M')}."
                )

        if errors:
            raise ValidationError(errors)

    def save(self, *args, **kwargs) -> None:
        """Ensure every reservation receives a unique readable booking reference."""
        if not self.booking_reference:
            from .services import generate_booking_reference

            self.booking_reference = generate_booking_reference(self.booking_date)
        super().save(*args, **kwargs)
