"""URL routing for the reservations application."""

from django.urls import path

from . import views

app_name = "reservations"

urlpatterns = [
    # Customer-facing pages
    path("", views.home, name="home"),
    path("reserve/", views.create_reservation, name="reserve"),
    path("manage-booking/", views.lookup_booking, name="lookup_booking"),
    path(
        "confirmation/<str:booking_reference>/",
        views.booking_confirmation,
        name="confirmation",
    ),
    path(
        "confirmation/<str:booking_reference>/cancel/",
        views.cancel_booking,
        name="cancel_booking",
    ),
    # Administrator authentication & dashboard
    path("dashboard/login/", views.admin_login, name="admin_login"),
    path("dashboard/logout/", views.admin_logout, name="admin_logout"),
    path("dashboard/", views.admin_dashboard, name="admin_dashboard"),
    path("dashboard/bookings/", views.manage_bookings, name="manage_bookings"),
    path(
        "dashboard/bookings/<int:pk>/",
        views.reservation_detail,
        name="reservation_detail",
    ),
    path(
        "dashboard/bookings/<int:pk>/status/",
        views.update_booking_status,
        name="update_booking_status",
    ),
    path(
        "dashboard/bookings/<int:pk>/table/",
        views.assign_booking_table,
        name="assign_booking_table",
    ),
]
