"""
Reusable business logic for table reservations.

Keeping booking reference generation, table-time conflict detection,
status transitions, and search queries here keeps views small, readable,
and easy to unit test.
"""

from datetime import date, time
import secrets

from django.db import IntegrityError, transaction
from django.db.models import Count, Q, QuerySet
from django.utils import timezone

from .models import Customer, Reservation

# Unambiguous characters avoid confusion between 0/O and 1/I in booking codes.
REFERENCE_ALPHABET = "ABCDEFGHJKLMNPQRSTUVWXYZ23456789"
REFERENCE_PREFIX = "VEL"
REFERENCE_RANDOM_LENGTH = 4
OVERLAP_CONSTRAINT_NAME = "exclude_overlapping_active_table_reservations"


class BookingConflictError(Exception):
    """Raised when confirming or assigning a table conflicts with an existing active booking."""

    def __init__(
        self,
        message: str,
        conflicting_reservation: Reservation | None = None,
    ):
        super().__init__(message)
        self.conflicting_reservation = conflicting_reservation


class ReservationActionError(Exception):
    """Raised when a requested reservation status change or cancellation is not permitted."""


def generate_booking_reference(booking_date: date | None = None) -> str:
    """
    Generate a unique, human-readable booking reference such as VEL-20261215-7K4M.

    Checks the database to guarantee uniqueness even under high booking volume.
    """
    date_part = (booking_date or timezone.localdate()).strftime("%Y%m%d")
    while True:
        suffix = "".join(
            secrets.choice(REFERENCE_ALPHABET) for _ in range(REFERENCE_RANDOM_LENGTH)
        )
        candidate = f"{REFERENCE_PREFIX}-{date_part}-{suffix}"
        if not Reservation.objects.filter(booking_reference=candidate).exists():
            return candidate


def find_table_conflict(
    booking_date: date,
    booking_time: time,
    table_number: int | None,
    exclude_reservation_id: int | None = None,
) -> Reservation | None:
    """
    Check if another Confirmed reservation already occupies the same table, date, and time.

    Returns the conflicting Reservation instance if found, otherwise None.
    """
    if table_number is None:
        return None

    queryset = Reservation.objects.select_related("customer").filter(
        booking_date=booking_date,
        booking_time=booking_time,
        table_number=table_number,
        status=Reservation.Status.CONFIRMED,
    )
    if exclude_reservation_id is not None:
        queryset = queryset.exclude(pk=exclude_reservation_id)

    return queryset.first()


def _is_overlap_constraint_error(exc: IntegrityError) -> bool:
    """Return True if an IntegrityError originated from the PostgreSQL exclusion constraint."""
    error_text = str(exc).lower()
    return (
        OVERLAP_CONSTRAINT_NAME in error_text
        or "exclusion" in error_text
        or "conflicting key value violates exclusion constraint" in error_text
    )


def _save_with_conflict_handling(
    reservation: Reservation,
    update_fields: list[str] | None = None,
) -> None:
    """Persist reservation inside an atomic savepoint, mapping overlap errors to BookingConflictError."""
    try:
        with transaction.atomic():
            if update_fields is not None:
                reservation.save(update_fields=update_fields)
            else:
                reservation.save()
    except IntegrityError as exc:
        if _is_overlap_constraint_error(exc):
            conflict = find_table_conflict(
                booking_date=reservation.booking_date,
                booking_time=reservation.booking_time,
                table_number=reservation.table_number,
                exclude_reservation_id=reservation.pk,
            )
            raise BookingConflictError(
                "This table is no longer available for the selected date and time. "
                "Please choose another table or time slot.",
                conflicting_reservation=conflict,
            ) from exc
        raise


@transaction.atomic
def create_reservation_record(cleaned_data: dict) -> Reservation:
    """
    Create a Customer and linked Reservation inside a single database transaction.

    Every new reservation starts with status='Pending' and receives a unique booking_reference.
    """
    customer = Customer.objects.create(
        customer_name=cleaned_data["customer_name"],
        email=cleaned_data["email"],
        phone=cleaned_data["phone"],
    )
    reservation = Reservation(
        customer=customer,
        booking_date=cleaned_data["booking_date"],
        booking_time=cleaned_data["booking_time"],
        guests=cleaned_data["guests"],
        special_request=cleaned_data.get("special_request", ""),
        status=Reservation.Status.PENDING,
    )
    _save_with_conflict_handling(reservation)
    return reservation


def cancel_reservation_by_customer(
    reservation: Reservation,
    verification_email: str | None = None,
    bypass_email_check: bool = False,
) -> Reservation:
    """
    Cancel a reservation on behalf of a customer using documented simple rules:
    1. Only Pending or Confirmed bookings may be cancelled.
    2. Bookings with a past booking_date cannot be cancelled.
    3. Unless verified via the active booking session, the customer email must match.
    """
    if reservation.status == Reservation.Status.CANCELLED:
        raise ReservationActionError("This reservation has already been cancelled.")

    if reservation.status == Reservation.Status.REJECTED:
        raise ReservationActionError("A rejected reservation cannot be cancelled.")

    if reservation.booking_date < timezone.localdate():
        raise ReservationActionError("Past reservations can no longer be cancelled online.")

    if not bypass_email_check:
        provided_email = (verification_email or "").strip().lower()
        if not provided_email or provided_email != reservation.customer.email.strip().lower():
            raise ReservationActionError(
                "Please enter the exact email address used when booking to cancel this reservation."
            )

    reservation.status = Reservation.Status.CANCELLED
    reservation.save(update_fields=["status"])
    return reservation


def _ensure_no_table_conflict(
    reservation: Reservation,
    table_number: int | None,
    error_prefix: str,
) -> None:
    """Raise BookingConflictError if another Confirmed booking occupies the same table, date, and time."""
    if table_number is None:
        return

    conflict = find_table_conflict(
        booking_date=reservation.booking_date,
        booking_time=reservation.booking_time,
        table_number=table_number,
        exclude_reservation_id=reservation.pk,
    )
    if conflict is not None:
        formatted_time = reservation.booking_time.strftime("%H:%M")
        raise BookingConflictError(
            f"{error_prefix}: Table {table_number} is already confirmed for "
            f"{conflict.customer.customer_name} ({conflict.booking_reference}) on "
            f"{reservation.booking_date} at {formatted_time}.",
            conflicting_reservation=conflict,
        )


def update_reservation_status(
    reservation: Reservation,
    new_status: str,
    table_number: int | None = None,
    table_number_provided: bool = False,
) -> Reservation:
    """
    Update a reservation's status for an authorized administrator.

    Before confirming a reservation with an assigned table number, checks for
    any conflicting confirmed booking for the same table, date, and time.
    """
    if new_status not in Reservation.Status.values:
        raise ReservationActionError(f"Invalid reservation status: '{new_status}'.")

    effective_table = table_number if table_number_provided else reservation.table_number

    if new_status == Reservation.Status.CONFIRMED:
        _ensure_no_table_conflict(
            reservation=reservation,
            table_number=effective_table,
            error_prefix="Conflict detected",
        )

    reservation.status = new_status
    update_fields = ["status"]
    if table_number_provided:
        reservation.table_number = effective_table
        update_fields.append("table_number")

    _save_with_conflict_handling(reservation, update_fields=update_fields)
    return reservation


def assign_reservation_table(
    reservation: Reservation,
    table_number: int | None,
) -> Reservation:
    """
    Manually assign or clear a table number for a reservation.

    If the reservation is already Confirmed, verifies that the newly assigned
    table does not conflict with another Confirmed booking at the same date and time.
    """
    if table_number is not None and table_number < 1:
        raise ReservationActionError("Table number must be 1 or greater.")

    if reservation.status == Reservation.Status.CONFIRMED:
        _ensure_no_table_conflict(
            reservation=reservation,
            table_number=table_number,
            error_prefix=f"Cannot assign Table {table_number}",
        )

    reservation.table_number = table_number
    _save_with_conflict_handling(reservation, update_fields=["table_number"])
    return reservation


def find_reservation_for_lookup(
    booking_reference: str,
    email: str,
) -> Reservation | None:
    """Return a reservation matching both booking reference and customer email (case-insensitive)."""
    return (
        Reservation.objects.select_related("customer")
        .filter(
            booking_reference__iexact=booking_reference.strip(),
            customer__email__iexact=email.strip(),
        )
        .first()
    )


def get_recent_reservations(limit: int = 8) -> QuerySet[Reservation]:
    """Return the most recently submitted reservations with customer details preloaded."""
    return Reservation.objects.select_related("customer").all()[:limit]


def get_dashboard_summary() -> dict[str, int]:
    """Return total reservation count and per-status counts in one database query."""
    return Reservation.objects.aggregate(
        total=Count("id"),
        pending=Count("id", filter=Q(status=Reservation.Status.PENDING)),
        confirmed=Count("id", filter=Q(status=Reservation.Status.CONFIRMED)),
        rejected=Count("id", filter=Q(status=Reservation.Status.REJECTED)),
        cancelled=Count("id", filter=Q(status=Reservation.Status.CANCELLED)),
    )


def search_reservations(
    query: str = "",
    status_filter: str = "",
) -> QuerySet[Reservation]:
    """
    Return reservations ordered newest-first with optional search and status filters.

    Search matches customer name or booking reference (case-insensitive).
    """
    queryset = Reservation.objects.select_related("customer").all()

    cleaned_query = query.strip()
    if cleaned_query:
        queryset = queryset.filter(
            Q(customer__customer_name__icontains=cleaned_query)
            | Q(booking_reference__icontains=cleaned_query)
        )

    cleaned_status = status_filter.strip()
    if cleaned_status in Reservation.Status.values:
        queryset = queryset.filter(status=cleaned_status)

    return queryset
