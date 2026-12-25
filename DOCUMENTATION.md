# Technical Documentation — Restaurant Table Reservation System

Welcome to the complete developer guide for **VELORA — Restaurant Table Reservation System** (*"Where Every Meal Becomes a Memory."*). This document has been audited directly against the implemented codebase so any developer—including someone learning Django for the first time—can understand every folder, file, class, function, import, model, template, workflow, and test independently.

---

## 1. Project Introduction

### What the Application Does
The Restaurant Table Reservation System is a server-rendered **Python / Django** web application with two core experiences:

1. **Customer Experience**: Guests browse essential restaurant information, submit a table reservation request, immediately receive a unique human-readable booking reference (for example, `VEL-20261215-7K4M`), review their booking confirmation, look up an existing booking later by reference and email, and cancel an upcoming reservation under simple, documented rules.
2. **Administrator Experience**: Authenticated staff users (`is_staff=True`) log in securely, view reservation totals and per-status counts, search bookings by customer name or booking reference, filter by status, inspect complete reservation details, assign or clear table numbers manually, and approve, reject, or cancel bookings while preventing same-table/same-time booking conflicts.

### Objectives (from `Restaurant_Table_Reservation_System_Requirements.pdf`)
- Accept online table reservation requests from customers.
- Store customer and reservation records relationally in SQLite using Django's ORM.
- Protect reservation management behind Django's built-in authentication system.
- Enforce server-side input validation and basic table-time conflict detection.
- Deliver a clean, responsive user interface built with HTML5, Bootstrap 5, custom CSS3, and Django Templates.

### Verified Technology Stack
| Layer | Technology | Version / Source | Role |
| :--- | :--- | :--- | :--- |
| Language | Python | 3.11–3.14 | Backend application logic |
| Web Framework | Django | `>=5.2,<5.3` LTS (`requirements.txt`) | Routing, middleware, views, forms, ORM, authentication, templates, admin |
| Production WSGI Server | Gunicorn | `>=23.0,<24.0` (`Procfile`) | Serves the Django app in production behind a reverse proxy |
| Static Asset Serving | WhiteNoise | `>=6.8,<7.0` (`CompressedManifestStaticFilesStorage`) | Serves compressed, cache-busted static files directly from Django |
| Database | SQLite3 / PostgreSQL (optional) | `db.sqlite3` locally; `dj-database-url>=2.3,<3.0` (`DATABASE_URL`) in production | Relational database managed by Django migrations (`psycopg[binary]` optional) |
| Server Templates | HTML5 + Django Templates | Built into Django | Server-rendered semantic HTML with template inheritance & auto-escaping |
| Styling | Bootstrap 5.3.3 + Custom CSS3 | jsDelivr CDN + `static/css/style.css` | Responsive 12-column grid/utilities + bespoke fine-dining visual design |
| Typography | Google Fonts | `Cormorant Garamond`, `Plus Jakarta Sans`, `JetBrains Mono` | Display serif headings, readable sans body copy, monospace booking codes |
| Client Scripting | Vanilla JavaScript | `static/js/main.js` | Copy booking reference, two-step confirmation guard, double-submit lock |

### Application Scope, Assumptions & Limitations
Per Section 11 of the specification, the following items are **intentionally excluded**:
- Online payments or deposits
- OTP verification
- Automated email or SMS notifications
- Real-time floor-plan seating maps or automatic table assignment

**Documented Business-Rule Assumptions**:
1. **Simple Customer Cancellation Rules**: A customer may cancel a booking only if its status is `Pending` or `Confirmed` **and** its `booking_date` is today or in the future (`booking_date >= timezone.localdate()`). Already `Rejected`, already `Cancelled`, or past-date reservations cannot be cancelled online. If the visitor is not in the same browser session that created or looked up the reservation, they must enter the exact booking email address to verify ownership.
2. **Basic Table-Time Conflict Rule**: A conflict occurs when another `Confirmed` reservation already occupies the exact same `(booking_date, booking_time, table_number)`. No dining-duration overlap math or per-table seat-capacity model is invented beyond the specification.
3. **Service Hours**: Opening hours displayed on the homepage and footer are informational restaurant details; the reservation form validates required fields and rejects past dates without locking out custom booking times.

---

## 2. Architecture Overview

Django uses the **MVT (Model–View–Template)** pattern. To keep code clean and easy for beginners to trace, this project adds a focused **Service Layer (`reservations/services.py`)**:

- **Models (`models.py`)** define database tables, relationships, and model-level validation.
- **Services (`services.py`)** hold reusable business rules (reference generation, atomic record creation, conflict checks, status updates, search queries, and dashboard aggregates).
- **Forms (`forms.py`)** handle HTML input parsing, normalization, and server-side field validation.
- **Views (`views.py`)** coordinate HTTP requests: verify HTTP methods and staff permissions, invoke forms and services, attach flash messages, and return rendered templates or redirects.
- **Templates (`templates/`)** render escaped HTML from view context dictionaries.

### How an HTTP Request Moves Through the Application
1. **Browser** sends an HTTP `GET` or `POST` request (e.g., `POST /reserve/`).
2. **Django Middleware (`restaurant_booking/settings.py`)** processes the request in order: security headers (`SecurityMiddleware`), compressed static file serving (`WhiteNoiseMiddleware`), session loading (`request.session`), URL normalization, CSRF verification (`CsrfViewMiddleware`), user loading (`request.user`), flash messages, and clickjacking protection.
3. **Root URL Router (`restaurant_booking/urls.py`)** sends `/admin/...` to Django's built-in admin site (`reservations/admin.py`) and delegates all other paths to `reservations/urls.py`.
4. **App URL Router (`reservations/urls.py`)** matches the URL pattern (capturing path parameters like `<str:booking_reference>` or `<int:pk>`) and invokes the corresponding view function in `reservations/views.py`.
5. **View (`reservations/views.py`)** validates HTTP method and staff access (`@_staff_required`), binds incoming data to a form in `reservations/forms.py`, and delegates database reads/writes and business rules to `reservations/services.py`.
6. **Models & ORM (`reservations/models.py`)** translate Python calls into parameterized SQL statements executed against SQLite (`db.sqlite3`). Note that `Reservation.save()` calls `services.generate_booking_reference()` if a reference is missing, and `Reservation.clean()` calls `services.find_table_conflict()` when validating confirmed records.
7. **Templates (`templates/`)** render HTML by combining `base.html`, optional `admin_dashboard/base_admin.html`, partials (`_navbar.html`, `_footer.html`, `_messages.html`), and the page template.
8. **Static Assets (`static/`)** supply `/static/css/style.css`, `/static/js/main.js`, and `/static/images/*.jpg`.

### System Architecture Diagram

```mermaid
flowchart LR
    Browser["Browser<br/>(HTML5 / Bootstrap 5 / main.js)"]
    Middleware["Django Middleware<br/>(Security, WhiteNoise, Session, CSRF, Auth, Messages)"]
    RootURL["restaurant_booking/urls.py"]
    DjangoAdmin["Django Admin (/admin/)<br/>reservations/admin.py"]
    AppURL["reservations/urls.py<br/>(namespace: reservations)"]
    Views["reservations/views.py<br/>(12 views + @_staff_required)"]
    Forms["reservations/forms.py<br/>(4 Form classes)"]
    Services["reservations/services.py<br/>(Business rules & ORM queries)"]
    Models["reservations/models.py<br/>(Customer & Reservation)"]
    SQLite[("SQLite3<br/>db.sqlite3")]
    Templates["templates/<br/>(13 Django HTML Templates)"]
    Static["static/<br/>(style.css, main.js, 3 images)"]

    Browser -->|"HTTP GET / POST"| Middleware
    Middleware --> RootURL
    RootURL -->|"/admin/..."| DjangoAdmin
    RootURL -->|"All app routes"| AppURL
    DjangoAdmin -->|"Model CRUD & clean()"| Models
    AppURL --> Views
    Views -->|"Validate & normalize POST"| Forms
    Views -->|"Execute domain rules"| Services
    Services -->|"ORM queries & saves"| Models
    Models -.->|"save() ref gen & clean() conflict check"| Services
    Models <-->|"Parameterized SQL"| SQLite
    Views -->|"Context dict"| Templates
    Templates -->|"Escaped HTML / 302 Redirect"| Browser
    Browser -->|"GET /static/..."| Static
```

### Reservation Status Lifecycle Diagram

```mermaid
stateDiagram-v2
    [*] --> Pending : Customer submits /reserve/
    Pending --> Confirmed : Staff approves (conflict check passes)
    Pending --> Rejected : Staff rejects
    Pending --> Cancelled : Customer cancels (future/today) OR Staff cancels
    Confirmed --> Cancelled : Customer cancels (future/today) OR Staff cancels
    Confirmed --> Rejected : Staff changes status to Rejected
    Rejected --> Confirmed : Staff approves (conflict check passes)
    Rejected --> Cancelled : Staff cancels
    Cancelled --> Confirmed : Staff re-approves (conflict check passes)
    Cancelled --> Rejected : Staff marks Rejected
```

> **Note for Developers**: Customers can only transition a booking from `Pending` or `Confirmed` to `Cancelled` (and only when `booking_date >= today`). Staff administrators can change any reservation to `Confirmed` (subject to table conflict checks), `Rejected`, or `Cancelled` from the management views.

---

## 3. Complete Verified Folder & File Structure

Every file listed below has been verified directly against the repository:

```text
.
├── manage.py                                 # Django CLI entry point (runserver, migrate, check, test, createsuperuser)
├── Procfile                                  # Production Gunicorn process definition (web: gunicorn ...)
├── requirements.txt                          # Python dependencies: Django 5.2 LTS, gunicorn, whitenoise, dj-database-url
├── .env.example                              # Safe environment variable template (contains NO real secrets)
├── .gitignore                                # Excludes __pycache__, .venv, db.sqlite3, staticfiles, .env, node_modules
├── README.md                                 # Quick overview and startup instructions
├── DOCUMENTATION.md                          # Complete technical documentation (this file)
├── db.sqlite3                                # SQLite database file (created/updated by `manage.py migrate`; git-ignored)
│
├── restaurant_booking/                       # Main Django project configuration package
│   ├── __init__.py                           # Marks directory as a Python package
│   ├── settings.py                           # Environment parsing, apps, middleware, SQLite DB, templates, static, security
│   ├── urls.py                               # Root URL configuration (/admin/ and reservations app)
│   ├── asgi.py                               # ASGI application callable for async servers (e.g. Uvicorn, Daphne)
│   └── wsgi.py                               # WSGI application callable for traditional servers (e.g. Gunicorn)
│
├── reservations/                             # Core Django application
│   ├── __init__.py                           # Marks directory as a Python package
│   ├── apps.py                               # ReservationsConfig (AppConfig metadata)
│   ├── models.py                             # Customer and Reservation ORM models + clean()/save() hooks
│   ├── forms.py                              # ReservationRequestForm, BookingLookupForm, TableAssignmentForm, AdminLoginForm
│   ├── services.py                           # Booking reference generator, conflict checks, atomic booking creation, search
│   ├── views.py                              # 6 helper/decorator functions + 12 customer & staff view functions
│   ├── urls.py                               # 12 app-level URL routes under app_name = "reservations"
│   ├── admin.py                              # CustomerAdmin and ReservationAdmin registrations for /admin/
│   ├── tests.py                              # 3 TestCase classes containing 24 automated unit & integration tests
│   └── migrations/
│       ├── __init__.py                       # Marks migrations folder as a Python package
│       └── 0001_initial.py                   # Initial schema migration creating Customer, Reservation, and composite index
│
├── templates/                                # Server-rendered Django HTML templates (13 files)
│   ├── base.html                             # Master HTML5 layout shell (Google Fonts, Bootstrap 5.3.3, style.css, main.js)
│   ├── home.html                             # Restaurant homepage (hero, info strip, kitchen story, 3-step booking guide)
│   ├── partials/
│   │   ├── _navbar.html                      # Sticky 3-zone top navigation bar with mobile collapse drawer
│   │   ├── _footer.html                      # Restaurant address, service hours, host desk contact, admin link
│   │   └── _messages.html                    # Dismissible custom .alder-alert flash messages for Django messages framework
│   ├── reservations/
│   │   ├── reservation.html                  # Two-column booking form (Guest Details + Booking Details + Dining Notes)
│   │   ├── confirmation.html                 # Confirmation receipt, copyable reference, next steps, customer cancellation form
│   │   └── lookup.html                       # Returning guest lookup form (booking reference + email)
│   └── admin_dashboard/
│       ├── base_admin.html                   # Protected admin shell (sidebar + topbar + content area; extends base.html)
│       ├── login.html                        # Staff administrator login form (extends base.html)
│       ├── dashboard.html                    # 5 clickable summary stat cards, quick search, recent 8 bookings table
│       ├── manage_bookings.html              # Search bar, 5 status filter tabs, inline table assignment & status actions
│       └── reservation_detail.html           # Full single-booking view, proactive conflict alert, table & status controls
│
└── static/                                   # Static files served at /static/ via {% static %}
    ├── css/
    │   └── style.css                         # Fine-dining design tokens (:root), bespoke buttons/alerts/cards/admin layout
    ├── js/
    │   └── main.js                           # Progressive JS: copy reference, two-step confirm guard, double-submit lock
    └── images/
        ├── hero-dining-room.jpg              # Homepage hero dining room photograph
        ├── culinary-craft.jpg                # Homepage "The Kitchen" editorial photograph
        └── private-salon.jpg                 # Homepage "How Reservations Work" editorial photograph
```

> **Note**: This repository is a clean, standalone **Python / Django** application. All leftover AI Studio / React / Vite wrapper files have been removed so only Django files (`manage.py`, `requirements.txt`, `Procfile`, `restaurant_booking/`, `reservations/`, `templates/`, and `static/`) remain.

---

## 4. Database Architecture & Migrations

The database uses **SQLite3** (`db.sqlite3`) via Django's built-in ORM. Two custom tables (`reservations_customer` and `reservations_reservation`) store application data, alongside Django's built-in `auth_*`, `django_session`, `django_content_type`, and `django_admin_log` tables.

### Entity Relationship Diagram

```mermaid
erDiagram
    CUSTOMER ||--o{ RESERVATION : "has many (related_name='reservations')"

    CUSTOMER {
        bigint id PK "BigAutoField primary key"
        varchar_120 customer_name "Guest full name"
        varchar_254 email "Validated email address"
        varchar_30 phone "Contact phone number"
    }

    RESERVATION {
        bigint id PK "BigAutoField primary key"
        varchar_24 booking_reference UK "Indexed unique code e.g. VEL-20261215-7K4M"
        bigint customer_id FK "ForeignKey(Customer, on_delete=CASCADE)"
        date booking_date "Indexed requested dining date"
        time booking_time "Requested arrival time"
        int guests "PositiveIntegerField >= 1"
        int table_number "Nullable PositiveIntegerField >= 1"
        text special_request "Optional guest notes (blank=True)"
        varchar_20 status "Indexed: Pending | Confirmed | Rejected | Cancelled"
        datetime created_at "auto_now_add=True timezone-aware timestamp"
    }
```

### Model 1: `Customer` (`reservations/models.py`)
| Field | Django Field Type | Exact Options / Constraints | Purpose |
| :--- | :--- | :--- | :--- |
| `id` | `BigAutoField` (auto-created) | `primary_key=True` (via `DEFAULT_AUTO_FIELD`) | Unique numeric customer record ID |
| `customer_name` | `CharField` | `max_length=120`, `verbose_name="Customer Name"` | Customer's full name |
| `email` | `EmailField` | `max_length=254` (Django default), `verbose_name="Email Address"` | Customer's email address (used for booking lookup & cancellation verification) |
| `phone` | `CharField` | `max_length=30`, `verbose_name="Phone Number"` | Contact telephone number |

**`Customer.Meta`**:
- `ordering = ["customer_name"]` — Sorts customers alphabetically by name by default.
- `verbose_name = "Customer"` / `verbose_name_plural = "Customers"` — Human-readable labels in Django Admin.

### Model 2: `Reservation` (`reservations/models.py`)
| Field | Django Field Type | Exact Options / Constraints | Purpose |
| :--- | :--- | :--- | :--- |
| `id` | `BigAutoField` (auto-created) | `primary_key=True` | Unique numeric reservation record ID |
| `booking_reference` | `CharField` | `max_length=24`, `unique=True`, `editable=False`, `db_index=True`, `verbose_name="Booking Reference"` | Unique readable code generated automatically on save (`VEL-YYYYMMDD-XXXX`) |
| `customer` | `ForeignKey` | `Customer`, `on_delete=models.CASCADE`, `related_name="reservations"`, `verbose_name="Customer"` | Many-to-one link to `Customer`; deleting a customer deletes their reservations; `customer.reservations.all()` fetches all bookings for that customer |
| `booking_date` | `DateField` | `db_index=True`, `verbose_name="Booking Date"` | Requested dining date |
| `booking_time` | `TimeField` | Required, `verbose_name="Booking Time"` | Requested dining arrival time |
| `guests` | `PositiveIntegerField` | `validators=[MinValueValidator(1)]`, `verbose_name="Number of Guests"` | Party size (must be at least 1) |
| `table_number` | `PositiveIntegerField` | `null=True`, `blank=True`, `validators=[MinValueValidator(1)]`, `verbose_name="Assigned Table Number"` | Manually assigned dining table number (optional initially) |
| `special_request` | `TextField` | `blank=True`, `verbose_name="Special Request"` | Optional dietary, celebration, or seating notes |
| `status` | `CharField` | `max_length=20`, `choices=Status.choices`, `default=Status.PENDING`, `db_index=True`, `verbose_name="Status"` | Lifecycle status: `Pending`, `Confirmed`, `Rejected`, or `Cancelled` |
| `created_at` | `DateTimeField` | `auto_now_add=True`, `verbose_name="Created At"` | Timestamp automatically recorded when the row is first inserted (stored in UTC when `USE_TZ=True`, rendered in `TIME_ZONE`) |

**`Reservation.Meta`**:
- `ordering = ["-created_at"]` — Newest submissions always appear first in dashboards, search results, and Django Admin.
- `indexes = [models.Index(fields=["booking_date", "booking_time", "table_number"], name="res_date_time_table_idx")]` — Composite database index that accelerates `find_table_conflict()` lookups.

### Understanding `reservations/migrations/0001_initial.py`
A **Django migration** is a version-controlled Python blueprint of database schema changes. `0001_initial.py` defines a single `Migration` class (`initial = True`, `dependencies = []`) whose `operations` list contains two `migrations.CreateModel` steps (`Customer` first, then `Reservation` referencing `reservations.customer`). Running `python manage.py migrate` translates these Python operations into SQL `CREATE TABLE` and `CREATE INDEX` statements inside `db.sqlite3`.

---

## 5. Complete URL Routing & Request Flows

### How URL Namespacing Works
In `restaurant_booking/urls.py`, all app URLs are mounted at the root (`path("", include("reservations.urls"))`). In `reservations/urls.py`, setting `app_name = "reservations"` prefixes every URL name with `reservations:` (for example, `reservations:reserve` or `reservations:confirmation`). Views use `reverse("reservations:...")` and templates use `{% url 'reservations:...' %}` so URLs are never hardcoded in multiple places.

### Complete Verified URL Table (13 Routes)

| URL Pattern | URL Name | Target View | HTTP Method(s) | Access Requirement | Purpose & Response |
| :--- | :--- | :--- | :--- | :--- | :--- |
| `/` | `reservations:home` | `views.home` | `GET` | Public | Renders `home.html` with restaurant overview & CTA |
| `/reserve/` | `reservations:reserve` | `views.create_reservation` | `GET`, `POST` | Public | Shows empty booking form (`GET`) or validates, creates `Customer` + `Reservation`, and redirects (`POST`) |
| `/manage-booking/` | `reservations:lookup_booking` | `views.lookup_booking` | `GET`, `POST` | Public | Lets guests look up a booking by reference + email |
| `/confirmation/<str:booking_reference>/` | `reservations:confirmation` | `views.booking_confirmation` | `GET` | Public | Displays booking reference, details, status, and cancel controls (`404` if reference does not exist) |
| `/confirmation/<str:booking_reference>/cancel/` | `reservations:cancel_booking` | `views.cancel_booking` | `POST` | Public (session or email verified) | Cancels booking if rules pass and redirects back to confirmation page |
| `/dashboard/login/` | `reservations:admin_login` | `views.admin_login` | `GET`, `POST` | Public | Authenticates staff users (`is_staff=True`) via `AdminLoginForm` |
| `/dashboard/logout/` | `reservations:admin_logout` | `views.admin_logout` | `POST` | Any active session (POST + CSRF) | Calls Django `logout(request)` and redirects to `/` |
| `/dashboard/` | `reservations:admin_dashboard` | `views.admin_dashboard` | `GET` | Staff (`@_staff_required`) | Displays 5 status summary counts, quick search, and latest 8 bookings |
| `/dashboard/bookings/` | `reservations:manage_bookings` | `views.manage_bookings` | `GET` | Staff (`@_staff_required`) | Lists all bookings with `?q=` search, `?status=` filter, inline table assignment, and status buttons |
| `/dashboard/bookings/<int:pk>/` | `reservations:reservation_detail` | `views.reservation_detail` | `GET` | Staff (`@_staff_required`) | Displays complete record details, proactive conflict banner, table form, and status actions |
| `/dashboard/bookings/<int:pk>/status/` | `reservations:update_booking_status` | `views.update_booking_status` | `POST` | Staff (`@_staff_required`) | Updates status (and optional `table_number`) with conflict checking before `Confirmed` |
| `/dashboard/bookings/<int:pk>/table/` | `reservations:assign_booking_table` | `views.assign_booking_table` | `POST` | Staff (`@_staff_required`) | Assigns or clears `table_number` with conflict checking if booking is already `Confirmed` |
| `/admin/` | `admin:index` | Django built-in Admin | `GET`, `POST` | Staff (`is_staff=True`) | Built-in Django database administration interface for `Customer` and `Reservation` |

### Request Flow 1: Customer Reservation & Confirmation (Post/Redirect/Get Pattern)

```mermaid
sequenceDiagram
    actor Guest
    participant View as views.create_reservation
    participant Form as ReservationRequestForm
    participant Svc as services.create_reservation_record
    participant Model as Reservation.save()
    participant DB as SQLite

    Guest->>View: GET /reserve/
    View-->>Guest: 200 OK (reservations/reservation.html)
    Guest->>View: POST /reserve/ (CSRF + form fields)
    View->>Form: ReservationRequestForm(request.POST).is_valid()
    alt Validation Fails
        Form-->>View: Field errors (e.g. past date, guests < 1, invalid email/phone)
        View-->>Guest: 200 OK (re-renders form with error banner & field messages)
    else Validation Succeeds
        View->>Svc: create_reservation_record(form.cleaned_data)
        Note over Svc,DB: Wrapped in @transaction.atomic
        Svc->>DB: INSERT Customer
        Svc->>Model: Reservation.objects.create(status="Pending", ...)
        Model->>Svc: generate_booking_reference(booking_date)
        Svc->>DB: Check booking_reference uniqueness
        Model->>DB: INSERT Reservation
        Svc-->>View: Saved Reservation
        View->>View: _remember_verified_reference(request, ref)
        View-->>Guest: 302 Redirect -> /confirmation/<booking_reference>/
        Guest->>View: GET /confirmation/<booking_reference>/
        View-->>Guest: 200 OK (reservations/confirmation.html)
    end
```

### Request Flow 2: Guest Lookup & Reservation Cancellation

```mermaid
sequenceDiagram
    actor Guest
    participant Lookup as views.lookup_booking
    participant Cancel as views.cancel_booking
    participant Svc as reservations/services.py
    participant DB as SQLite

    Guest->>Lookup: POST /manage-booking/ (booking_reference + email)
    Lookup->>Svc: find_reservation_for_lookup(ref, email)
    Svc->>DB: SELECT Reservation JOIN Customer (case-insensitive)
    alt Match Found
        Lookup->>Lookup: _remember_verified_reference(request, ref)
        Lookup-->>Guest: 302 Redirect -> /confirmation/<ref>/
    else No Match
        Lookup-->>Guest: 200 OK with error flash message
    end

    Guest->>Cancel: POST /confirmation/<ref>/cancel/ (CSRF + optional verification_email)
    Cancel->>Svc: cancel_reservation_by_customer(reservation, email, is_verified)
    alt Rule Violation (Cancelled / Rejected / Past Date / Email Mismatch)
        Svc-->>Cancel: Raises ReservationActionError
        Cancel-->>Guest: 302 Redirect to confirmation with error flash message
    else Rules Satisfied
        Svc->>DB: UPDATE status = "Cancelled"
        Cancel-->>Guest: 302 Redirect to confirmation with success flash message
    end
```

### Request Flow 3: Administrator Approval & Table Conflict Check

```mermaid
sequenceDiagram
    actor Admin as Staff User
    participant View as views.update_booking_status
    participant Svc as services.update_reservation_status
    participant DB as SQLite

    Admin->>View: POST /dashboard/bookings/<pk>/status/ (status="Confirmed", optional table_number, next)
    View->>View: @_staff_required verifies login & user.is_staff
    opt table_number present in POST
        View->>View: Validate with TableAssignmentForm(request.POST)
    end
    View->>Svc: update_reservation_status(reservation, "Confirmed", ...)
    Svc->>Svc: _ensure_no_table_conflict() -> find_table_conflict()
    Svc->>DB: SELECT Confirmed booking with same (date, time, table_number) excluding pk
    alt Conflict Exists
        Svc-->>View: Raises BookingConflictError
        View-->>Admin: 302 Redirect to safe next URL with conflict error banner
    else No Conflict
        Svc->>DB: UPDATE status = "Confirmed" (and table_number if provided)
        View-->>Admin: 302 Redirect to safe next URL with success banner
    end
```

### Request Flow 4: Administrator Manual Table Assignment

```mermaid
sequenceDiagram
    actor Admin as Staff User
    participant View as views.assign_booking_table
    participant Form as TableAssignmentForm
    participant Svc as services.assign_reservation_table
    participant DB as SQLite

    Admin->>View: POST /dashboard/bookings/<pk>/table/ (table_number or blank, next)
    View->>View: @_staff_required verifies login & user.is_staff
    View->>Form: TableAssignmentForm(request.POST).is_valid()
    alt Invalid Number (e.g. 0, -2, text)
        View-->>Admin: 302 Redirect with error message
    else Valid Integer or Blank (None)
        View->>Svc: assign_reservation_table(reservation, table_number)
        opt reservation.status == "Confirmed" and table_number is not None
            Svc->>Svc: _ensure_no_table_conflict()
            Svc->>DB: Check for another Confirmed booking on same table/date/time
        end
        alt Conflict Detected
            Svc-->>View: Raises BookingConflictError
            View-->>Admin: 302 Redirect with conflict alert (table unchanged)
        else Clear
            Svc->>DB: UPDATE table_number
            View-->>Admin: 302 Redirect with success/info banner
        end
    end
```

---

## 6. File-by-File Code Walkthrough

This section explains **every Python file, constant, class, method, and function** in the project—covering *why it exists*, *how it works internally*, *where it is called*, and *how data flows through it*.

---

### 6.1 `manage.py`

- **`main()`**
  - **Why it exists**: Standard Django command-line launcher for running the dev server, applying migrations, creating superusers, and running tests.
  - **How it works internally**: Sets the `DJANGO_SETTINGS_MODULE` environment variable to `"restaurant_booking.settings"` (using `setdefault` so external overrides still work), imports Django's `execute_from_command_line`, and passes `sys.argv` to it. Raises a helpful `ImportError` if Django isn't installed in the active virtual environment.
  - **Where it is called**: Executed directly whenever you run `python manage.py <command>`.

---

### 6.2 `restaurant_booking/settings.py`

#### Module Constants
- `BASE_DIR = Path(__file__).resolve().parent.parent`: Points to the project root folder regardless of operating system (Windows/macOS/Linux).
- `RUNNING_TESTS = "test" in sys.argv`: Detects when `manage.py test` is running so the test client (which uses plain HTTP) is not blocked by production HTTPS-only cookie flags, and so automated tests can run without needing a `.env` file.
- `TRUE_VALUES = {"true", "1", "yes", "on"}` and `FALSE_VALUES = {"false", "0", "no", "off", ""}`: Normalized string sets accepted by `parse_bool_env()`.

#### Configuration Helper Functions
1. **`_load_env_file(env_path: Path) -> None`**
   - **Why it exists**: Lets developers keep local settings in a `.env` file without installing a third-party package like `python-dotenv`.
   - **How it works internally**: Checks `env_path.is_file()`; if missing, returns quietly. Otherwise reads each line, skips empty lines, `#` comments, and lines without `=`, splits on the first `=`, strips surrounding whitespace and single/double quotes, and sets `os.environ[key] = value` **only if `key not in os.environ`** (so real OS/production environment variables always take precedence over `.env`).
   - **Where it is called**: Executed at module load time via `_load_env_file(BASE_DIR / ".env")`.

2. **`parse_bool_env(name: str, default: bool = False) -> bool`**
   - **Why it exists**: Environment variables are always strings in Python (`bool("False")` would dangerously evaluate to `True`!). Strict boolean parsing prevents accidentally running `DEBUG=True` in production.
   - **How it works internally**: Reads `os.environ.get(name)`. If unset (`None`), returns `default`. Otherwise lowercases and strips the string, matching against `TRUE_VALUES` or `FALSE_VALUES`. Any typo (such as `"flase"`) immediately raises `ImproperlyConfigured`.
   - **Where it is called**: Sets `DEBUG` (default `False`) and `SECURE_SSL_REDIRECT` (default `True` when `DEBUG=False`). Unit-tested in `SettingsEnvironmentConfigTests`.

3. **`parse_csv_env(name: str, default: str = "", *, strip_trailing_slash: bool = False) -> list[str]`**
   - **Why it exists**: Django expects `ALLOWED_HOSTS` and `CSRF_TRUSTED_ORIGINS` as Python lists, whereas environment variables are single strings.
   - **How it works internally**: Splits `os.environ.get(name, default)` on commas, strips whitespace from each entry, optionally removes trailing slashes (required by Django for `CSRF_TRUSTED_ORIGINS`), discards blanks, and deduplicates while preserving order.
   - **Where it is called**: Builds `ALLOWED_HOSTS` (defaults to `"127.0.0.1,localhost"` only in dev/test; strictly required with no `*` wildcard when `DEBUG=False`) and `CSRF_TRUSTED_ORIGINS` (default `""`, `strip_trailing_slash=True`). Unit-tested in `SettingsEnvironmentConfigTests`.

4. **`resolve_secret_key(debug: bool, running_tests: bool = False) -> str`**
   - **Why it exists**: Guarantees zero hardcoded secrets in source code while remaining effortless to run during local development and tests.
   - **How it works internally**: Reads and strips `DJANGO_SECRET_KEY`. If present, returns it immediately. If absent and either `debug` or `running_tests` is `True`, generates a temporary random key via Django's `get_random_secret_key()`. If absent when `debug=False` and not running tests, raises `ImproperlyConfigured` so production cannot start insecurely.
   - **Where it is called**: Computes `SECRET_KEY` during settings initialization and is unit-tested in `SettingsEnvironmentConfigTests`.

#### Key Django Settings Blocks
- **`INSTALLED_APPS`**: Registers Django's 6 core apps (`admin`, `auth`, `contenttypes`, `sessions`, `messages`, `staticfiles`) plus `"reservations.apps.ReservationsConfig"`.
- **`MIDDLEWARE`**: Activates Django's 8-layer stack with **`WhiteNoiseMiddleware`** immediately after `SecurityMiddleware` (`SecurityMiddleware`, `WhiteNoiseMiddleware`, `SessionMiddleware`, `CommonMiddleware`, `CsrfViewMiddleware`, `AuthenticationMiddleware`, `MessageMiddleware`, `XFrameOptionsMiddleware`).
- **Production Hardening (`if not DEBUG and not RUNNING_TESTS`)**: Automatically enforces:
  - `ALLOWED_HOSTS`: must list explicit hostnames (empty list or `*` raises `ImproperlyConfigured`).
  - `SECURE_SSL_REDIRECT = parse_bool_env("DJANGO_SECURE_SSL_REDIRECT", default=True)`
  - `SECURE_PROXY_SSL_HEADER = ("HTTP_X_FORWARDED_PROTO", "https")`
  - `SESSION_COOKIE_SECURE = True` & `CSRF_COOKIE_SECURE = True`
  - `SECURE_HSTS_SECONDS = int(os.environ.get("DJANGO_SECURE_HSTS_SECONDS", "31536000"))`
  - `SECURE_HSTS_INCLUDE_SUBDOMAINS = True` & `SECURE_HSTS_PRELOAD = True`
  - `SECURE_CONTENT_TYPE_NOSNIFF = True`, `SECURE_REFERRER_POLICY = "same-origin"`, and `X_FRAME_OPTIONS = "DENY"`
- **`TEMPLATES`**: Uses `DjangoTemplates` with `DIRS = [BASE_DIR / "templates"]`, `APP_DIRS = True`, and the 4 standard context processors (`debug`, `request`, `auth`, `messages`). Having `request` in context processors is what lets templates access `request.user`, `request.resolver_match`, and `request.get_full_path`.
- **`DATABASES`**: Parses `DATABASE_URL` via `dj_database_url` (with `conn_max_age=600` and `ssl_require=True` in production) when provided; otherwise defaults to local SQLite3 at `BASE_DIR / "db.sqlite3"`.
- **`AUTH_PASSWORD_VALIDATORS`**: Enables Django's 4 built-in password strength validators (`UserAttributeSimilarityValidator`, `MinimumLengthValidator`, `CommonPasswordValidator`, `NumericPasswordValidator`).
- **Internationalization & Time Zone**: `LANGUAGE_CODE = "en-us"`, `TIME_ZONE = os.environ.get("DJANGO_TIME_ZONE", "UTC").strip() or "UTC"`, `USE_I18N = True`, `USE_TZ = True`.
- **Static Files & `STORAGES`**: `STATIC_URL = "/static/"`, `STATICFILES_DIRS = [BASE_DIR / "static"]`, `STATIC_ROOT = BASE_DIR / "staticfiles"`. Uses `whitenoise.storage.CompressedManifestStaticFilesStorage` in production (`not DEBUG and not RUNNING_TESTS`) and `StaticFilesStorage` locally/in tests.
- **Console `LOGGING`**: Sends structured timestamped logs (`[{asctime}] {levelname} {name}: {message}`) to stdout/stderr at `DJANGO_LOG_LEVEL` (default `INFO`, with `django.request` at `ERROR`) so deployment platforms capture runtime errors automatically.
- **Authentication Redirects**: `LOGIN_URL = "reservations:admin_login"`, `LOGIN_REDIRECT_URL = "reservations:admin_dashboard"`, `LOGOUT_REDIRECT_URL = "reservations:home"`.

---

### 6.3 `restaurant_booking/urls.py`, `wsgi.py`, and `asgi.py`

- **`restaurant_booking/urls.py`**:
  - Sets `admin.site.site_header`, `admin.site.site_title`, and `admin.site.index_title` to brand Django's built-in admin panel for **VELORA**.
  - Routes `admin/` to `admin.site.urls` and `""` to `include("reservations.urls")`.
- **`restaurant_booking/wsgi.py`**:
  - Exposes `application = get_wsgi_application()` with `DJANGO_SETTINGS_MODULE = "restaurant_booking.settings"`. Used by synchronous production servers such as Gunicorn.
- **`restaurant_booking/asgi.py`**:
  - Exposes `application = get_asgi_application()` with `DJANGO_SETTINGS_MODULE = "restaurant_booking.settings"`. Used by asynchronous servers such as Uvicorn or Daphne.

---

### 6.4 `reservations/apps.py`

- **`ReservationsConfig(AppConfig)`**:
  - **Why it exists**: Registers application metadata with Django when `"reservations.apps.ReservationsConfig"` is listed in `INSTALLED_APPS`.
  - **Attributes**: `default_auto_field = "django.db.models.BigAutoField"`, `name = "reservations"`, and `verbose_name = "Table Reservations"` (displayed as the app section heading inside `/admin/`).

---

### 6.5 `reservations/models.py`

#### `Customer(models.Model)`
- **`__str__(self) -> str`**: Returns `f"{self.customer_name} ({self.email})"`. Called automatically by Django Admin dropdowns, autocomplete fields, and Python debugging output.

#### `Reservation(models.Model)`
- **`Status(models.TextChoices)`**: Enumerates the 4 valid booking statuses (`PENDING = "Pending"`, `CONFIRMED = "Confirmed"`, `REJECTED = "Rejected"`, `CANCELLED = "Cancelled"`). Using `TextChoices` gives both `.choices` for database/form choices and `.values` for server-side membership validation.
- **`__str__(self) -> str`**: Formats `booking_time` safely (`self.booking_time.strftime("%H:%M") if self.booking_time else ""`) and returns `"{reference} — {customer_name} ({date} {time})"`.
- **`can_be_cancelled_by_customer` (`@property -> bool`)**:
  - **Why it exists**: Centralizes the customer cancellation eligibility rule so templates do not repeat date/status logic.
  - **How it works internally**: Returns `True` only if `self.status in {Status.PENDING, Status.CONFIRMED}` **and** `self.booking_date >= timezone.localdate()`.
  - **Where it is called**: Evaluated by `templates/reservations/confirmation.html` (`{% if reservation.can_be_cancelled_by_customer %}`) to show or hide the cancellation section.
- **`clean(self) -> None`**:
  - **Why it exists**: Enforces core business rules at the model layer (especially when staff create or edit rows in Django's built-in `/admin/` panel, which calls `full_clean()` automatically).
  - **How it works internally**: Collects field-level messages in an `errors` dict:
    1. Rejects `guests < 1`.
    2. Rejects `table_number < 1` (when provided).
    3. Rejects past `booking_date` **only when `self._state.adding` is `True`** (creating a new row)—this allows admins to update or view historical bookings without triggering a past-date error.
    4. If `status == CONFIRMED` and `table_number`, `booking_date`, and `booking_time` are all present (guarding against incomplete admin forms), performs a lazy import `from .services import find_table_conflict` (preventing circular imports between `models.py` and `services.py`) and adds a `table_number` error if a conflict exists.
    5. Raises `ValidationError(errors)` if any check failed.
  - **Where it is called**: Invoked automatically by Django Admin `ModelForm` validation and tested directly in `AdminDashboardAndConflictTests.test_model_clean_handles_missing_date_or_time_safely`.
- **`save(self, *args, **kwargs) -> None`**:
  - **Why it exists**: Guarantees every `Reservation` always receives a unique `booking_reference`, whether created via the public form, Django Admin, or `manage.py shell`.
  - **How it works internally**: Checks `if not self.booking_reference:`, lazily imports `generate_booking_reference` from `.services`, assigns the generated code based on `self.booking_date`, and calls `super().save(*args, **kwargs)`.
  - **Where it is called**: Every time a `Reservation` instance is saved to SQLite.

---

### 6.6 `reservations/services.py`

#### Module Constants & Custom Exceptions
- `REFERENCE_ALPHABET = "ABCDEFGHJKLMNPQRSTUVWXYZ23456789"`: 32 visually distinct characters (omitting `0`, `O`, `1`, `I`) so guests can read booking codes aloud over the phone without ambiguity.
- `REFERENCE_PREFIX = "VEL"` and `REFERENCE_RANDOM_LENGTH = 4`: Produces compact codes like `VEL-20261215-7K4M`.
- **`BookingConflictError(Exception)`**: Raised when confirming or reassigning a table would collide with an existing `Confirmed` reservation. Stores `self.conflicting_reservation` alongside the readable message.
- **`ReservationActionError(Exception)`**: Raised when a requested cancellation or status transition violates business rules (e.g., invalid status value, cancelling a past booking, or mismatched verification email).

#### Service Functions
1. **`generate_booking_reference(booking_date: date | None = None) -> str`**
   - **Why it exists**: Generates unique, readable booking references without exposing sequential database primary keys.
   - **How it works internally**: Formats `booking_date` (or `timezone.localdate()` fallback) as `YYYYMMDD`, loops generating 4 random characters via cryptographically secure `secrets.choice(REFERENCE_ALPHABET)`, builds `VEL-YYYYMMDD-XXXX`, and checks `Reservation.objects.filter(booking_reference=candidate).exists()` until an unused code is found.
   - **Where it is called**: Called by `Reservation.save()` when `self.booking_reference` is empty.

2. **`find_table_conflict(booking_date, booking_time, table_number, exclude_reservation_id=None) -> Reservation | None`**
   - **Why it exists**: Single source of truth for detecting same-table, same-date, same-time booking collisions.
   - **How it works internally**: Returns `None` immediately if `table_number is None`. Otherwise queries `Reservation.objects.select_related("customer")` filtered by exact `booking_date`, `booking_time`, `table_number`, and `status=Reservation.Status.CONFIRMED`. Excludes `pk=exclude_reservation_id` so a reservation never conflicts with itself. Returns `.first()` (the conflicting `Reservation` or `None`).
   - **Where it is called**: Called by `_ensure_no_table_conflict()`, `Reservation.clean()`, `views.reservation_detail()` (for the proactive warning banner), and `tests.py`.

3. **`create_reservation_record(cleaned_data: dict) -> Reservation`** *(decorated with `@transaction.atomic`)*
   - **Why it exists**: Keeps database creation atomic when writing to two related tables (`Customer` and `Reservation`).
   - **How it works internally**: `@transaction.atomic` opens a SQL transaction—if creating the `Reservation` ever raises an error, the newly inserted `Customer` row is automatically rolled back so no orphaned records remain. Always initializes `status=Reservation.Status.PENDING`.
   - **Where it is called**: Called by `views.create_reservation()` after `ReservationRequestForm.is_valid()` passes.
   - **Data flow**: `form.cleaned_data` dict → creates `Customer` → creates linked `Reservation` (triggering `save()` reference generation) → returns saved `Reservation`.

4. **`cancel_reservation_by_customer(reservation, verification_email=None, bypass_email_check=False) -> Reservation`**
   - **Why it exists**: Enforces all customer cancellation rules in one testable function instead of scattering `if` checks inside views.
   - **How it works internally**: Sequentially checks:
     1. Status is not already `Cancelled` (else raises `ReservationActionError`).
     2. Status is not `Rejected` (else raises `ReservationActionError`).
     3. `booking_date >= timezone.localdate()` (else raises `ReservationActionError`).
     4. If `not bypass_email_check`, normalizes both `verification_email` and `reservation.customer.email` (`.strip().lower()`) and requires an exact match.
     5. Sets `reservation.status = Reservation.Status.CANCELLED` and executes a targeted `reservation.save(update_fields=["status"])`.
   - **Where it is called**: Called by `views.cancel_booking()`.

5. **`_ensure_no_table_conflict(reservation, table_number, error_prefix) -> None`** *(internal helper)*
   - **Why it exists**: Eliminates duplicated conflict-checking and message-formatting logic shared by `update_reservation_status()` and `assign_reservation_table()`.
   - **How it works internally**: Returns immediately if `table_number is None`. Calls `find_table_conflict(..., exclude_reservation_id=reservation.pk)`. If a conflict is found, formats a clear error identifying the conflicting guest's name, booking reference, date, and `HH:MM` time, and raises `BookingConflictError`.
   - **Where it is called**: Called internally by `update_reservation_status()` and `assign_reservation_table()`.

6. **`update_reservation_status(reservation, new_status, table_number=None, table_number_provided=False) -> Reservation`**
   - **Why it exists**: Safely handles staff Approve (`Confirmed`), Reject (`Rejected`), and Cancel (`Cancelled`) transitions with conflict protection.
   - **How it works internally**:
     1. Validates `new_status in Reservation.Status.values`; otherwise raises `ReservationActionError`.
     2. Determines `effective_table`: if `table_number_provided` is `True`, uses the passed `table_number` (which may intentionally be `None` to clear a table); otherwise preserves `reservation.table_number`.
     3. If `new_status == Reservation.Status.CONFIRMED`, calls `_ensure_no_table_conflict(..., error_prefix="Conflict detected")`.
     4. Saves only the modified columns via `reservation.save(update_fields=update_fields)`.
   - **Where it is called**: Called by `views.update_booking_status()` and directly tested in `AdminDashboardAndConflictTests`.

7. **`assign_reservation_table(reservation, table_number) -> Reservation`**
   - **Why it exists**: Handles manual table assignment or clearing (`table_number=None`) by staff.
   - **How it works internally**: Rejects `table_number < 1` with `ReservationActionError`. If the reservation's current status is already `Confirmed`, calls `_ensure_no_table_conflict()` so staff cannot move a confirmed party onto an occupied table. Saves `update_fields=["table_number"]`.
   - **Where it is called**: Called by `views.assign_booking_table()` and directly tested in `AdminDashboardAndConflictTests`.

8. **`find_reservation_for_lookup(booking_reference: str, email: str) -> Reservation | None`**
   - **Why it exists**: Keeps guest lookup query details encapsulated in the service layer.
   - **How it works internally**: Queries `Reservation.objects.select_related("customer")` using case-insensitive exact lookups (`booking_reference__iexact` and `customer__email__iexact`) after stripping whitespace, returning `.first()` or `None`.
   - **Where it is called**: Called by `views.lookup_booking()`.

9. **`get_recent_reservations(limit: int = 8) -> QuerySet[Reservation]`**
   - **Why it exists**: Supplies the dashboard's recent-activity table with customer data preloaded in a single SQL `JOIN`.
   - **How it works internally**: Returns `Reservation.objects.select_related("customer").all()[:limit]` (using `Reservation.Meta.ordering = ["-created_at"]`).
   - **Where it is called**: Called by `views.admin_dashboard()`.

10. **`get_dashboard_summary() -> dict[str, int]`**
    - **Why it exists**: Computes all 5 dashboard KPI numbers (`total`, `pending`, `confirmed`, `rejected`, `cancelled`) in **one** SQL aggregate query instead of 5 separate `COUNT(*)` queries.
    - **How it works internally**: Calls `Reservation.objects.aggregate(...)` using Django's conditional aggregation (`Count("id", filter=Q(status=...))`).
    - **Where it is called**: Called by `views.admin_dashboard()` (stat cards) and `views.manage_bookings()` (status tab counts).

11. **`search_reservations(query: str = "", status_filter: str = "") -> QuerySet[Reservation]`**
    - **Why it exists**: Powers the admin search bar and status filter tabs cleanly and safely.
    - **How it works internally**: Starts with `Reservation.objects.select_related("customer").all()` (preventing N+1 SQL queries when looping over `booking.customer.customer_name` in the template). If `query` is non-empty, applies a case-insensitive OR filter using `Q(customer__customer_name__icontains=...) | Q(booking_reference__icontains=...)`. If `status_filter` is a valid `Reservation.Status` value, chains `.filter(status=cleaned_status)`.
    - **Where it is called**: Called by `views.manage_bookings()`.

---

### 6.7 `reservations/forms.py`

#### Module Constant
- `PHONE_ALLOWED_PATTERN = re.compile(r"^[0-9+\-\s().]+$")`: Regular expression allowing only digits, `+`, `-`, spaces, parentheses, and dots in phone numbers.

#### Form Classes
1. **`ReservationRequestForm(forms.Form)`**
   - **Why it exists**: Validates all 7 customer booking inputs (`customer_name`, `email`, `phone`, `booking_date`, `booking_time`, `guests`, `special_request`) strictly on the server. Using `forms.Form` (instead of a single-model `ModelForm`) is ideal here because one submission populates two separate models (`Customer` and `Reservation`).
   - **Fields & Methods**:
     - `guests`: `IntegerField(min_value=1, initial=2, error_messages={"min_value": "The number of guests must be at least 1."})` — Django automatically validates integer parsing and the `>= 1` rule.
     - `__init__(*args, **kwargs)`: Dynamically sets `widget.attrs["min"] = timezone.localdate().isoformat()` on `booking_date` per request so the browser date picker never goes stale on a long-running server.
     - `clean_customer_name()`: Trims whitespace and requires at least 2 characters.
     - `clean_email()`: Trims whitespace and lowercases email so stored customer records stay consistent with `BookingLookupForm`.
     - `clean_phone()`: Trims whitespace, strips non-digits via `re.sub(r"\D", "", phone)`, verifies characters match `PHONE_ALLOWED_PATTERN`, and requires at least 7 digits.
     - `clean_booking_date()`: Rejects any date `< timezone.localdate()`.
     - `clean_special_request()`: Strips leading/trailing whitespace from optional notes.
   - **Where it is called**: `views.create_reservation()`.

2. **`BookingLookupForm(forms.Form)`**
   - **Why it exists**: Validates and normalizes returning guest lookup queries (`booking_reference` and `email`).
   - **Methods**: `clean_booking_reference()` trims & uppercases the code; `clean_email()` trims & lowercases the email.
   - **Where it is called**: `views.lookup_booking()`.

3. **`TableAssignmentForm(forms.Form)`**
   - **Why it exists**: Validates optional positive integer table numbers (`required=False, min_value=1`). Submitting an empty string produces `cleaned_data["table_number"] = None`, allowing staff to clear an assignment.
   - **Where it is called**: `views.reservation_detail()` (for rendering the form), `views.assign_booking_table()`, and `views.update_booking_status()` (when an optional `table_number` field is posted alongside a status change).

4. **`AdminLoginForm(AuthenticationForm)`**
   - **Why it exists**: Subclasses Django's built-in `AuthenticationForm` purely to add consistent `form-control` CSS classes, placeholders, and `autocomplete` hints while keeping Django's built-in PBKDF2 password verification and `is_active` checks untouched. Keeps `strip=False` on `password` so passwords with intentional spaces work properly.
   - **Where it is called**: `views.admin_login()`.

---

### 6.8 `reservations/views.py`

#### Session Constants & Internal Helpers
- `VERIFIED_REFS_SESSION_KEY = "verified_booking_refs"` and `MAX_SESSION_REFS = 10`: Key and rolling cap for booking references verified in a visitor's session.
- **`_staff_required(view_func)`** *(custom decorator)*:
  - **Why it exists**: Protects every administrator endpoint with two distinct HTTP behaviors: anonymous visitors are redirected (`302`) to `/dashboard/login/?next=...` via `@login_required(login_url="reservations:admin_login")`, while signed-in non-staff accounts (`request.user.is_staff == False`) immediately receive `403 Forbidden` (`HttpResponseForbidden`) rather than an infinite login redirect loop. Uses `@wraps(view_func)` to preserve function metadata.
  - **Where it is called**: Decorates `admin_dashboard`, `manage_bookings`, `reservation_detail`, `update_booking_status`, and `assign_booking_table`.
- **`_get_reservation_by_reference_or_404(booking_reference)`**: Normalizes reference (`.strip().upper()`) and fetches `Reservation` with `select_related("customer")` or returns HTTP 404. Called by `booking_confirmation` and `cancel_booking`.
- **`_get_reservation_by_pk_or_404(pk)`**: Fetches `Reservation` by primary key with `select_related("customer")` or returns HTTP 404. Called by `reservation_detail`, `update_booking_status`, and `assign_booking_table`.
- **`_remember_verified_reference(request, booking_reference)`**: Appends a booking reference to `request.session["verified_booking_refs"]` (if not already present) and keeps only the most recent 10 (`refs[-MAX_SESSION_REFS:]`). Called by `create_reservation` and `lookup_booking`.
- **`_is_reference_verified(request, booking_reference)`**: Returns `True` if the booking reference exists in the current browser session's verified list. Called by `booking_confirmation` and `cancel_booking`.
- **`_safe_redirect_url(request, fallback_url)`**: Reads optional `next` from `POST` or `GET` and validates it with Django's `url_has_allowed_host_and_scheme(url=candidate, allowed_hosts={request.get_host()}, require_https=request.is_secure())`. Prevents attackers from crafting phishing redirects to external domains. Called by `admin_login`, `update_booking_status`, and `assign_booking_table`.

#### Customer Views (5 Functions)
1. **`home(request)`** (`@require_GET`): Renders `home.html` with no database queries required.
2. **`create_reservation(request)`** (`@require_http_methods(["GET", "POST"])`):
   - `GET`: Instantiates blank `ReservationRequestForm()` and renders `reservations/reservation.html`.
   - `POST`: Binds `request.POST`. If valid, calls `create_reservation_record()`, remembers the reference in session, adds a `messages.success` banner, and redirects (`302`) to `reservations:confirmation`. If invalid, adds a `messages.error` banner and re-renders the form with per-field errors.
3. **`booking_confirmation(request, booking_reference)`** (`@require_GET`): Fetches booking via `_get_reservation_by_reference_or_404()`, checks `_is_reference_verified()`, and renders `reservations/confirmation.html` with context `{"reservation", "is_session_verified"}`.
4. **`cancel_booking(request, booking_reference)`** (`@require_POST`): Fetches booking, reads `is_verified` and optional `request.POST.get("verification_email", "")`, calls `cancel_reservation_by_customer()`, shows a success or error flash message, and redirects back to `reservations:confirmation`.
5. **`lookup_booking(request)`** (`@require_http_methods(["GET", "POST"])`):
   - `GET`: Renders empty `BookingLookupForm` in `reservations/lookup.html`.
   - `POST`: Validates form, calls `find_reservation_for_lookup()`. On match, marks reference verified in session and redirects to `reservations:confirmation`; on mismatch, flashes a neutral error message and re-renders `lookup.html`.

#### Administrator Views (7 Functions)
6. **`admin_login(request)`** (`@require_http_methods(["GET", "POST"])`):
   - If already authenticated as staff, redirects straight to `reservations:admin_dashboard`.
   - Captures `next_target = request.POST.get("next") or request.GET.get("next", "")` so the hidden `next` input survives failed password attempts!
   - On valid `POST`, verifies `user.is_staff` (adding a non-field error for non-staff accounts), calls `login(request, user)`, and redirects to `_safe_redirect_url(...)`.
   - Renders `admin_dashboard/login.html` with `{"form", "next"}`.
7. **`admin_logout(request)`** (`@require_POST`): Calls Django's `logout(request)`, flashes an info message, and redirects to `reservations:home`.
8. **`admin_dashboard(request)`** (`@_staff_required`, `@require_GET`): Calls `get_dashboard_summary()` and `get_recent_reservations(limit=8)`, rendering `admin_dashboard/dashboard.html` with `{"summary", "recent_reservations", "active_nav": "dashboard"}`.
9. **`manage_bookings(request)`** (`@_staff_required`, `@require_GET`): Reads `?q=` and `?status=` query parameters, calls `search_reservations()` and `get_dashboard_summary()`, and renders `admin_dashboard/manage_bookings.html` with `{"reservations", "summary", "search_query", "status_filter", "active_nav": "bookings"}`.
10. **`reservation_detail(request, pk)`** (`@_staff_required`, `@require_GET`): Loads booking via `_get_reservation_by_pk_or_404(pk)`, builds a pre-populated `TableAssignmentForm`, proactively runs `find_table_conflict()` if a `table_number` is currently set so the page can display a warning banner *before* staff click Approve, and renders `admin_dashboard/reservation_detail.html` with `{"reservation", "table_form", "potential_conflict", "active_nav": "bookings"}`.
11. **`update_booking_status(request, pk)`** (`@_staff_required`, `@require_POST`): Loads booking, reads `status` and safe `redirect_target`, optionally validates `table_number` via `TableAssignmentForm(request.POST)` if `"table_number" in request.POST`, calls `update_reservation_status()`, catches `(BookingConflictError, ReservationActionError)` into `messages.error`, and redirects to `redirect_target`.
12. **`assign_booking_table(request, pk)`** (`@_staff_required`, `@require_POST`): Loads booking, validates `TableAssignmentForm(request.POST)`, calls `assign_reservation_table()`, flashes success (assigned) or info (cleared) or error (conflict/validation), and redirects to `redirect_target` (defaulting to `reservation_detail`).

---

### 6.9 `reservations/admin.py`

- **`@admin.register(Customer)` → `CustomerAdmin(admin.ModelAdmin)`**:
  - Displays `("id", "customer_name", "email", "phone")`, enables search on `("customer_name", "email", "phone")`, and orders alphabetically. Defining `search_fields` here is also required by Django for `ReservationAdmin.autocomplete_fields = ("customer",)` to work.
- **`@admin.register(Reservation)` → `ReservationAdmin(admin.ModelAdmin)`**:
  - Displays `("booking_reference", "customer", "booking_date", "booking_time", "guests", "table_number", "status", "created_at")`.
  - Adds sidebar filters for `("status", "booking_date")` and cross-table search across `booking_reference`, `customer__customer_name`, `customer__email`, and `customer__phone`.
  - Marks `("booking_reference", "created_at")` as `readonly_fields` so system-generated values cannot be altered manually.
  - Uses `autocomplete_fields = ("customer",)` for scalable customer selection and orders newest-first (`("-created_at",)`).

---

### 6.10 `reservations/tests.py`

Uses Django's `TestCase` framework, which automatically creates a fresh in-memory SQLite database before the suite starts and wraps each test in a transaction rolled back afterward so tests never affect `db.sqlite3` or each other. Uses `get_user_model()` rather than hardcoding `django.contrib.auth.models.User` (Django best practice). Contains 3 test classes totaling **24 tests** (detailed in Section 13).

---

## 7. Complete Inventory of Imported Libraries & Packages

Every import below was verified directly across all `.py` files in the repository.

### Python Standard Library
| Module / Symbol | Purpose | Where Imported | Dependent Functionality |
| :--- | :--- | :--- | :--- |
| `os` | Read/set environment variables (`os.environ`) | `manage.py`, `settings.py`, `wsgi.py`, `asgi.py` | Environment-driven settings & WSGI/ASGI startup |
| `sys` | Read CLI arguments (`sys.argv`) | `manage.py`, `settings.py` | Running management commands & detecting `RUNNING_TESTS` |
| `pathlib.Path` | OS-independent filesystem path handling | `settings.py` | Resolving `BASE_DIR`, `db.sqlite3`, `templates/`, `static/`, `.env` |
| `datetime` (`date`, `time`, `timedelta`) | Date/time types and test date fixtures | `services.py`, `tests.py` | Reference generation, conflict checks, automated test payloads |
| `secrets` | Cryptographically strong randomness | `services.py` | Unpredictable 4-character booking reference suffixes |
| `re` | Regular expression matching & digit extraction | `forms.py` | Validating allowed phone characters and minimum digit count |
| `functools.wraps` | Preserves wrapped function name/docstring | `views.py` | `_staff_required` decorator |
| `unittest.mock.patch` | Temporarily overrides `os.environ` during tests | `tests.py` | Testing `parse_bool_env`, `parse_csv_env`, `resolve_secret_key` |

### Django Built-in Modules
| Module / Symbols | Purpose | Where Imported | Dependent Functionality |
| :--- | :--- | :--- | :--- |
| `django.apps.AppConfig` | Application configuration base class | `reservations/apps.py` | `ReservationsConfig` metadata |
| `django.core.management.execute_from_command_line` | CLI command dispatcher | `manage.py` | Running `runserver`, `migrate`, `check`, `test` |
| `django.core.wsgi.get_wsgi_application` | WSGI app factory | `restaurant_booking/wsgi.py` | Production WSGI deployment |
| `django.core.asgi.get_asgi_application` | ASGI app factory | `restaurant_booking/asgi.py` | Production ASGI deployment |
| `django.core.exceptions` (`ImproperlyConfigured`, `ValidationError`) | Startup configuration & model validation errors | `settings.py`, `models.py`, `tests.py` | Strict env var parsing & `Reservation.clean()` |
| `django.core.management.utils.get_random_secret_key` | Generates random Django secret keys | `settings.py` | Ephemeral secret key in `DEBUG=True` / test mode |
| `django.core.validators.MinValueValidator` | Enforces minimum integer value (`>= 1`) | `models.py`, `0001_initial.py` | `guests` and `table_number` model validation |
| `django.db` (`models`, `migrations`, `transaction`) | ORM fields, migrations, `@transaction.atomic` | `models.py`, `services.py`, `0001_initial.py` | Schema definition, migrations, atomic booking creation |
| `django.db.models` (`Count`, `Q`, `QuerySet`, `deletion`) | Conditional aggregates, OR queries, typing, `CASCADE` | `services.py`, `0001_initial.py` | Dashboard summary, search filters, FK cascade |
| `django.utils.timezone` | Timezone-aware `localdate()` | `models.py`, `forms.py`, `services.py`, `tests.py` | Past-date rejection & customer cancellation rules |
| `django.utils.http.url_has_allowed_host_and_scheme` | Safe redirect validation | `views.py` | Preventing open redirects via `_safe_redirect_url()` |
| `django.forms` | Form fields, HTML widgets, server-side cleaning | `forms.py` | All 4 form classes |
| `django.contrib.auth` (`AuthenticationForm`, `login`, `logout`, `login_required`, `get_user_model`) | Staff authentication & route guarding | `forms.py`, `views.py`, `tests.py` | Login, logout, `_staff_required`, test user fixtures |
| `django.contrib.messages` | Session-backed one-time flash alerts | `views.py` | Success, info, and error feedback banners |
| `django.contrib.admin` | Built-in database admin interface | `admin.py`, `restaurant_booking/urls.py` | `/admin/` site branding & model registration |
| `django.http` (`HttpRequest`, `HttpResponse`, `HttpResponseForbidden`) | HTTP request/response types & 403 responses | `views.py` | View signatures & non-staff `403` enforcement |
| `django.shortcuts` (`get_object_or_404`, `redirect`, `render`) | Common view response helpers | `views.py` | Template rendering, redirects, 404 lookups |
| `django.urls` (`path`, `include`, `reverse`) | URL routing & reverse URL resolution | `restaurant_booking/urls.py`, `reservations/urls.py`, `views.py`, `tests.py` | URL dispatch and namespace-aware redirects |
| `django.views.decorators.http` (`require_GET`, `require_POST`, `require_http_methods`) | HTTP verb restriction decorators | `views.py` | Returning `405 Method Not Allowed` for invalid HTTP methods |
| `django.test.TestCase` | Isolated test database & HTTP `self.client` | `tests.py` | All 3 test classes (24 automated tests) |

### External Python Packages (`requirements.txt`)
| Package | Version Constraint | Purpose |
| :--- | :--- | :--- |
| `Django` | `>=5.2,<5.3` | Complete web framework (LTS, supports Python 3.11–3.14; installs `asgiref`, `sqlparse`, `tzdata`) |
| `gunicorn` | `>=23.0,<24.0` | Production WSGI HTTP server launched via `Procfile` |
| `whitenoise` | `>=6.8,<7.0` | Serves compressed, manifest-hashed static files without needing a separate Nginx layer |
| `dj-database-url` | `>=2.3,<3.0` | Parses `DATABASE_URL` environment variable for PostgreSQL/cloud databases |
| `psycopg[binary]` *(optional)* | `>=3.2,<4.0` | Commented out in `requirements.txt`; uncomment when migrating from SQLite to PostgreSQL |

### External Frontend Assets (Loaded via CDN in `templates/base.html`)
| Library | Source | Purpose |
| :--- | :--- | :--- |
| **Bootstrap 5.3.3** | `cdn.jsdelivr.net` (with SRI `integrity` hashes) | Responsive 12-column grid, spacing utilities, mobile navbar collapse, `.table-responsive`, alert dismissal JS |
| **Google Fonts** | `fonts.googleapis.com` | `Cormorant Garamond` (500/600/700), `Plus Jakarta Sans` (400/500/600/700), `JetBrains Mono` (400/500/600) |

---

## 8. HTML Templates, CSS & JavaScript Architecture

### Template Inheritance Diagram

```mermaid
flowchart TD
    Base["templates/base.html<br/>(HTML5 shell, fonts, Bootstrap 5, style.css, main.js)"]
    Nav["partials/_navbar.html"]
    Footer["partials/_footer.html"]
    Msgs["partials/_messages.html"]
    BaseAdmin["admin_dashboard/base_admin.html<br/>(Overrides block layout with sidebar + topbar)"]

    Home["home.html"]
    Reserve["reservations/reservation.html"]
    Confirm["reservations/confirmation.html"]
    Lookup["reservations/lookup.html"]
    Login["admin_dashboard/login.html"]

    Dash["admin_dashboard/dashboard.html"]
    Manage["admin_dashboard/manage_bookings.html"]
    Detail["admin_dashboard/reservation_detail.html"]

    Base -.->|includes| Nav
    Base -.->|includes| Footer
    Base --> Home
    Base --> Reserve
    Base --> Confirm
    Base --> Lookup
    Base --> Login
    Base --> BaseAdmin

    BaseAdmin -.->|includes| Msgs
    BaseAdmin --> Dash
    BaseAdmin --> Manage
    BaseAdmin --> Detail

    Home -.->|includes| Msgs
    Reserve -.->|includes| Msgs
    Confirm -.->|includes| Msgs
    Lookup -.->|includes| Msgs
    Login -.->|includes| Msgs
```

### Verified Template-by-Template Reference (All 13 Templates)

| Template | Extends | Key Context Variables | Forms / Actions / JS Hooks |
| :--- | :--- | :--- | :--- |
| `base.html` | *(root)* | — | Blocks: `title`, `meta_description`, `extra_head`, `body_class`, `layout`, `content`, `extra_js` |
| `partials/_navbar.html` | *(included)* | `request.resolver_match.url_name`, `request.user` | Highlights active nav link; toggles `"Staff Login"` vs `"Dashboard"` for authenticated staff; Bootstrap collapse `#mainNavigation` |
| `partials/_footer.html` | *(included)* | — | Uses `{% now "Y" %}` for current year; displays venue address, hours, phone, booking links, and admin link |
| `partials/_messages.html` | *(included)* | `messages` | Maps `message.tags` (`error`, `success`, `warning`, fallback `info`) to `.alder-alert-*` dismissible banners |
| `home.html` | `base.html` | — | Loads 3 static photos (`hero-dining-room.jpg`, `culinary-craft.jpg`, `private-salon.jpg`); CTAs to `reservations:reserve` and `reservations:lookup_booking` |
| `reservations/reservation.html` | `base.html` | `form` (`ReservationRequestForm`) | `POST` to current URL with `data-booking-form` (double-submit lock); renders `min` date from `form.booking_date.field.widget.attrs.min` |
| `reservations/confirmation.html` | `base.html` | `reservation`, `is_session_verified` | Copy button (`data-copy-reference`); status-specific guidance; conditional cancel form (`POST` to `reservations:cancel_booking`) with `data-confirm-message` & `data-inline-confirm`; asks for `verification_email` only when `not is_session_verified` |
| `reservations/lookup.html` | `base.html` | `form` (`BookingLookupForm`) | `POST` form accepting booking reference + email to find a reservation |
| `admin_dashboard/login.html` | `base.html` | `form` (`AdminLoginForm`), `next` | `POST` login form with hidden `<input name="next">` preserved across failed attempts |
| `admin_dashboard/base_admin.html` | `base.html` | `active_nav`, `request.user` | Replaces `{% block layout %}`; renders sidebar links (`Overview`, `Manage Reservations`, `Pending Queue`, `Django Admin`, `Public Website`) and `POST` Sign Out form (`reservations:admin_logout`) |
| `admin_dashboard/dashboard.html` | `base_admin.html` | `summary`, `recent_reservations` | 5 clickable summary stat cards linking into filtered `manage_bookings`; quick `GET` search form; table of latest 8 bookings |
| `admin_dashboard/manage_bookings.html` | `base_admin.html` | `reservations`, `summary`, `search_query`, `status_filter` | `GET` search form (preserving active `status` filter); 5 filter tabs (preserving `q` via `urlencode`); per-row inline `POST` table assignment form + `POST` Approve / Reject / Cancel forms (Reject & Cancel use `data-inline-confirm`) |
| `admin_dashboard/reservation_detail.html` | `base_admin.html` | `reservation`, `table_form`, `potential_conflict` | Displays all fields; renders proactive `.alder-alert-warning` banner when `potential_conflict` exists; `POST` table assignment form; `POST` Approve / Reject / Cancel buttons |

### Key Django Template Features Used
- **Static Resolution**: `{% load static %}` + `{% static 'css/style.css' %}` resolves through `STATIC_URL` (`/static/`).
- **Reverse URL Resolution**: `{% url 'reservations:reservation_detail' booking.pk %}` builds links dynamically from `reservations/urls.py`.
- **CSRF Tokens**: Every `<form method="post">` includes `{% csrf_token %}`.
- **Formatting Filters**: `|date:"l, F j, Y"`, `|time:"g:i A"`, `|pluralize`, `|lower`, `|default_if_none:''`, `|urlencode`.
- **Automatic XSS Escaping**: All `{{ ... }}` output is HTML-escaped automatically by Django; `|safe` is never used anywhere in the project.

### Custom CSS Architecture (`static/css/style.css`)
`style.css` keeps Bootstrap 5 for its responsive grid, spacing utilities, collapse animation, and `.table-responsive` wrapper while replacing generic Bootstrap visuals with a fine-dining design system driven by `:root` CSS custom properties:
- **Color Tokens**: Deep forest green (`--color-primary: #1a332a`, `--color-primary-deep: #13251e`), warm ivory canvas (`--color-canvas: #f7f4ee`), white cards (`--color-surface: #ffffff`), warm linen panels (`--color-surface-warm: #f1ede4`), muted antique gold (`--color-accent: #a6844e`), and dark charcoal ink (`--color-ink: #1c211e`).
- **Bespoke Components**:
  - *Buttons*: `.btn-alder`, `.btn-alder-gold`, `.btn-alder-outline`, `.btn-alder-ghost-light`, `.btn-alder-approve`, `.btn-alder-danger`, and `.btn-alder-subtle` (with `.btn-alder-sm` and `.btn-alder-lg` size modifiers).
  - *Alerts*: `.alder-alert` with `.alder-alert-success`, `.alder-alert-error`, `.alder-alert-warning`, and `.alder-alert-info`.
  - *Status Badges*: `.status-label` paired with `.status-pending`, `.status-confirmed`, `.status-rejected`, and `.status-cancelled` (explicit text + soft tinted border so color is never the sole indicator).
  - *Layout & Surfaces*: `.site-navbar`, `.alder-toggler` (2-bar minimalist mobile toggle), `.hero-section`, `.info-strip`, `.surface-card`, `.surface-card-accent`, `.confirmation-banner`, `.reference-box`, `.admin-shell`, `.admin-sidebar`, and `.bookings-table`.
- **Responsive Behavior**: Flex-column sticky footer (`min-height: 100vh`) plus media queries at `991.98px` and `575.98px` so the admin sidebar becomes a horizontal top bar on tablets/phones and confirmation rows stack cleanly without horizontal overflow.

### Progressive JavaScript Enhancements (`static/js/main.js`)
Everything runs inside `DOMContentLoaded` and is strictly progressive—every workflow still succeeds if JavaScript is disabled:
1. **Copy Booking Reference (`[data-copy-reference]`)**: Writes the booking reference to `navigator.clipboard`, swaps button text to `"Copied"` for `1800ms`, and restores the original label (falling back to displaying the reference text if clipboard access fails).
2. **Two-Step Inline Confirmation Guard (`form[data-confirm-message]` + `[data-inline-confirm]`)**: On the first click of Reject or Cancel buttons, cancels submission (`event.preventDefault()`), sets `dataset.armed = "true"`, changes the button text to `data-confirm-message`, and resets automatically after `4500ms`. Clicking a second time while armed submits the form normally. Avoids `window.confirm()`, which is blocked in sandboxed iframes.
3. **Double-Submit Protection (`[data-booking-form]`)**: Disables the reservation submit button and changes its label to `"Submitting Reservation..."` on form submit to prevent accidental duplicate requests.

---

## 9. End-to-End Application Workflow

1. **Homepage (`/`)**: Guest explores VELORA's hours, location, culinary philosophy, and 3-step booking guide, then clicks **Book a Table**.
2. **Reservation Submission (`/reserve/`)**: Guest submits name, email, phone, date, time, party size, and optional special request.
3. **Validation & Atomic Persistence**: `ReservationRequestForm` validates and normalizes all inputs on the server; `create_reservation_record()` atomically inserts `Customer` and `Reservation` (`status="Pending"`), generating a unique `VEL-YYYYMMDD-XXXX` reference via `Reservation.save()`.
4. **PRG Confirmation (`/confirmation/<ref>/`)**: View remembers the booking reference in `request.session` and redirects (`302`) to the confirmation receipt so browser refreshes never create duplicates.
5. **Guest Lookup & Self-Cancellation (`/manage-booking/` & `/confirmation/<ref>/cancel/`)**: Returning guests locate their booking by reference + email and can cancel if status is `Pending` or `Confirmed` and `booking_date >= today`.
6. **Administrator Sign In (`/dashboard/login/`)**: Staff authenticate with Django's `AuthenticationForm`; non-staff accounts are rejected, and `next` redirect targets are validated against open redirects.
7. **Dashboard & Queue Triage (`/dashboard/` & `/dashboard/bookings/`)**: Staff monitor total/Pending/Confirmed/Rejected/Cancelled counts, search by customer name or booking reference, filter by status tab, and review full details at `/dashboard/bookings/<pk>/`.
8. **Manual Table Assignment & Conflict-Safe Confirmation**: Staff assign a table number and click **Approve**. Before setting `Confirmed` (or reassigning a table on an already `Confirmed` reservation), `_ensure_no_table_conflict()` verifies no other `Confirmed` booking holds that table at the exact same date and time—blocking collisions with a clear alert naming the conflicting booking reference.

---

## 10. Validation, Security & Environment Variables

### Built-in Security Controls
| Control | How It Is Implemented |
| :--- | :--- |
| **Server-Side Validation** | All required fields, email syntax, phone characters/digits, non-past dates, and `guests >= 1` are enforced in `forms.py` and reinforced in `Reservation.clean()`. |
| **Authentication & RBAC** | Django's `django.contrib.auth` (PBKDF2 password hashing). Every admin view uses `@_staff_required`: unauthenticated requests get `302` to `/dashboard/login/`, and authenticated non-staff users get `403 Forbidden`. |
| **HTTP Method Guards** | `@require_GET`, `@require_POST`, and `@require_http_methods(["GET", "POST"])` ensure state-changing actions (`cancel_booking`, `admin_logout`, `update_booking_status`, `assign_booking_table`) only accept `POST`. |
| **CSRF Protection** | Global `CsrfViewMiddleware` + `{% csrf_token %}` on every POST form. |
| **XSS Protection** | Django template auto-escaping is active everywhere; zero `|safe` filters are used. |
| **SQL Injection Protection** | 100% Django ORM parameterized queries; zero raw SQL string formatting. |
| **Open Redirect Protection** | `_safe_redirect_url()` validates all `next` URLs using `url_has_allowed_host_and_scheme()`. |
| **Production Cookie & Header Hardening** | When `DJANGO_DEBUG=False` (outside tests), `settings.py` automatically enforces `SESSION_COOKIE_SECURE`, `CSRF_COOKIE_SECURE`, `SECURE_CONTENT_TYPE_NOSNIFF`, and `X_FRAME_OPTIONS = "DENY"`. |
| **Secret Management** | Zero hardcoded production secrets; all sensitive values come from environment variables (or git-ignored local `.env`). |

### Complete Environment Variable Reference

| Variable | Format | Secure Default | Purpose & Behavior |
| :--- | :--- | :--- | :--- |
| `DJANGO_SECRET_KEY` | High-entropy random string | Required when `DJANGO_DEBUG=False` | Signs session cookies, CSRF tokens, and cryptographic hashes. Missing key raises `ImproperlyConfigured` when `DEBUG=False` (outside tests); generates a temporary runtime key only in `DEBUG=True` or tests. |
| `DJANGO_DEBUG` | Boolean (`True`/`False`, `1`/`0`, `yes`/`no`, `on`/`off`) | `False` | Controls debug error pages and local static serving. Raises `ImproperlyConfigured` on invalid non-boolean strings. |
| `DJANGO_ALLOWED_HOSTS` | Comma-separated hostnames | `127.0.0.1,localhost` *(dev/test only)* | Parsed into `ALLOWED_HOSTS` (trimmed & deduplicated). Must list explicit hostnames (no `*` wildcard) when `DJANGO_DEBUG=False`. |
| `DJANGO_CSRF_TRUSTED_ORIGINS` | Comma-separated origins with scheme (`http://` or `https://`) | `[]` (empty list) | Parsed into `CSRF_TRUSTED_ORIGINS` (trailing slashes stripped) for HTTPS/proxy deployments. |
| `DJANGO_TIME_ZONE` | IANA time zone string | `UTC` | Sets Django's `TIME_ZONE` (e.g., `UTC`, `America/Los_Angeles`, `Europe/London`, `Asia/Kolkata`). |
| `DATABASE_URL` *(optional production var)* | Connection URI (`postgres://...`) | *(unset → SQLite `db.sqlite3`)* | Parsed by `dj-database-url` with `conn_max_age=600` and `ssl_require=True` in production. |
| `DJANGO_SECURE_SSL_REDIRECT` | Boolean | `True` *(when `DEBUG=False`)* | Redirects HTTP requests to HTTPS in production. |
| `DJANGO_SECURE_HSTS_SECONDS` | Integer (seconds) | `31536000` *(when `DEBUG=False`)* | Sets HSTS max-age header (`1 year`) with subdomains and preload enabled. |
| `DJANGO_LOG_LEVEL` | Log level string | `INFO` | Controls stdout/stderr console logging level (`INFO`, `WARNING`, `ERROR`). |

#### Local Configuration (Windows PowerShell)
1. Copy `.env.example` to `.env`:
   ```powershell
   Copy-Item .env.example .env
   ```
2. *(Optional but recommended)* Generate a persistent local `DJANGO_SECRET_KEY`:
   ```powershell
   python -c "from django.core.management.utils import get_random_secret_key; print(get_random_secret_key())"
   ```
3. Paste the generated value into `DJANGO_SECRET_KEY` inside `.env`, keep `DJANGO_DEBUG="True"`, and customize `DJANGO_TIME_ZONE` if desired. Never commit `.env` (already excluded by `.gitignore`).

#### Production Configuration
Configure environment variables directly in your hosting provider's secrets panel (never commit a `.env` file):
- `DJANGO_SECRET_KEY`: Unique 50+ character random string.
- `DJANGO_DEBUG`: `False`.
- `DJANGO_ALLOWED_HOSTS`: Comma-separated production domains (e.g. `velora.example.com,www.velora.example.com`).
- `DJANGO_CSRF_TRUSTED_ORIGINS`: Comma-separated HTTPS origins (e.g. `https://velora.example.com,https://www.velora.example.com`).
- `DJANGO_TIME_ZONE`: Restaurant's IANA time zone (e.g. `America/Los_Angeles`).

---

## 11. How to Run the Project Locally (Windows PowerShell)

Open **Windows PowerShell** in the project root folder (the directory containing `manage.py`) and run each step in order:

```powershell
# 1. Verify Python 3.11+ is installed
python --version
```
*Displays your installed Python version (e.g., `Python 3.11.x` or `Python 3.12.x`).*

```powershell
# 2. Create an isolated virtual environment
python -m venv .venv
```
*Creates `.venv/` so project dependencies do not interfere with global Python packages.*

```powershell
# 3. Activate the virtual environment
.\.venv\Scripts\Activate.ps1
```
*Your PowerShell prompt will now begin with `(.venv)`.*

```powershell
# 4. Install Django from requirements.txt
pip install -r requirements.txt
```
*Installs Django 5.2 LTS and production packages (`gunicorn`, `whitenoise`, `dj-database-url`, plus Django's dependencies `asgiref`, `sqlparse`, and `tzdata`).*

```powershell
# 5. Create your local .env file from the safe template
Copy-Item .env.example .env
```
*Enables `DJANGO_DEBUG="True"` and local host/CSRF defaults. `.env` is ignored by Git.*

```powershell
# 6. Apply database migrations to create db.sqlite3
python manage.py migrate
```
*Creates Django's auth/session/admin tables plus `reservations_customer` and `reservations_reservation`.*

```powershell
# 7. Create a staff administrator account
python manage.py createsuperuser
```
*Prompts for username, email, and password used to sign in at `/dashboard/login/` and `/admin/`.*

```powershell
# 8. Start the local Django development server
python manage.py runserver
```
*Starts the server at `http://127.0.0.1:8000/`.*

```powershell
# 9. Open the application in your browser
# Customer Homepage:      http://127.0.0.1:8000/
# Reservation Form:       http://127.0.0.1:8000/reserve/
# Guest Booking Lookup:   http://127.0.0.1:8000/manage-booking/
# Admin Dashboard Login:  http://127.0.0.1:8000/dashboard/login/
# Django Built-in Admin:  http://127.0.0.1:8000/admin/
```

```powershell
# 10. Run system checks and the automated test suite
python manage.py check
python manage.py test reservations --verbosity=2
```
*Verifies Django configuration (`0 silenced`) and runs all 24 automated tests against an isolated in-memory SQLite database.*

---

## 12. Common Errors & Troubleshooting

| Error / Symptom | Likely Cause | Fix |
| :--- | :--- | :--- |
| `'python' is not recognized` | Python is not installed or missing from Windows `PATH` | Reinstall Python 3.11+ with **"Add python.exe to PATH"** checked, or use `py --version`. |
| `running scripts is disabled on this system` | PowerShell execution policy blocks `.ps1` activation scripts | Run `Set-ExecutionPolicy -Scope CurrentUser RemoteSigned`, then rerun `.\.venv\Scripts\Activate.ps1`. |
| `ModuleNotFoundError: No module named 'django'` | Virtual environment is inactive or `requirements.txt` not installed | Activate `.venv` and run `pip install -r requirements.txt`. |
| `ImproperlyConfigured: DJANGO_SECRET_KEY environment variable is required when DJANGO_DEBUG is False` | Running `manage.py check` or `runserver` without `.env` or `DJANGO_SECRET_KEY` | Copy `.env.example` to `.env` for local dev (`DJANGO_DEBUG="True"`), or set `DJANGO_SECRET_KEY` in production. |
| `ImproperlyConfigured: Environment variable DJANGO_DEBUG must be a boolean value` | Typo in `DJANGO_DEBUG` (e.g., `flase`) | Set `DJANGO_DEBUG` to `True` or `False`. |
| `django.db.utils.OperationalError: no such table: reservations_reservation` | Database migrations have not been applied | Run `python manage.py migrate`. |
| `TemplateDoesNotExist` | Running `manage.py` from outside the project root | Change to the folder containing `manage.py` and `templates/`. |
| Static CSS or images return `404` locally | `DJANGO_DEBUG` is `False` while using `runserver` | Set `DJANGO_DEBUG="True"` in `.env` during local development. |
| `NoReverseMatch` template/view error | Missing `reservations:` namespace prefix or typo in URL name | Check names in `reservations/urls.py` and always include `reservations:`. |
| `403 Forbidden` on `/dashboard/` | Signed in as a regular non-staff user (`is_staff=False`) | Log in with a superuser account or grant Staff status in `/admin/`. |
| `CSRF verification failed` | Missing `{% csrf_token %}` or host not listed in `DJANGO_CSRF_TRUSTED_ORIGINS` | Add your scheme + host (e.g. `http://127.0.0.1:8000` or `https://yourdomain.com`) to `DJANGO_CSRF_TRUSTED_ORIGINS`. |

---

## 13. Automated Test Suite (`reservations/tests.py`)

The test suite contains **24 verified tests** across 3 `TestCase` classes:

### `CustomerReservationTests` (11 tests)
1. `test_homepage_loads_with_restaurant_details` — Verifies `/` returns `200` and renders restaurant details and booking CTA.
2. `test_reservation_form_page_loads` — Verifies `/reserve/` returns `200` and renders the form heading.
3. `test_valid_reservation_is_saved_and_redirects_to_confirmation` — Submits a valid booking, asserts 1 `Customer` and 1 `Reservation` created with `status="Pending"` and `VEL-...` reference, verifies `302` redirect to confirmation, and confirms confirmation page content.
4. `test_booking_references_are_unique_across_multiple_bookings` — Submits two bookings and asserts distinct `booking_reference` values.
5. `test_missing_required_fields_are_rejected` — Submits empty POST and asserts errors on all 6 required fields (`customer_name`, `email`, `phone`, `booking_date`, `booking_time`, `guests`).
6. `test_invalid_email_is_rejected` — Rejects malformed email address with zero rows saved.
7. `test_past_booking_date_is_rejected` — Rejects yesterday's date with an error on `booking_date`.
8. `test_guest_count_below_one_is_rejected` — Rejects `guests=0` with an error on `guests`.
9. `test_customer_can_cancel_own_booking_after_submission` — Verifies a guest in the same session can cancel immediately from confirmation without re-entering email.
10. `test_unverified_session_requires_matching_email_to_cancel` — Confirms an unverified session is blocked with a wrong email and allowed once the exact booking email is supplied.
11. `test_booking_lookup_finds_matching_reservation` — Verifies `/manage-booking/` locates a booking by reference + email and redirects to its confirmation page.

### `AdminDashboardAndConflictTests` (10 tests)
12. `test_dashboard_requires_authentication` — Anonymous `GET /dashboard/` redirects (`302`) to `/dashboard/login/`.
13. `test_non_staff_user_cannot_access_dashboard_or_update_status` — Authenticated non-staff user receives `403` on `/dashboard/`, `/dashboard/bookings/`, and status-update POST, leaving booking status unchanged.
14. `test_anonymous_user_cannot_change_reservation_status` — Anonymous POST to status update redirects (`302`) and leaves booking unchanged.
15. `test_staff_can_view_dashboard_summary_and_booking_list` — Staff user sees accurate summary totals and both bookings on `/dashboard/bookings/`.
16. `test_search_by_customer_name_and_booking_reference` — Verifies `?q=` accurately filters by customer name and by booking reference.
17. `test_approve_reject_and_cancel_actions_work` — Verifies staff Approve (`Confirmed`), Reject (`Rejected`), and Cancel (`Cancelled`) transitions persist to the database.
18. `test_table_conflict_blocks_confirming_same_table_date_and_time` — Verifies `BookingConflictError` at the service layer and conflict alert at the view layer when confirming a second booking on Table 5 at the same date/time, then verifies confirmation succeeds once reassigned to Table 6.
19. `test_table_conflict_blocks_reassigning_confirmed_booking_to_occupied_table` — Verifies moving an already `Confirmed` booking onto an occupied table raises `BookingConflictError`.
20. `test_model_clean_handles_missing_date_or_time_safely` — Verifies `Reservation.clean()` does not raise `AttributeError` when `booking_date` or `booking_time` is unset during incomplete form cleaning.
21. `test_admin_login_preserves_next_parameter_after_failed_attempt` — Verifies `admin_login` preserves `next` in template context after an incorrect password attempt.

### `SettingsEnvironmentConfigTests` (3 tests)
22. `test_parse_bool_env_handles_booleans_and_secure_default` — Verifies `False` default, case-insensitive truthy/falsy parsing, and `ImproperlyConfigured` on invalid strings.
23. `test_parse_csv_env_handles_hosts_and_csrf_origins` — Verifies comma splitting, whitespace trimming, deduplication, and `strip_trailing_slash=True`.
24. `test_resolve_secret_key_enforces_production_requirement` — Verifies `ImproperlyConfigured` when missing in production (`debug=False`), ephemeral key generation in dev (`debug=True`), and verbatim return of explicit keys.

### Running Checks & Tests
```powershell
# Note: ensure .env exists (with DJANGO_DEBUG="True") or DJANGO_SECRET_KEY is set before running check
python manage.py check

# Runs cleanly with or without .env (uses isolated in-memory SQLite test DB)
python manage.py test reservations --verbosity=2
```
Expected verified output:
- `System check identified no issues (0 silenced).`
- `Ran 24 tests ... OK`

---

## 14. Future Improvements (Out of Current Scope)

These features are intentionally excluded to stay strictly compliant with the core requirements specification and can be added in future iterations:
- **Email / SMS Notifications**: Send confirmation and cancellation receipts using `django.core.mail` or an SMS gateway.
- **Dedicated Dining Table & Turn-Time Model**: Introduce a `DiningTable` model with seating capacities and duration-window conflict checks (e.g., 90-minute overlapping seatings).
- **Dynamic Service-Hour Validation**: Enforce day-of-week operating hours (e.g., closed Mondays) inside `ReservationRequestForm`.
- **Pagination & CSV Export**: Add `django.core.paginator.Paginator` and CSV export to `/dashboard/bookings/` as reservation volume grows.
- **PostgreSQL Database Migration**: Uncomment `psycopg[binary]` in `requirements.txt` and provide `DATABASE_URL` in production hosting (already supported by `dj-database-url` in `settings.py`).
- **Reverse Proxy / CDN Tuning**: Place the Gunicorn + WhiteNoise app behind a managed platform proxy (Render, Railway, Fly.io, Heroku) or Nginx with automated TLS certificates.
