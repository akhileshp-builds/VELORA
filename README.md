# VELORA — Restaurant Table Reservation System

*Where Every Meal Becomes a Memory.*

**VELORA** is a server-rendered **Python / Django** web application for fine-dining table reservations. Guests can request, look up, and cancel reservations without creating an account, while restaurant staff log in to a protected administrator dashboard to assign tables and approve or reject bookings with automatic double-booking prevention.

---

## Table of Contents

1. [Quick Start & Setup Commands (Localhost)](#1-quick-start--setup-commands-localhost)
2. [Local URLs & Application Routes (Login, Admin & Customer Paths)](#2-local-urls--application-routes-login-admin--customer-paths)
3. [Project Architecture & Working Flow](#3-project-architecture--working-flow)
4. [Project Folder Structure & File Purposes](#4-project-folder-structure--file-purposes)
5. [Git & GitHub Workflow (Clone & Push Updates)](#5-git--github-workflow-clone--push-updates)
6. [Core Features](#6-core-features)
7. [Environment Variables & Configuration](#7-environment-variables--configuration)
8. [Automated Testing](#8-automated-testing)
9. [Common Troubleshooting](#9-common-troubleshooting)
10. [Full Technical Documentation & Scope](#10-full-technical-documentation--scope)

---

## 1. Quick Start & Setup Commands (Localhost)

Follow these steps from start to finish to run the project locally on **http://127.0.0.1:8000/**.

### Step 1 — Clone the Repository from GitHub

```bash
git clone https://github.com/akhileshp-builds/VELORA.git
cd VELORA
```

### Step 2 — Create & Activate Virtual Environment (`venv`)

Create the virtual environment once:

```bash
python -m venv venv
```

Activate it using the command for your terminal:

- **Git Bash (Windows):**
  ```bash
  source venv/Scripts/activate
  ```
- **Windows PowerShell:**
  ```powershell
  .\venv\Scripts\Activate.ps1
  ```
  *(If PowerShell blocks activation scripts, run `Set-ExecutionPolicy -Scope CurrentUser RemoteSigned` once, then re-run the command above.)*
- **Windows Command Prompt (`cmd.exe`):**
  ```cmd
  venv\Scripts\activate.bat
  ```
- **Linux / macOS:**
  ```bash
  source venv/bin/activate
  ```

### Step 3 — Install Django & Dependencies

```bash
pip install -r requirements.txt
```

### Step 4 — Create `.env` from `.env.example` & Generate `DJANGO_SECRET_KEY`

Copy the environment template file:

- **Git Bash / Linux / macOS:**
  ```bash
  cp .env.example .env
  ```
- **Windows PowerShell:**
  ```powershell
  Copy-Item .env.example .env
  ```

Generate a secure random `DJANGO_SECRET_KEY`:

```bash
python -c "from django.core.management.utils import get_random_secret_key; print(get_random_secret_key())"
```

Open `.env` and paste the generated key into `DJANGO_SECRET_KEY` (keep `DJANGO_DEBUG="True"` for local development):

```env
DJANGO_SECRET_KEY="paste-your-generated-key-here"
DJANGO_DEBUG="True"
DJANGO_ALLOWED_HOSTS="127.0.0.1,localhost"
DJANGO_CSRF_TRUSTED_ORIGINS="http://127.0.0.1:8000,http://localhost:8000"
DJANGO_TIME_ZONE="Asia/Kolkata"
```

### Step 5 — Initialize the SQLite Database (`db.sqlite3`)

```bash
python manage.py migrate
```

This creates `db.sqlite3` in the project root with all Django auth/session tables plus `Customer` and `Reservation` tables.

### Step 6 — Create a Superuser (Staff & Admin Login)

```bash
python manage.py createsuperuser
```

> **Git Bash Tip:** If `createsuperuser` skips, freezes, or displays your password while typing in standalone Git Bash, run:
> ```bash
> winpty python manage.py createsuperuser
> ```
> Enter a **username**, email (optional), and password. *(Use your **username** — not your email — when signing in.)*

### Step 7 — Start the Development Server

```bash
python manage.py runserver
```

Open **`http://127.0.0.1:8000/`** in your browser.

---

### Daily Run & Essential Utility Commands

Once initial setup is complete, use these commands whenever you return to the project:

| Task | Git Bash | PowerShell |
| :--- | :--- | :--- |
| **Activate `venv`** | `source venv/Scripts/activate` | `.\venv\Scripts\Activate.ps1` |
| **Run local server** | `python manage.py runserver` | `python manage.py runserver` |
| **Verify Django config** | `python manage.py check` | `python manage.py check` |
| **Create new migrations** *(after editing `models.py`)* | `python manage.py makemigrations` | `python manage.py makemigrations` |
| **Apply migrations to `db.sqlite3`** | `python manage.py migrate` | `python manage.py migrate` |
| **Reset a user's password** | `winpty python manage.py changepassword <username>` | `python manage.py changepassword <username>` |
| **Open Django Python shell** | `python manage.py shell` | `python manage.py shell` |
| **Run automated tests** | `python manage.py test reservations --verbosity=2` | `python manage.py test reservations --verbosity=2` |
| **Exit virtual environment** | `deactivate` | `deactivate` |

---

## 2. Local URLs & Application Routes (Login, Admin & Customer Paths)

After running `python manage.py runserver`, visit these routes on `http://127.0.0.1:8000`:

### Staff & Administrator Paths
| URL Path | Access | Purpose |
| :--- | :--- | :--- |
| `http://127.0.0.1:8000/dashboard/login/` | Public | **Staff Login** page (also linked as **Staff Login** in the top navbar) |
| `http://127.0.0.1:8000/dashboard/` | Staff (`is_staff=True`) | **Admin Dashboard** — live booking totals, status counts, and recent requests |
| `http://127.0.0.1:8000/dashboard/bookings/` | Staff (`is_staff=True`) | **Manage Bookings** — search, filter, assign tables, and Approve / Reject / Cancel |
| `http://127.0.0.1:8000/dashboard/bookings/<id>/` | Staff (`is_staff=True`) | **Reservation Detail** — full guest info, conflict warning banner, table & status controls |
| `http://127.0.0.1:8000/dashboard/bookings/<id>/status/` | Staff (`POST`) | Updates reservation status (`Confirmed`, `Rejected`, `Cancelled`) with conflict check |
| `http://127.0.0.1:8000/dashboard/bookings/<id>/table/` | Staff (`POST`) | Assigns or clears a table number manually |
| `http://127.0.0.1:8000/dashboard/logout/` | `POST` | Signs out of the staff dashboard |
| `http://127.0.0.1:8000/admin/` | Staff (`is_staff=True`) | **Django Built-in Admin** — manage database records (`Customers`, `Reservations`, `Users`) |

> **How Staff Authorization Works:**
> - Your superuser account (created via `createsuperuser`) already has `is_staff=True` and `is_superuser=True`, so it works for both `/dashboard/login/` and `/admin/`.
> - To add extra staff accounts (hosts/managers) without superuser privileges, sign in at `/admin/`, go to **Users → Add user**, create the account, check **Staff status** (`is_staff`), and save.

### Customer-Facing Paths
| URL Path | Access | Purpose |
| :--- | :--- | :--- |
| `http://127.0.0.1:8000/` | Public | **VELORA Homepage** — dining overview, hours, address, and how booking works |
| `http://127.0.0.1:8000/reserve/` | Public | **Book a Table** — guest reservation request form |
| `http://127.0.0.1:8000/manage-booking/` | Public | **Find Booking** — returning guest lookup by booking reference & email |
| `http://127.0.0.1:8000/confirmation/<booking_reference>/` | Public | **Booking Confirmation** — status, seating details, and reference copy button |
| `http://127.0.0.1:8000/confirmation/<booking_reference>/cancel/` | Public (`POST`) | **Cancel Booking** — guest self-cancellation for upcoming `Pending` / `Confirmed` bookings |

---

## 3. Project Architecture & Working Flow

VELORA follows Django's **MVT (Model–View–Template)** architecture enhanced with a dedicated **Service Layer (`reservations/services.py`)** so business rules and conflict checks are separated from HTTP views.

### High-Level Architecture Diagram

```text
  Browser (Guest / Staff)
          │
          ▼
  restaurant_booking/urls.py       ──► /admin/ (Built-in Django Admin)
          │
          ▼
  reservations/urls.py             ──► Maps URL paths to view functions
          │
          ▼
  reservations/views.py            ──► Handles HTTP, @_staff_required auth, CSRF, redirects
     │          │
     │          ▼
     │   reservations/forms.py     ──► Validates & normalizes user/staff inputs
     │
     ▼
  reservations/services.py         ──► Business logic, reference generation, conflict checks
          │
          ▼
  reservations/models.py           ──► Customer & Reservation ORM models ──► db.sqlite3
          │
          ▼
  templates/ + static/             ──► Server-rendered HTML5 + Bootstrap + custom CSS/JS
```

### End-to-End Working Flow

#### A. Customer Booking Flow
1. **Browse:** Guest opens `/` (`views.home`) and clicks **Book a Table** (`/reserve/`).
2. **Submit & Validate:** Guest fills out `ReservationRequestForm` (`forms.py`) — name, email, phone, date, time, guests, optional note. Server rejects past dates, invalid emails/phones, or `< 1` guests.
3. **Save Atomically:** `services.create_reservation_record()` creates/updates the `Customer`, generates a unique reference (`ALDR-YYYYMMDD-XXXX`), and saves the `Reservation` with status `Pending` in `db.sqlite3`.
4. **Confirmation (PRG Pattern):** View redirects to `/confirmation/<booking_reference>/` (`views.booking_confirmation`), preventing duplicate submissions on browser refresh.
5. **Lookup & Cancel:** Returning guests search at `/manage-booking/` (`BookingLookupForm`) and can cancel upcoming `Pending` or `Confirmed` bookings via `services.cancel_reservation_by_customer()`.

#### B. Staff Approval & Table Conflict Flow
1. **Authenticate:** Staff visits `/dashboard/login/` (`AdminLoginForm`) using their **username** and password. `_staff_required` (`views.py`) blocks non-staff users with `403 Forbidden` and redirects unauthenticated users to login.
2. **Monitor:** `/dashboard/` (`views.admin_dashboard`) uses `services.get_dashboard_summary()` to compute `Total`, `Pending`, `Confirmed`, `Rejected`, and `Cancelled` counts in a single aggregate query.
3. **Search & Filter:** `/dashboard/bookings/` (`views.manage_bookings`) filters reservations by status or searches by guest name / booking reference.
4. **Assign Table & Approve/Reject:** Staff assigns a table number and clicks **Approve** (`Confirmed`), **Reject** (`Rejected`), or **Cancel** (`Cancelled`).
5. **Double-Booking Prevention:** Before setting a booking to `Confirmed` with a table number (or moving an already-confirmed booking to another table), `services.find_table_conflict()` checks if another `Confirmed` booking already uses that exact `(booking_date, booking_time, table_number)`. If a conflict exists, the action is blocked with an error message naming the conflicting reservation.

---

## 4. Project Folder Structure & File Purposes

Each folder and file below shows its exact role on the right:

```text
VELORA/
├── manage.py                             # Django CLI utility (runserver, migrate, createsuperuser, check, test)
├── requirements.txt                      # Python dependencies (Django>=5.1,<5.2)
├── .env.example                          # Safe environment variable template (copy to .env locally)
├── .env                                  # Local secrets & debug flags (git-ignored; created manually)
├── .gitignore                            # Prevents committing venv/, .env, db.sqlite3, __pycache__/
├── db.sqlite3                            # Local SQLite database file (git-ignored; created by migrate)
├── README.md                             # Project setup guide, architecture, routes, and Git workflow
├── DOCUMENTATION.md                      # Deep technical reference, ER/sequence diagrams, and code walkthrough
│
├── restaurant_booking/                   # Django project configuration package
│   ├── __init__.py                       # Marks directory as a Python package
│   ├── settings.py                       # Loads .env, configures SQLite DB, templates, static files, security
│   ├── urls.py                           # Root URL router (connects /admin/ and reservations app URLs)
│   ├── asgi.py                           # ASGI entrypoint for async production servers
│   └── wsgi.py                           # WSGI entrypoint for standard production servers
│
├── reservations/                         # Core Django application (booking & admin logic)
│   ├── __init__.py                       # Marks directory as a Python package
│   ├── apps.py                           # App configuration metadata (ReservationsConfig)
│   ├── models.py                         # Database tables: Customer & Reservation models + validation
│   ├── forms.py                          # Server-side forms (Reservation, Lookup, TableAssignment, AdminLogin)
│   ├── services.py                       # Business rules: reference generator, conflict check, search, aggregates
│   ├── views.py                          # Request handlers for guest pages and protected @_staff_required views
│   ├── urls.py                           # App URL routes (namespace: "reservations")
│   ├── admin.py                          # Customizations for Django's built-in /admin/ panel
│   ├── tests.py                          # 24 automated unit and integration tests
│   └── migrations/                       # Database schema version history
│       ├── __init__.py                   # Marks migrations as a Python package
│       └── 0001_initial.py               # Initial schema creating Customer & Reservation tables
│
├── templates/                            # Server-rendered Django HTML5 templates
│   ├── base.html                         # Master customer layout shell (fonts, Bootstrap 5, CSS, JS)
│   ├── home.html                         # Public VELORA homepage
│   ├── partials/                         # Reusable template fragments
│   │   ├── _navbar.html                  # Sticky top navigation bar (links to Home, Find Booking, Staff Login)
│   │   ├── _footer.html                  # Site footer with address, hours, and host contact details
│   │   └── _messages.html                # Dismissible Django flash alerts (success, info, error)
│   ├── reservations/                     # Customer workflow templates
│   │   ├── reservation.html              # Online booking request form (/reserve/)
│   │   ├── confirmation.html             # Confirmation & self-cancellation page (/confirmation/<ref>/)
│   │   └── lookup.html                   # Returning guest booking lookup (/manage-booking/)
│   └── admin_dashboard/                  # Protected staff dashboard templates
│       ├── base_admin.html               # Sidebar layout shell for authenticated staff pages
│       ├── login.html                    # Staff login page (/dashboard/login/)
│       ├── dashboard.html                # Summary totals & recent bookings (/dashboard/)
│       ├── manage_bookings.html          # Searchable/filterable booking table & inline controls
│       └── reservation_detail.html       # Single booking details, conflict warning & table controls
│
└── static/                               # Static assets served via Django's {% static %}
    ├── css/style.css                     # Custom fine-dining design system, colors, typography & responsive rules
    ├── js/main.js                        # Copy reference button, two-step reject/cancel confirm, submit lock
    └── images/                           # Curated restaurant photography used on homepage
        ├── hero-dining-room.jpg          # Hero section dining room background
        ├── culinary-craft.jpg            # Culinary craft section photo
        └── private-salon.jpg             # Private salon / dining room photo
```

*(Note: Root files `package.json`, `server.ts`, `tsconfig.json`, `vite.config.ts`, `index.html`, `metadata.json`, `src/`, and `public/` are only an AI Studio container preview wrapper and are **not** used when running Django locally.)*

### Quick Summary of Folders
| Folder | Role |
| :--- | :--- |
| **`restaurant_booking/`** | Project-wide configuration (settings, `.env` loading, SQLite DB connection, root URLs). |
| **`reservations/`** | Main application containing database models, forms, business/conflict services, views, URLs, and tests. |
| **`templates/`** | HTML pages rendered by Django views (split into public `reservations/`, `admin_dashboard/`, and shared `partials/`). |
| **`static/`** | Frontend assets (custom CSS theme, progressive vanilla JS, and restaurant photos). |
| **`venv/`** | Local isolated Python virtual environment (ignored by Git). |

---

## 5. Git & GitHub Workflow (Clone & Push Updates)

### Clone from GitHub to Local Machine
```bash
git clone https://github.com/akhileshp-builds/VELORA.git
cd VELORA
```

### Pull Latest Updates from GitHub
Before starting new work, pull the latest commits from `main`:
```bash
git pull origin main
```

### Push Your Local Changes to GitHub
After editing code or documentation:

```bash
# 1. Check which files were modified (verify .env and db.sqlite3 are NOT listed)
git status

# 2. Stage all tracked/new changes
git add .

# 3. Commit with a clear message
git commit -m "Describe your changes here"

# 4. Push to GitHub
git push origin main
```

> **Safety Check:** `.gitignore` automatically ignores `.env`, `venv/`, `.venv/`, `db.sqlite3`, and `__pycache__/`, so your secret key, passwords, virtual environment, and local database stay private on your machine.

---

## 6. Core Features

### Customer Experience
- **Fine-Dining Homepage (`/`)**: Introduces VELORA with its tagline (*"Where Every Meal Becomes a Memory."*), hero photography, hours of service, address, host desk details, and booking guide.
- **Online Table Reservation Form (`/reserve/`)**: Server-validated booking form enforcing required fields, valid email/phone formats, no past dates, and at least 1 guest.
- **Unique Booking Reference (`/confirmation/<booking_reference>/`)**: Uses Post/Redirect/Get (PRG) to avoid duplicate submissions, generates a copyable reference (`ALDR-YYYYMMDD-XXXX`), and shows booking status.
- **Returning Guest Lookup (`/manage-booking/`)**: Locates a reservation using booking reference and email (case-insensitive).
- **Online Cancellation (`/confirmation/<booking_reference>/cancel/`)**: Guests can cancel `Pending` or `Confirmed` bookings for today or future dates (with email verification if opened in a new session).

### Administrator Experience
- **Protected Staff Login (`/dashboard/login/` & `/dashboard/logout/`)**: Built on Django's `PBKDF2` password hashing. Unauthenticated visitors redirect to login (`302`); authenticated non-staff users receive `403 Forbidden`.
- **Dashboard Overview (`/dashboard/`)**: Live totals and status counts (`Pending`, `Confirmed`, `Rejected`, `Cancelled`) computed in one aggregate SQL query, plus recent bookings.
- **Manage Bookings (`/dashboard/bookings/`)**: Search by guest name or booking reference, filter by status, assign table numbers inline, and Approve / Reject / Cancel with two-step confirmation.
- **Conflict Prevention**: Blocks confirming a booking or changing a confirmed booking's table when `(booking_date, booking_time, table_number)` is already occupied by another `Confirmed` reservation.

---

## 7. Environment Variables & Configuration

`restaurant_booking/settings.py` automatically loads `.env` (without overriding existing OS environment variables):

| Variable | Format | Default | Description |
| :--- | :--- | :--- | :--- |
| `DJANGO_SECRET_KEY` | Random high-entropy string | Required when `DJANGO_DEBUG=False` | Signs sessions, CSRF tokens, and cryptographic hashes. |
| `DJANGO_DEBUG` | Boolean (`True`/`False`, `1`/`0`, `yes`/`no`) | `False` | Enables debug mode and local static serving (`True` locally, `False` in production). |
| `DJANGO_ALLOWED_HOSTS` | Comma-separated hostnames | `127.0.0.1,localhost` | Hostnames Django is allowed to serve. |
| `DJANGO_CSRF_TRUSTED_ORIGINS` | Comma-separated origins with scheme | *(empty)* | Trusted origins permitted for CSRF-protected `POST` forms. |
| `DJANGO_TIME_ZONE` | IANA time zone name | `UTC` | Time zone used by Django (e.g., `Asia/Kolkata`, `UTC`, `America/Los_Angeles`). |

---

## 8. Automated Testing

The test suite in `reservations/tests.py` contains **24 automated tests** across `CustomerReservationTests` (11), `AdminDashboardAndConflictTests` (10), and `SettingsEnvironmentConfigTests` (3):

```bash
python manage.py check
python manage.py makemigrations --check --dry-run
python manage.py test reservations --verbosity=2
```

*(Note: Built against Python 3.11–3.13 + Django 5.1; on Python 3.14, Django 5.1's `test.client` template context copy helper has an upstream incompatibility during `manage.py test`, though `runserver` and application features operate normally.)*

---

## 9. Common Troubleshooting

- **`ModuleNotFoundError: No module named 'django'`**: Activate `venv` (`source venv/Scripts/activate` in Git Bash or `.\venv\Scripts\Activate.ps1` in PowerShell) and run `pip install -r requirements.txt`.
- **`ImproperlyConfigured: DJANGO_SECRET_KEY environment variable is required when DJANGO_DEBUG is False`**: Ensure `.env` exists (copied from `.env.example`) with `DJANGO_DEBUG="True"` and a generated `DJANGO_SECRET_KEY`.
- **`OperationalError: no such table: reservations_reservation`**: Run `python manage.py migrate` to initialize `db.sqlite3`.
- **`Please enter a correct username and password` on `/dashboard/login/`**: Enter your **username** (exact case, e.g., `akhilesh`), **not** your email address. To reset a password, run `winpty python manage.py changepassword <username>`.
- **`403 Forbidden` on `/dashboard/`**: Sign in with an account that has `is_staff=True` (created via `createsuperuser` or enabled in `/admin/`).
- **`CSRF verification failed`**: Ensure the browser origin (`http://127.0.0.1:8000` or `http://localhost:8000`) is listed in `DJANGO_CSRF_TRUSTED_ORIGINS` in `.env`.

---

## 10. Full Technical Documentation & Scope

- For complete ER schemas, sequence diagrams, and line-by-line file walkthroughs, see **[DOCUMENTATION.md](DOCUMENTATION.md)**.
- **Scope & Limitations:** Focuses strictly on core table reservations—no online payments/deposits, no OTP/email/SMS notifications, and table numbers are assigned manually by staff with exact `(booking_date, booking_time, table_number)` conflict checking.
