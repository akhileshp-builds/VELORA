"""Forms and server-side validation for customer bookings and admin actions."""

import re

from django import forms
from django.contrib.auth.forms import AuthenticationForm
from django.utils import timezone


PHONE_ALLOWED_PATTERN = re.compile(r"^[0-9+\-\s().]+$")


class ReservationRequestForm(forms.Form):
    """Customer-facing table reservation form with full server-side validation."""

    customer_name = forms.CharField(
        max_length=120,
        label="Full Name",
        widget=forms.TextInput(
            attrs={
                "class": "form-control",
                "placeholder": "e.g., Clara Bennett",
                "autocomplete": "name",
            }
        ),
    )
    email = forms.EmailField(
        label="Email Address",
        widget=forms.EmailInput(
            attrs={
                "class": "form-control",
                "placeholder": "clara.bennett@example.com",
                "autocomplete": "email",
            }
        ),
    )
    phone = forms.CharField(
        max_length=30,
        label="Phone Number",
        widget=forms.TextInput(
            attrs={
                "class": "form-control",
                "placeholder": "+1 (555) 234-5678",
                "autocomplete": "tel",
            }
        ),
    )
    booking_date = forms.DateField(
        label="Booking Date",
        widget=forms.DateInput(
            attrs={
                "type": "date",
                "class": "form-control",
            }
        ),
    )
    booking_time = forms.TimeField(
        label="Booking Time",
        widget=forms.TimeInput(
            attrs={
                "type": "time",
                "class": "form-control",
            }
        ),
    )
    guests = forms.IntegerField(
        min_value=1,
        initial=2,
        label="Number of Guests",
        error_messages={"min_value": "The number of guests must be at least 1."},
        widget=forms.NumberInput(
            attrs={
                "class": "form-control",
                "min": 1,
                "placeholder": "2",
            }
        ),
    )
    special_request = forms.CharField(
        required=False,
        label="Special Request (Optional)",
        widget=forms.Textarea(
            attrs={
                "class": "form-control",
                "rows": 3,
                "placeholder": "Dietary notes, seating preferences, or celebration details...",
            }
        ),
    )

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        # Set HTML5 date minimum dynamically so the browser calendar starts at today.
        self.fields["booking_date"].widget.attrs["min"] = timezone.localdate().isoformat()

    def clean_customer_name(self) -> str:
        name = self.cleaned_data["customer_name"].strip()
        if len(name) < 2:
            raise forms.ValidationError("Please enter your full name (at least 2 characters).")
        return name

    def clean_email(self) -> str:
        return self.cleaned_data["email"].strip().lower()

    def clean_phone(self) -> str:
        phone = self.cleaned_data["phone"].strip()
        digits_only = re.sub(r"\D", "", phone)
        if not PHONE_ALLOWED_PATTERN.match(phone) or len(digits_only) < 7:
            raise forms.ValidationError(
                "Please enter a valid contact phone number (at least 7 digits)."
            )
        return phone

    def clean_booking_date(self):
        selected_date = self.cleaned_data["booking_date"]
        if selected_date < timezone.localdate():
            raise forms.ValidationError(
                "Past booking dates are not allowed. Please choose today or a future date."
            )
        return selected_date

    def clean_special_request(self) -> str:
        return self.cleaned_data.get("special_request", "").strip()


class BookingLookupForm(forms.Form):
    """Allows customers to look up their booking confirmation by reference and email."""

    booking_reference = forms.CharField(
        max_length=24,
        label="Booking Reference",
        widget=forms.TextInput(
            attrs={
                "class": "form-control",
                "placeholder": "e.g., ALDR-20261215-7K4M",
                "autocomplete": "off",
            }
        ),
    )
    email = forms.EmailField(
        label="Email Address",
        widget=forms.EmailInput(
            attrs={
                "class": "form-control",
                "placeholder": "Email used when booking",
                "autocomplete": "email",
            }
        ),
    )

    def clean_booking_reference(self) -> str:
        return self.cleaned_data["booking_reference"].strip().upper()

    def clean_email(self) -> str:
        return self.cleaned_data["email"].strip().lower()


class TableAssignmentForm(forms.Form):
    """Allows an administrator to manually assign or clear a table number."""

    table_number = forms.IntegerField(
        required=False,
        min_value=1,
        label="Table Number",
        widget=forms.NumberInput(
            attrs={
                "class": "form-control",
                "min": 1,
                "placeholder": "e.g., 12",
            }
        ),
    )


class AdminLoginForm(AuthenticationForm):
    """Styled wrapper around Django's built-in AuthenticationForm."""

    username = forms.CharField(
        label="Username",
        widget=forms.TextInput(
            attrs={
                "class": "form-control",
                "placeholder": "Enter staff username",
                "autocomplete": "username",
                "autofocus": True,
            }
        ),
    )
    password = forms.CharField(
        label="Password",
        strip=False,
        widget=forms.PasswordInput(
            attrs={
                "class": "form-control",
                "placeholder": "Enter password",
                "autocomplete": "current-password",
            }
        ),
    )
