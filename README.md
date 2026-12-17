# VELORA — Restaurant Table Reservation System

*Where Every Meal Becomes a Memory.*

**VELORA — Restaurant Table Reservation System** is a complete, server-rendered **Python / Django** web application designed for a fine-dining restaurant. It provides a refined, responsive guest booking experience alongside a protected administrator dashboard for managing reservations, assigning tables manually, and preventing double-booking conflicts.

The project is built strictly around `Restaurant_Table_Reservation_System_Requirements.pdf` using Django's built-in architecture (Django ORM, Templates, Forms, Authentication, Messages, Admin, and SQLite) without unnecessary third-party dependencies or separate frontend frameworks, making it straightforward for any Django developer to read, run, test, and maintain.

---

## Table of Contents

1. [About the Project](#about-the-project)
2. [Core Features](#core-features)
3. [Technology Stack & Architecture](#technology-stack--architecture)
4. [Project Folder Structure](#project-folder-structure)
5. [Quick Daily Commands](#quick-daily-commands)
6. [First-Time Setup Guide (Windows PowerShell)](#first-time-setup-guide-windows-powershell)
7. [Environment Variables & Configuration](#environment-variables--configuration)
8. [Key Application Routes](#key-application-routes)
9. [Automated Testing](#automated-testing)
10. [Common Troubleshooting](#common-troubleshooting)
11. [Full Technical Documentation](#full-technical-documentation)
12. [Scope & Limitations](#scope--limitations)

---

## About the Project

Restaurant guests expect a fast, trustworthy online booking experience without mandatory account sign-up, while dining room hosts need a simple, protected workspace to review incoming requests, allocate table numbers, and prevent two confirmed parties from being seated at the same table at the same time.

This application fulfills both sides cleanly:
- **Guests** visit the VELORA website, browse service hours and dining details, submit a reservation request, immediately receive a unique human-readable booking reference (for example, `ALDR-20261215-7K4M`), look up their reservation status anytime using their reference and email, and cancel upcoming bookings according to clear cancellation rules.
- **Administrators** sign in through a protected staff login page, monitor live reservation totals and status counts (`Pending`, `Confirmed`, `Rejected`, `Cancelled`), search by guest name or booking reference, filter by status, assign or clear table numbers manually, and approve, reject, or cancel requests with automatic table-time conflict checks.

---

## Core Features

### Customer Experience
- **Fine-Dining Homepage (`/`)**: Introduces VELORA with its tagline (*"Where Every Meal Becomes a Memory."*), hero photography, hours of service, address, host desk details, culinary overview, and a 3-step explanation of how bookings work.
- **Online Table Reservation Form (`/reserve/`)**: Collects guest full name, email address, phone number, booking date, booking time, number of guests, and an optional special request. Every rule is enforced on the server (required fields, valid email format, phone validation, no past booking dates, and at least 1 guest).
- **Unique Booking Reference & Confirmation Page (`/confirmation/<booking_reference>/`)**: Uses the Post/Redirect/Get (PRG) pattern to avoid duplicate submissions on refresh, displays a copyable unique booking reference (`ALDR-YYYYMMDD-XXXX`), shows current status and seating details, and explains what happens next.
- **Returning Guest Lookup (`/manage-booking/`)**: Allows guests to locate their reservation later using their booking reference and email address (case-insensitive).
- **Simple Online Cancellation (`/confirmation/<booking_reference>/cancel/`)**: Guests can cancel a reservation only when its status is `Pending` or `Confirmed` and its booking date is today or in the future. If cancelling from a new browser session, the guest must confirm the exact email address used when booking.

### Administrator Experience
- **Protected Staff Authentication (`/dashboard/login/` & `/dashboard/logout/`)**: Built on Django's authentication framework (`PBKDF2` password hashing). Unauthenticated visitors are redirected to login (`302`), while authenticated non-staff users receive `403 Forbidden`.
- **Admin Dashboard Overview (`/dashboard/`)**: Displays total reservations and individual counts for `Pending`, `Confirmed`, `Rejected`, and `Cancelled` bookings (computed in a single SQL aggregate query), a quick search bar, and the 8 most recent bookings.
- **Manage Reservations (`/dashboard/bookings/`)**: Full booking table supporting case-insensitive search by customer name or booking reference, status filter tabs, inline manual table assignment, and Approve / Reject / Cancel controls with two-step confirmation for destructive actions.
- **Detailed Reservation View (`/dashboard/bookings/<pk>/`)**: Shows complete guest and booking details, displays a proactive conflict warning banner if the currently assigned table already belongs to another confirmed booking at the same date and time, and provides dedicated table assignment and status update controls.
- **Automatic Table-Time Conflict Prevention**: Before confirming a booking with a table number—or moving an already-confirmed booking to a different table—the system checks whether another `Confirmed` booking occupies that exact `(booking_date, booking_time, table_number)`. Conflicts are blocked with a clear error message naming the conflicting reservation.
- **Built-in Django Admin (`/admin/`)**: Configured with custom `CustomerAdmin` and `ReservationAdmin` list displays, search fields, filters, autocomplete customer lookup, and read-only system fields (`booking_reference`, `created_at`).

---

## Technology Stack & Architecture

| Layer | Technology | Purpose |
| :--- | :--- | :--- |
| **Language** | Python 3.11+ | Backend application logic |
| **Web Framework** | Django 5.1 (`Django>=5.1,<5.2`) | URL routing, views, forms, ORM, authentication, sessions, messages, templates, admin |
| **Database** | SQLite3 (`db.sqlite3`) | Relational storage via Django ORM (`Customer` and `Reservation` models) |
| **Templates** | HTML5 + Django Templates | Server-rendered pages with template inheritance (`base.html`, `base_admin.html`) and auto-escaping |
| **Styling** | Bootstrap 5.3.3 + Custom CSS3 | Responsive grid/utilities layered with VELORA's custom fine-dining design system (`static/css/style.css`) |
| **Client Scripts** | Vanilla JavaScript (`static/js/main.js`) | Progressive enhancements: copy reference button, two-step confirmation guard, double-submit lock |

### Application Architecture
The codebase follows Django's **MVT (Model–View–Template)** pattern paired with a dedicated **Service Layer (`reservations/services.py`)**:
- **`reservations/models.py`**: Defines `Customer` and `Reservation` models, database indexes, and model-level validation (`clean()` and `save()`).
- **`reservations/forms.py`**: Validates and normalizes incoming form data (`ReservationRequestForm`, `BookingLookupForm`, `TableAssignmentForm`, `AdminLoginForm`).
- **`reservations/services.py`**: Encapsulates reusable business rules (unique booking reference generation, atomic customer + reservation creation, cancellation rules, table conflict checks, status updates, search, and dashboard aggregates).
- **`reservations/views.py`**: Handles HTTP requests, enforces `@_staff_required` and HTTP methods (`@require_GET`, `@require_POST`), connects forms and services, and renders templates or redirects.
- **`templates/` & `static/`**: Server-rendered HTML templates, custom fine-dining styles, minimal progressive JavaScript, and curated restaurant photography.

---

## Project Folder Structure

```text
.
├── manage.py                             # Django CLI utility (runserver, migrate, check, test, createsuperuser)
├── requirements.txt                      # Python dependency file (Django>=5.1,<5.2)
├── .env.example                          # Safe environment variable template (contains no secrets)
├── .gitignore                            # Ignores .venv, __pycache__, db.sqlite3, staticfiles, .env
├── README.md                             # Project overview and developer setup guide (this file)
├── DOCUMENTATION.md                      # Complete technical documentation, diagrams, and code walkthrough
│
├── restaurant_booking/                   # Main Django project configuration package
│   ├── __init__.py
│   ├── settings.py                       # Environment-driven settings, SQLite DB, templates, static, security
│   ├── urls.py                           # Root URL routing (/admin/ and reservations app)
│   ├── asgi.py                           # ASGI server entrypoint
│   └── wsgi.py                           # WSGI server entrypoint
│
├── reservations/                         # Core Django application
│   ├── __init__.py
│   ├── apps.py                           # AppConfig metadata (ReservationsConfig)
│   ├── models.py                         # Customer and Reservation database models
│   ├── forms.py                          # Server-side customer and admin forms
│   ├── services.py                       # Domain logic, conflict checks, search, dashboard aggregates
│   ├── views.py                          # Customer and protected administrator views
│   ├── urls.py                           # App URL routes (namespace: "reservations")
│   ├── admin.py                          # Django built-in Admin registrations
│   ├── tests.py                          # 24 automated unit and integration tests
│   └── migrations/
│       ├── __init__.py
│       └── 0001_initial.py               # Initial database schema migration
│
├── templates/                            # Django HTML templates
│   ├── base.html                         # Master HTML5 layout shell
│   ├── home.html                         # VELORA homepage
│   ├── partials/
│   │   ├── _navbar.html                  # Sticky navigation bar with VELORA wordmark
│   │   ├── _footer.html                  # Footer with VELORA wordmark, tagline, hours, and contact details
│   │   └── _messages.html                # Dismissible Django flash alerts
│   ├── reservations/
│   │   ├── reservation.html              # Online booking form page
│   │   ├── confirmation.html             # Booking confirmation & cancellation page
│   │   └── lookup.html                   # Returning guest lookup page
│   └── admin_dashboard/
│       ├── base_admin.html               # Protected administrator sidebar layout
│       ├── login.html                    # Staff login page
│       ├── dashboard.html                # Admin summary overview & recent reservations
│       ├── manage_bookings.html          # Searchable/filterable bookings table with actions
│       └── reservation_detail.html       # Single booking details, conflict warning & controls
│
└── static/                               # Static assets served via {% static %}
    ├── css/style.css                     # VELORA fine-dining design system & responsive breakpoints
    ├── js/main.js                        # Copy reference, two-step confirmation guard, submit lock
    └── images/
        ├── hero-dining-room.jpg          # Homepage hero dining room photo
        ├── culinary-craft.jpg            # Kitchen & plated dish photo
        └── private-salon.jpg             # Dining room setting photo
```

---

## Quick Daily Commands

Once the project is already set up on your machine, use these commands in **Windows PowerShell** from the project root directory to start working right away:

```powershell
# Activate virtual environment
.\.venv\Scripts\Activate.ps1

# Check Django configuration
python manage.py check

# Run all tests
python manage.py test

# Start the development server
python manage.py runserver
```

---

## First-Time Setup Guide (Windows PowerShell)

Follow these steps in order if you are setting up the project for the very first time on Windows.

### Starting Out — Open the Project Folder

Navigate to your local project directory and open it in VS Code (adjust the path if you saved the project in a different folder):

```powershell
# Example project directory: D:\Projects\The-Alder-Room\
cd D:\Projects\The-Alder-Room
code .
```

### Step 1 – Check Python

Confirm Python 3.11 or newer is installed and available on your system `PATH`:

```powershell
python --version
```

### Step 2 – Create Virtual Environment

Create an isolated `.venv` environment inside the project folder so dependencies stay separate from your global Python installation:

```powershell
python -m venv .venv
```

### Step 3 – Activate Virtual Environment

```powershell
.\.venv\Scripts\Activate.ps1
```

Your PowerShell prompt will now begin with `(.venv)`.

> **PowerShell Execution Policy Note**: If Windows displays *"running scripts is disabled on this system"*, run the following command once, then rerun Step 3:
> ```powershell
> Set-ExecutionPolicy -Scope CurrentUser RemoteSigned
> ```

### Step 4 – Install Dependencies

Install Django and its core dependencies listed in `requirements.txt`:

```powershell
pip install -r requirements.txt
```

### Step 5 – Configure Environment Variables

Create a `.env` file in the root directory using `.env.example` as your reference:

```powershell
Copy-Item .env.example .env
```

Generate a new cryptographic secret key using Django's built-in utility:

```powershell
python -c "from django.core.management.utils import get_random_secret_key; print(get_random_secret_key())"
```

Open `.env` and configure it for local testing:

```env
DJANGO_SECRET_KEY=your_generated_secret_key
DJANGO_DEBUG=True
DJANGO_ALLOWED_HOSTS=localhost,127.0.0.1
DJANGO_CSRF_TRUSTED_ORIGINS=http://localhost:8000
DJANGO_TIME_ZONE=Asia/Kolkata
```

> **Security Reminder**: Replace `your_generated_secret_key` with the random key you generated above. **Never commit `.env` to GitHub** (`.env` is already listed in `.gitignore`).

### Step 6 – Initialize the Database

Apply all migrations to create `db.sqlite3` along with Django's auth/session/admin tables and the `Customer` and `Reservation` tables:

```powershell
python manage.py migrate
```

Create your administrator (superuser) account:

```powershell
python manage.py createsuperuser
```

Enter your username, email address, and password when prompted. You will use these credentials to log in to `/dashboard/login/` and `/admin/`.

### Step 7 – Run the Application

Start the local Django development server:

```powershell
python manage.py runserver
```

Once running, open any of these URLs in your browser:
- **Customer Homepage**: `http://127.0.0.1:8000/` (or `http://localhost:8000/`)
- **Online Reservation Form**: `http://127.0.0.1:8000/reserve/`
- **Guest Booking Lookup**: `http://127.0.0.1:8000/manage-booking/`
- **Admin Dashboard Login**: `http://127.0.0.1:8000/dashboard/login/`
- **Django Built-in Admin**: `http://127.0.0.1:8000/admin/`

### Step 8 – Test Everything Locally

Run Django's system check, verify there are no unmigrated model changes, and run the complete automated test suite:

```powershell
python manage.py check
python manage.py makemigrations --check --dry-run
python manage.py test reservations --verbosity=2
```

Expected results:
- `System check identified no issues (0 silenced).`
- `No changes detected`
- `Ran 24 tests ... OK`

---

## Environment Variables & Configuration

`restaurant_booking/settings.py` automatically loads a local `.env` file (without overriding variables already set in the OS environment) and enforces secure defaults so the application never ships hardcoded production secrets.

| Variable | Format | Secure Default | Description |
| :--- | :--- | :--- | :--- |
| `DJANGO_SECRET_KEY` | Random high-entropy string | Required when `DJANGO_DEBUG=False` | Signs sessions, CSRF tokens, and cryptographic hashes. Missing key raises `ImproperlyConfigured` in production mode (`DJANGO_DEBUG=False`). |
| `DJANGO_DEBUG` | Boolean (`True`/`False`, `1`/`0`, `yes`/`no`) | `False` | Enables detailed debug pages and local static serving (`True` locally, `False` in production). |
| `DJANGO_ALLOWED_HOSTS` | Comma-separated hostnames | `127.0.0.1,localhost` | Hostnames/domains Django is permitted to serve. |
| `DJANGO_CSRF_TRUSTED_ORIGINS` | Comma-separated origins with scheme (`http://` or `https://`) | *(empty)* | Trusted origins permitted to submit CSRF-protected POST forms. |
| `DJANGO_TIME_ZONE` | IANA time zone name | `UTC` | Time zone used by Django (e.g. `Asia/Kolkata`, `UTC`, `America/Los_Angeles`). |

**Production Deployment Guidance**:
Set these variables directly in your hosting platform's environment/secrets manager (never commit a `.env` file) with `DJANGO_DEBUG=False`, a freshly generated `DJANGO_SECRET_KEY`, and your production domains in `DJANGO_ALLOWED_HOSTS` and `DJANGO_CSRF_TRUSTED_ORIGINS`. When `DJANGO_DEBUG=False`, Django automatically enables `SESSION_COOKIE_SECURE`, `CSRF_COOKIE_SECURE`, `SECURE_CONTENT_TYPE_NOSNIFF`, and `X_FRAME_OPTIONS = "DENY"`.

---

## Key Application Routes

| Route | Access | Purpose |
| :--- | :--- | :--- |
| `/` | Public | VELORA restaurant homepage |
| `/reserve/` | Public | Table reservation request form |
| `/manage-booking/` | Public | Look up an existing booking by reference and email |
| `/confirmation/<booking_reference>/` | Public | Booking confirmation details and status |
| `/confirmation/<booking_reference>/cancel/` | Public (`POST`) | Customer self-cancellation under simple rules |
| `/dashboard/login/` | Public | Staff administrator login |
| `/dashboard/logout/` | `POST` | Staff administrator sign out |
| `/dashboard/` | Staff (`is_staff=True`) | Reservation totals, status counts, quick search, recent bookings |
| `/dashboard/bookings/` | Staff (`is_staff=True`) | Searchable/filterable booking list with inline table & status controls |
| `/dashboard/bookings/<pk>/` | Staff (`is_staff=True`) | Full reservation details, conflict warning banner, table & status forms |
| `/dashboard/bookings/<pk>/status/` | Staff (`POST`) | Approve, reject, or cancel a reservation (with conflict checking) |
| `/dashboard/bookings/<pk>/table/` | Staff (`POST`) | Manually assign or clear a table number (with conflict checking if confirmed) |
| `/admin/` | Staff (`is_staff=True`) | Built-in Django database administration panel |

---

## Automated Testing

The test suite in `reservations/tests.py` contains **24 automated tests** across three `TestCase` classes using Django's isolated in-memory SQLite test database:
- **`CustomerReservationTests` (11 tests)**: Homepage rendering (VELORA branding & tagline), booking form loading, valid booking submission and confirmation redirect, unique booking reference generation, missing required fields, invalid email rejection, past booking date rejection, guest count `< 1` rejection, session-verified cancellation, email-verified cancellation, and booking lookup.
- **`AdminDashboardAndConflictTests` (10 tests)**: Anonymous redirect to login, `403 Forbidden` for authenticated non-staff users, anonymous POST protection, dashboard counts and list view, search by customer name and booking reference, Approve/Reject/Cancel transitions, conflict blocking when confirming an occupied table, conflict blocking when reassigning a confirmed booking onto an occupied table, safe model `clean()` handling when date/time are unset, and preserving `next` redirects across failed login attempts.
- **`SettingsEnvironmentConfigTests` (3 tests)**: Strict boolean parsing for `DJANGO_DEBUG`, comma-separated parsing/deduplication for `DJANGO_ALLOWED_HOSTS` and `DJANGO_CSRF_TRUSTED_ORIGINS`, and production enforcement of `DJANGO_SECRET_KEY`.

---

## Common Troubleshooting

- **`ModuleNotFoundError: No module named 'django'`**: Make sure your virtual environment is activated (`.\.venv\Scripts\Activate.ps1`) and you ran `pip install -r requirements.txt`.
- **`ImproperlyConfigured: DJANGO_SECRET_KEY environment variable is required when DJANGO_DEBUG is False`**: Create `.env` from `.env.example` with `DJANGO_DEBUG=True` for local development, or set a valid `DJANGO_SECRET_KEY` environment variable.
- **`OperationalError: no such table: reservations_reservation`**: Run `python manage.py migrate` to initialize `db.sqlite3`.
- **`403 Forbidden` when visiting `/dashboard/`**: Sign in with a staff/superuser account created via `python manage.py createsuperuser`.
- **`CSRF verification failed`**: Confirm the URL origin you are opening (for example, `http://localhost:8000` or `http://127.0.0.1:8000`) is included in `DJANGO_CSRF_TRUSTED_ORIGINS` in `.env`.

---

## Full Technical Documentation

For a deep, line-by-line walkthrough of the architecture diagrams, ER schema, request sequence diagrams, every Python file/class/function, imported libraries, HTML templates, CSS design tokens, and testing reference, read **[DOCUMENTATION.md](DOCUMENTATION.md)**.

---

## Scope & Limitations

Per the project requirements specification, this application intentionally focuses on the core table reservation workflow:
- No online payments or deposits
- No OTP verification or automated email/SMS notifications
- No real-time floor-plan availability map or automated table assignment (table numbers are assigned manually by staff)
- Conflict checking verifies exact matching `(booking_date, booking_time, table_number)` against already `Confirmed` reservations
