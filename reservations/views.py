"""Views for customer booking workflows and protected administrator management."""

from functools import wraps

from django.contrib import messages
from django.contrib.auth import login, logout
from django.contrib.auth.decorators import login_required
from django.http import HttpRequest, HttpResponse, HttpResponseForbidden
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.utils.http import url_has_allowed_host_and_scheme
from django.views.decorators.http import require_GET, require_http_methods, require_POST

from .forms import (
    AdminLoginForm,
    BookingLookupForm,
    ReservationRequestForm,
    TableAssignmentForm,
)
from .models import Reservation
from .services import (
    BookingConflictError,
    ReservationActionError,
    assign_reservation_table,
    cancel_reservation_by_customer,
    create_reservation_record,
    find_reservation_for_lookup,
    find_table_conflict,
    get_dashboard_summary,
    get_recent_reservations,
    search_reservations,
    update_reservation_status,
)

VERIFIED_REFS_SESSION_KEY = "verified_booking_refs"
MAX_SESSION_REFS = 10


def _staff_required(view_func):
    """Require an authenticated staff user; return 403 for authenticated non-staff accounts."""

    @login_required(login_url="reservations:admin_login")
    @wraps(view_func)
    def _wrapped(request: HttpRequest, *args, **kwargs) -> HttpResponse:
        if not request.user.is_staff:
            return HttpResponseForbidden(
                "You do not have administrator permission to access this page."
            )
        return view_func(request, *args, **kwargs)

    return _wrapped


def _get_reservation_by_reference_or_404(booking_reference: str) -> Reservation:
    """Fetch a reservation and its customer by normalized booking reference or raise 404."""
    return get_object_or_404(
        Reservation.objects.select_related("customer"),
        booking_reference=booking_reference.strip().upper(),
    )


def _get_reservation_by_pk_or_404(pk: int) -> Reservation:
    """Fetch a reservation and its customer by primary key or raise 404."""
    return get_object_or_404(
        Reservation.objects.select_related("customer"),
        pk=pk,
    )


def _remember_verified_reference(request: HttpRequest, booking_reference: str) -> None:
    """Store a booking reference in the visitor's session after booking or email lookup."""
    refs = list(request.session.get(VERIFIED_REFS_SESSION_KEY, []))
    if booking_reference not in refs:
        refs.append(booking_reference)
    request.session[VERIFIED_REFS_SESSION_KEY] = refs[-MAX_SESSION_REFS:]


def _is_reference_verified(request: HttpRequest, booking_reference: str) -> bool:
    """Return True if the booking reference was created or verified in this browser session."""
    return booking_reference in request.session.get(VERIFIED_REFS_SESSION_KEY, [])


def _safe_redirect_url(request: HttpRequest, fallback_url: str) -> str:
    """Validate optional 'next' redirect targets to prevent open redirects."""
    candidate = request.POST.get("next") or request.GET.get("next") or ""
    if candidate and url_has_allowed_host_and_scheme(
        url=candidate,
        allowed_hosts={request.get_host()},
        require_https=request.is_secure(),
    ):
        return candidate
    return fallback_url


# ---------------------------------------------------------------------------
# Customer-facing views
# ---------------------------------------------------------------------------


@require_GET
def home(request: HttpRequest) -> HttpResponse:
    """Render the restaurant homepage with essential venue information."""
    return render(request, "home.html")


@require_http_methods(["GET", "POST"])
def create_reservation(request: HttpRequest) -> HttpResponse:
    """Display the table reservation form and save validated booking requests."""
    if request.method == "POST":
        form = ReservationRequestForm(request.POST)
        if form.is_valid():
            try:
                reservation = create_reservation_record(form.cleaned_data)
            except BookingConflictError as exc:
                messages.error(request, str(exc))
            else:
                _remember_verified_reference(request, reservation.booking_reference)
                messages.success(
                    request,
                    f"Your reservation request ({reservation.booking_reference}) has been received.",
                )
                return redirect(
                    "reservations:confirmation",
                    booking_reference=reservation.booking_reference,
                )
        messages.error(request, "Please correct the highlighted fields and try again.")
    else:
        form = ReservationRequestForm()

    return render(request, "reservations/reservation.html", {"form": form})


@require_GET
def booking_confirmation(request: HttpRequest, booking_reference: str) -> HttpResponse:
    """Display reservation details, current status, and cancellation option."""
    reservation = _get_reservation_by_reference_or_404(booking_reference)
    context = {
        "reservation": reservation,
        "is_session_verified": _is_reference_verified(request, reservation.booking_reference),
    }
    return render(request, "reservations/confirmation.html", context)


@require_POST
def cancel_booking(request: HttpRequest, booking_reference: str) -> HttpResponse:
    """Cancel a customer's reservation according to documented simple cancellation rules."""
    reservation = _get_reservation_by_reference_or_404(booking_reference)
    is_verified = _is_reference_verified(request, reservation.booking_reference)
    provided_email = request.POST.get("verification_email", "")

    try:
        cancel_reservation_by_customer(
            reservation=reservation,
            verification_email=provided_email,
            bypass_email_check=is_verified,
        )
        messages.success(
            request,
            f"Reservation {reservation.booking_reference} has been cancelled.",
        )
    except ReservationActionError as exc:
        messages.error(request, str(exc))

    return redirect(
        "reservations:confirmation",
        booking_reference=reservation.booking_reference,
    )


@require_http_methods(["GET", "POST"])
def lookup_booking(request: HttpRequest) -> HttpResponse:
    """Allow returning guests to locate their reservation using reference and email."""
    if request.method == "POST":
        form = BookingLookupForm(request.POST)
        if form.is_valid():
            reservation = find_reservation_for_lookup(
                booking_reference=form.cleaned_data["booking_reference"],
                email=form.cleaned_data["email"],
            )
            if reservation is not None:
                _remember_verified_reference(request, reservation.booking_reference)
                return redirect(
                    "reservations:confirmation",
                    booking_reference=reservation.booking_reference,
                )
            messages.error(
                request,
                "No reservation matched that booking reference and email address.",
            )
    else:
        form = BookingLookupForm()

    return render(request, "reservations/lookup.html", {"form": form})


# ---------------------------------------------------------------------------
# Administrator authentication and dashboard views
# ---------------------------------------------------------------------------


@require_http_methods(["GET", "POST"])
def admin_login(request: HttpRequest) -> HttpResponse:
    """Authenticate staff administrators using Django's built-in auth system."""
    if request.user.is_authenticated and request.user.is_staff:
        return redirect("reservations:admin_dashboard")

    next_target = request.POST.get("next") or request.GET.get("next", "")

    if request.method == "POST":
        form = AdminLoginForm(request, data=request.POST)
        if form.is_valid():
            user = form.get_user()
            if not user.is_staff:
                form.add_error(
                    None,
                    "This account does not have staff administrator permissions.",
                )
            else:
                login(request, user)
                next_url = _safe_redirect_url(
                    request,
                    reverse("reservations:admin_dashboard"),
                )
                return redirect(next_url)
    else:
        form = AdminLoginForm(request)

    return render(
        request,
        "admin_dashboard/login.html",
        {"form": form, "next": next_target},
    )


@require_POST
def admin_logout(request: HttpRequest) -> HttpResponse:
    """Sign out the currently authenticated administrator."""
    logout(request)
    messages.info(request, "You have been signed out of the administrator dashboard.")
    return redirect("reservations:home")


@_staff_required
@require_GET
def admin_dashboard(request: HttpRequest) -> HttpResponse:
    """Display reservation totals, status counts, and the most recent bookings."""
    context = {
        "summary": get_dashboard_summary(),
        "recent_reservations": get_recent_reservations(limit=8),
        "active_nav": "dashboard",
    }
    return render(request, "admin_dashboard/dashboard.html", context)


@_staff_required
@require_GET
def manage_bookings(request: HttpRequest) -> HttpResponse:
    """List, search, filter, and manage all reservation records."""
    search_query = request.GET.get("q", "").strip()
    status_filter = request.GET.get("status", "").strip()

    context = {
        "reservations": search_reservations(
            query=search_query,
            status_filter=status_filter,
        ),
        "summary": get_dashboard_summary(),
        "search_query": search_query,
        "status_filter": status_filter,
        "active_nav": "bookings",
    }
    return render(request, "admin_dashboard/manage_bookings.html", context)


@_staff_required
@require_GET
def reservation_detail(request: HttpRequest, pk: int) -> HttpResponse:
    """Display full reservation details, manual table assignment, and status controls."""
    reservation = _get_reservation_by_pk_or_404(pk)
    table_form = TableAssignmentForm(initial={"table_number": reservation.table_number})

    potential_conflict = None
    if reservation.table_number is not None:
        potential_conflict = find_table_conflict(
            booking_date=reservation.booking_date,
            booking_time=reservation.booking_time,
            table_number=reservation.table_number,
            exclude_reservation_id=reservation.pk,
        )

    context = {
        "reservation": reservation,
        "table_form": table_form,
        "potential_conflict": potential_conflict,
        "active_nav": "bookings",
    }
    return render(request, "admin_dashboard/reservation_detail.html", context)


@_staff_required
@require_POST
def update_booking_status(request: HttpRequest, pk: int) -> HttpResponse:
    """Approve, reject, or cancel a reservation with table conflict checking."""
    reservation = _get_reservation_by_pk_or_404(pk)
    new_status = request.POST.get("status", "").strip()
    redirect_target = _safe_redirect_url(request, reverse("reservations:manage_bookings"))

    table_number_provided = "table_number" in request.POST
    parsed_table_number = None
    if table_number_provided:
        table_form = TableAssignmentForm(request.POST)
        if not table_form.is_valid():
            messages.error(request, "Table number must be a positive whole number.")
            return redirect(redirect_target)
        parsed_table_number = table_form.cleaned_data["table_number"]

    try:
        update_reservation_status(
            reservation=reservation,
            new_status=new_status,
            table_number=parsed_table_number,
            table_number_provided=table_number_provided,
        )
        messages.success(
            request,
            f"Reservation {reservation.booking_reference} updated to {reservation.status}.",
        )
    except (BookingConflictError, ReservationActionError) as exc:
        messages.error(request, str(exc))

    return redirect(redirect_target)


@_staff_required
@require_POST
def assign_booking_table(request: HttpRequest, pk: int) -> HttpResponse:
    """Manually assign or clear a table number for a reservation."""
    reservation = _get_reservation_by_pk_or_404(pk)
    fallback_url = reverse("reservations:reservation_detail", kwargs={"pk": reservation.pk})
    redirect_target = _safe_redirect_url(request, fallback_url)

    form = TableAssignmentForm(request.POST)
    if not form.is_valid():
        messages.error(request, "Please enter a valid positive table number or leave it blank.")
        return redirect(redirect_target)

    table_number = form.cleaned_data["table_number"]
    try:
        assign_reservation_table(reservation=reservation, table_number=table_number)
        if table_number is not None:
            messages.success(
                request,
                f"Table {table_number} assigned to {reservation.booking_reference}.",
            )
        else:
            messages.info(
                request,
                f"Table assignment cleared for {reservation.booking_reference}.",
            )
    except (BookingConflictError, ReservationActionError) as exc:
        messages.error(request, str(exc))

    return redirect(redirect_target)
