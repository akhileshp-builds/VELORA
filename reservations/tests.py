"""Automated tests for customer workflows, validation, conflict checking, and admin access."""

from datetime import time, timedelta
from unittest.mock import patch

from django.contrib.auth import get_user_model
from django.core.exceptions import ImproperlyConfigured
from django.db import IntegrityError
from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from restaurant_booking.settings import (
    parse_bool_env,
    parse_csv_env,
    resolve_secret_key,
)

from .models import Customer, Reservation
from .services import (
    BookingConflictError,
    OVERLAP_CONSTRAINT_NAME,
    assign_reservation_table,
    create_reservation_record,
    find_table_conflict,
    update_reservation_status,
)

User = get_user_model()


class CustomerReservationTests(TestCase):
    """Verify public pages, reservation validation, confirmation, lookup, and cancellation."""

    def setUp(self):
        self.future_date = timezone.localdate() + timedelta(days=3)
        self.valid_payload = {
            "customer_name": "Clara Bennett",
            "email": "clara@example.com",
            "phone": "+1 503 555 0144",
            "booking_date": self.future_date.isoformat(),
            "booking_time": "19:00",
            "guests": 4,
            "special_request": "Window table if available.",
        }

    def test_homepage_loads_with_restaurant_details(self):
        response = self.client.get(reverse("reservations:home"))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "VELORA")
        self.assertContains(response, "Where Every Meal Becomes a Memory.")
        self.assertContains(response, "Book a Table")

    def test_reservation_form_page_loads(self):
        response = self.client.get(reverse("reservations:reserve"))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Reserve Your Table")

    def test_valid_reservation_is_saved_and_redirects_to_confirmation(self):
        response = self.client.post(reverse("reservations:reserve"), self.valid_payload)
        self.assertEqual(Reservation.objects.count(), 1)
        self.assertEqual(Customer.objects.count(), 1)

        booking = Reservation.objects.select_related("customer").first()
        self.assertEqual(booking.status, Reservation.Status.PENDING)
        self.assertTrue(booking.booking_reference.startswith("VEL-"))
        self.assertEqual(booking.customer.customer_name, "Clara Bennett")
        self.assertEqual(booking.guests, 4)

        confirmation_url = reverse(
            "reservations:confirmation",
            kwargs={"booking_reference": booking.booking_reference},
        )
        self.assertRedirects(response, confirmation_url)

        confirmation_response = self.client.get(confirmation_url)
        self.assertEqual(confirmation_response.status_code, 200)
        self.assertContains(confirmation_response, booking.booking_reference)
        self.assertContains(confirmation_response, "Clara Bennett")
        self.assertContains(confirmation_response, "Pending")

    def test_booking_references_are_unique_across_multiple_bookings(self):
        self.client.post(reverse("reservations:reserve"), self.valid_payload)
        second_payload = dict(self.valid_payload, customer_name="David Kim", email="david@example.com")
        self.client.post(reverse("reservations:reserve"), second_payload)

        references = list(Reservation.objects.values_list("booking_reference", flat=True))
        self.assertEqual(len(references), 2)
        self.assertEqual(len(set(references)), 2)

    def test_missing_required_fields_are_rejected(self):
        response = self.client.post(reverse("reservations:reserve"), {})
        self.assertEqual(response.status_code, 200)
        self.assertEqual(Reservation.objects.count(), 0)
        form = response.context["form"]
        for field_name in ("customer_name", "email", "phone", "booking_date", "booking_time", "guests"):
            self.assertIn(field_name, form.errors)

    def test_invalid_email_is_rejected(self):
        payload = dict(self.valid_payload, email="not-a-valid-email")
        response = self.client.post(reverse("reservations:reserve"), payload)
        self.assertEqual(response.status_code, 200)
        self.assertEqual(Reservation.objects.count(), 0)
        self.assertIn("email", response.context["form"].errors)

    def test_past_booking_date_is_rejected(self):
        yesterday = timezone.localdate() - timedelta(days=1)
        payload = dict(self.valid_payload, booking_date=yesterday.isoformat())
        response = self.client.post(reverse("reservations:reserve"), payload)
        self.assertEqual(response.status_code, 200)
        self.assertEqual(Reservation.objects.count(), 0)
        self.assertIn("booking_date", response.context["form"].errors)

    def test_guest_count_below_one_is_rejected(self):
        payload = dict(self.valid_payload, guests=0)
        response = self.client.post(reverse("reservations:reserve"), payload)
        self.assertEqual(response.status_code, 200)
        self.assertEqual(Reservation.objects.count(), 0)
        self.assertIn("guests", response.context["form"].errors)

    def test_customer_can_cancel_own_booking_after_submission(self):
        self.client.post(reverse("reservations:reserve"), self.valid_payload)
        booking = Reservation.objects.first()

        cancel_url = reverse(
            "reservations:cancel_booking",
            kwargs={"booking_reference": booking.booking_reference},
        )
        response = self.client.post(cancel_url)
        self.assertRedirects(
            response,
            reverse("reservations:confirmation", kwargs={"booking_reference": booking.booking_reference}),
        )
        booking.refresh_from_db()
        self.assertEqual(booking.status, Reservation.Status.CANCELLED)

    def test_unverified_session_requires_matching_email_to_cancel(self):
        customer = Customer.objects.create(
            customer_name="Elena Rossi",
            email="elena@example.com",
            phone="+1 503 555 0177",
        )
        booking = Reservation.objects.create(
            customer=customer,
            booking_date=self.future_date,
            booking_time=time(20, 0),
            guests=2,
        )
        cancel_url = reverse(
            "reservations:cancel_booking",
            kwargs={"booking_reference": booking.booking_reference},
        )

        # Wrong email is rejected
        self.client.post(cancel_url, {"verification_email": "wrong@example.com"})
        booking.refresh_from_db()
        self.assertEqual(booking.status, Reservation.Status.PENDING)

        # Correct email cancels the booking
        self.client.post(cancel_url, {"verification_email": "elena@example.com"})
        booking.refresh_from_db()
        self.assertEqual(booking.status, Reservation.Status.CANCELLED)

    def test_booking_lookup_finds_matching_reservation(self):
        customer = Customer.objects.create(
            customer_name="Marcus Vance",
            email="marcus@example.com",
            phone="+1 503 555 0166",
        )
        booking = Reservation.objects.create(
            customer=customer,
            booking_date=self.future_date,
            booking_time=time(18, 30),
            guests=3,
        )
        response = self.client.post(
            reverse("reservations:lookup_booking"),
            {
                "booking_reference": booking.booking_reference,
                "email": "marcus@example.com",
            },
        )
        self.assertRedirects(
            response,
            reverse("reservations:confirmation", kwargs={"booking_reference": booking.booking_reference}),
        )


class AdminDashboardAndConflictTests(TestCase):
    """Verify staff authentication, search, status updates, and table conflict detection."""

    def setUp(self):
        self.future_date = timezone.localdate() + timedelta(days=5)
        self.staff_user = User.objects.create_user(
            username="hostadmin",
            email="admin@velora.example",
            password="StrongPassword123!",
            is_staff=True,
        )
        self.regular_user = User.objects.create_user(
            username="regularguest",
            email="guest@example.com",
            password="StrongPassword123!",
            is_staff=False,
        )

        self.customer_one = Customer.objects.create(
            customer_name="Alice Sterling",
            email="alice@example.com",
            phone="+1 503 555 0101",
        )
        self.customer_two = Customer.objects.create(
            customer_name="Robert Chen",
            email="robert@example.com",
            phone="+1 503 555 0102",
        )

        self.booking_one = Reservation.objects.create(
            customer=self.customer_one,
            booking_date=self.future_date,
            booking_time=time(19, 30),
            guests=2,
            table_number=5,
            status=Reservation.Status.PENDING,
        )
        self.booking_two = Reservation.objects.create(
            customer=self.customer_two,
            booking_date=self.future_date,
            booking_time=time(19, 30),
            guests=4,
            table_number=None,
            status=Reservation.Status.PENDING,
        )

    def test_dashboard_requires_authentication(self):
        response = self.client.get(reverse("reservations:admin_dashboard"))
        self.assertEqual(response.status_code, 302)
        self.assertIn(reverse("reservations:admin_login"), response.url)

    def test_non_staff_user_cannot_access_dashboard_or_update_status(self):
        self.client.force_login(self.regular_user)

        dashboard_response = self.client.get(reverse("reservations:admin_dashboard"))
        self.assertEqual(dashboard_response.status_code, 403)

        manage_response = self.client.get(reverse("reservations:manage_bookings"))
        self.assertEqual(manage_response.status_code, 403)

        status_response = self.client.post(
            reverse("reservations:update_booking_status", kwargs={"pk": self.booking_one.pk}),
            {"status": Reservation.Status.CONFIRMED},
        )
        self.assertEqual(status_response.status_code, 403)
        self.booking_one.refresh_from_db()
        self.assertEqual(self.booking_one.status, Reservation.Status.PENDING)

    def test_anonymous_user_cannot_change_reservation_status(self):
        response = self.client.post(
            reverse("reservations:update_booking_status", kwargs={"pk": self.booking_one.pk}),
            {"status": Reservation.Status.CONFIRMED},
        )
        self.assertEqual(response.status_code, 302)
        self.booking_one.refresh_from_db()
        self.assertEqual(self.booking_one.status, Reservation.Status.PENDING)

    def test_staff_can_view_dashboard_summary_and_booking_list(self):
        self.client.force_login(self.staff_user)

        dashboard_response = self.client.get(reverse("reservations:admin_dashboard"))
        self.assertEqual(dashboard_response.status_code, 200)
        self.assertEqual(dashboard_response.context["summary"]["total"], 2)
        self.assertEqual(dashboard_response.context["summary"]["pending"], 2)

        manage_response = self.client.get(reverse("reservations:manage_bookings"))
        self.assertEqual(manage_response.status_code, 200)
        self.assertContains(manage_response, "Alice Sterling")
        self.assertContains(manage_response, "Robert Chen")

    def test_search_by_customer_name_and_booking_reference(self):
        self.client.force_login(self.staff_user)

        by_name = self.client.get(
            reverse("reservations:manage_bookings"),
            {"q": "Alice"},
        )
        self.assertContains(by_name, "Alice Sterling")
        self.assertNotContains(by_name, "Robert Chen")

        by_ref = self.client.get(
            reverse("reservations:manage_bookings"),
            {"q": self.booking_two.booking_reference},
        )
        self.assertContains(by_ref, "Robert Chen")
        self.assertNotContains(by_ref, "Alice Sterling")

    def test_approve_reject_and_cancel_actions_work(self):
        self.client.force_login(self.staff_user)

        # Approve booking one
        self.client.post(
            reverse("reservations:update_booking_status", kwargs={"pk": self.booking_one.pk}),
            {"status": Reservation.Status.CONFIRMED},
        )
        self.booking_one.refresh_from_db()
        self.assertEqual(self.booking_one.status, Reservation.Status.CONFIRMED)

        # Reject booking two
        self.client.post(
            reverse("reservations:update_booking_status", kwargs={"pk": self.booking_two.pk}),
            {"status": Reservation.Status.REJECTED},
        )
        self.booking_two.refresh_from_db()
        self.assertEqual(self.booking_two.status, Reservation.Status.REJECTED)

        # Cancel booking one
        self.client.post(
            reverse("reservations:update_booking_status", kwargs={"pk": self.booking_one.pk}),
            {"status": Reservation.Status.CANCELLED},
        )
        self.booking_one.refresh_from_db()
        self.assertEqual(self.booking_one.status, Reservation.Status.CANCELLED)

    def test_table_conflict_blocks_confirming_same_table_date_and_time(self):
        self.client.force_login(self.staff_user)

        # Confirm booking one on Table 5
        update_reservation_status(self.booking_one, Reservation.Status.CONFIRMED)
        self.booking_one.refresh_from_db()
        self.assertEqual(self.booking_one.status, Reservation.Status.CONFIRMED)

        # Confirming booking two on Table 5 at the exact same date & time must raise conflict
        with self.assertRaises(BookingConflictError):
            update_reservation_status(
                self.booking_two,
                Reservation.Status.CONFIRMED,
                table_number=5,
                table_number_provided=True,
            )

        # Through the view, booking two remains Pending and conflict is reported
        response = self.client.post(
            reverse("reservations:update_booking_status", kwargs={"pk": self.booking_two.pk}),
            {"status": Reservation.Status.CONFIRMED, "table_number": 5},
            follow=True,
        )
        self.booking_two.refresh_from_db()
        self.assertEqual(self.booking_two.status, Reservation.Status.PENDING)
        self.assertContains(response, "Conflict detected")

        # Reassigning booking two to Table 6 resolves the conflict and allows confirmation
        assign_reservation_table(self.booking_two, 6)
        self.assertIsNone(
            find_table_conflict(
                self.booking_two.booking_date,
                self.booking_two.booking_time,
                6,
                exclude_reservation_id=self.booking_two.pk,
            )
        )
        update_reservation_status(self.booking_two, Reservation.Status.CONFIRMED)
        self.booking_two.refresh_from_db()
        self.assertEqual(self.booking_two.status, Reservation.Status.CONFIRMED)
        self.assertEqual(self.booking_two.table_number, 6)

    def test_table_conflict_blocks_reassigning_confirmed_booking_to_occupied_table(self):
        # Confirm booking one on Table 5 and booking two on Table 8
        update_reservation_status(self.booking_one, Reservation.Status.CONFIRMED)
        assign_reservation_table(self.booking_two, 8)
        update_reservation_status(self.booking_two, Reservation.Status.CONFIRMED)

        # Moving confirmed booking two onto Table 5 must fail with conflict
        with self.assertRaises(BookingConflictError):
            assign_reservation_table(self.booking_two, 5)

    def test_model_clean_handles_missing_date_or_time_safely(self):
        incomplete = Reservation(
            customer=self.customer_one,
            guests=2,
            table_number=5,
            status=Reservation.Status.CONFIRMED,
        )
        # Should not raise AttributeError when date/time are unset during form cleaning
        incomplete.clean()

    def test_admin_login_preserves_next_parameter_after_failed_attempt(self):
        target = reverse("reservations:manage_bookings")
        response = self.client.post(
            reverse("reservations:admin_login"),
            {"username": "hostadmin", "password": "wrong-password", "next": target},
        )
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.context["next"], target)

    def test_exclusion_constraint_is_declared_on_reservation_model(self):
        constraint_names = [c.name for c in Reservation._meta.constraints]
        self.assertIn(OVERLAP_CONSTRAINT_NAME, constraint_names)

    def test_integrity_error_from_exclusion_constraint_raises_booking_conflict_error(self):
        pg_error = IntegrityError(
            f'conflicting key value violates exclusion constraint "{OVERLAP_CONSTRAINT_NAME}"'
        )

        # Simulated race condition during status confirmation
        with patch.object(Reservation, "save", side_effect=pg_error):
            with self.assertRaises(BookingConflictError) as ctx:
                update_reservation_status(self.booking_two, Reservation.Status.CONFIRMED)
            self.assertIn("no longer available", str(ctx.exception))

        # Simulated race condition during table assignment
        with patch.object(Reservation, "save", side_effect=pg_error):
            with self.assertRaises(BookingConflictError) as ctx:
                assign_reservation_table(self.booking_two, 9)
            self.assertIn("no longer available", str(ctx.exception))

        # Simulated race condition during reservation creation
        with patch.object(Reservation, "save", side_effect=pg_error):
            with self.assertRaises(BookingConflictError) as ctx:
                create_reservation_record(
                    {
                        "customer_name": "Race Guest",
                        "email": "race@example.com",
                        "phone": "+1 503 555 0199",
                        "booking_date": self.future_date,
                        "booking_time": time(19, 30),
                        "guests": 2,
                    }
                )
            self.assertIn("no longer available", str(ctx.exception))

        # Unrelated IntegrityError must still propagate
        with patch.object(Reservation, "save", side_effect=IntegrityError("NOT NULL constraint failed")):
            with self.assertRaises(IntegrityError):
                assign_reservation_table(self.booking_two, 9)

    def test_exclusion_constraint_view_shows_friendly_error_instead_of_500(self):
        self.client.force_login(self.staff_user)
        pg_error = IntegrityError(
            f'conflicting key value violates exclusion constraint "{OVERLAP_CONSTRAINT_NAME}"'
        )
        with patch.object(Reservation, "save", side_effect=pg_error):
            response = self.client.post(
                reverse("reservations:assign_booking_table", kwargs={"pk": self.booking_two.pk}),
                {"table_number": 5},
                follow=True,
            )
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "no longer available")


class SettingsEnvironmentConfigTests(TestCase):
    """Verify environment variable parsing and secure defaults in settings.py."""

    def test_parse_bool_env_handles_booleans_and_secure_default(self):
        with patch.dict("os.environ", {}, clear=True):
            self.assertFalse(parse_bool_env("DJANGO_DEBUG", default=False))

        for truthy in ("True", "true", "1", "yes", "ON", " True "):
            with patch.dict("os.environ", {"DJANGO_DEBUG": truthy}, clear=True):
                self.assertTrue(parse_bool_env("DJANGO_DEBUG", default=False))

        for falsy in ("False", "false", "0", "no", "off", ""):
            with patch.dict("os.environ", {"DJANGO_DEBUG": falsy}, clear=True):
                self.assertFalse(parse_bool_env("DJANGO_DEBUG", default=True))

        with patch.dict("os.environ", {"DJANGO_DEBUG": "invalid"}, clear=True):
            with self.assertRaises(ImproperlyConfigured):
                parse_bool_env("DJANGO_DEBUG", default=False)

    def test_parse_csv_env_handles_hosts_and_csrf_origins(self):
        with patch.dict(
            "os.environ",
            {"DJANGO_ALLOWED_HOSTS": " example.com , www.example.com, ,example.com "},
            clear=True,
        ):
            self.assertEqual(
                parse_csv_env("DJANGO_ALLOWED_HOSTS", default="127.0.0.1,localhost"),
                ["example.com", "www.example.com"],
            )

        with patch.dict(
            "os.environ",
            {
                "DJANGO_CSRF_TRUSTED_ORIGINS": (
                    "https://example.com/, https://admin.example.com/ , "
                )
            },
            clear=True,
        ):
            self.assertEqual(
                parse_csv_env(
                    "DJANGO_CSRF_TRUSTED_ORIGINS",
                    default="",
                    strip_trailing_slash=True,
                ),
                ["https://example.com", "https://admin.example.com"],
            )

    def test_resolve_secret_key_enforces_production_requirement(self):
        # Production mode without DJANGO_SECRET_KEY must fail loudly
        with patch.dict("os.environ", {}, clear=True):
            with self.assertRaises(ImproperlyConfigured):
                resolve_secret_key(debug=False, running_tests=False)

        # Development mode generates an ephemeral key when unset
        with patch.dict("os.environ", {}, clear=True):
            dev_key = resolve_secret_key(debug=True, running_tests=False)
            self.assertTrue(len(dev_key) >= 32)

        # Explicit DJANGO_SECRET_KEY is returned verbatim
        with patch.dict("os.environ", {"DJANGO_SECRET_KEY": "explicit-test-key"}, clear=True):
            self.assertEqual(
                resolve_secret_key(debug=False, running_tests=False),
                "explicit-test-key",
            )

