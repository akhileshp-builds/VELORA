"""Root URL configuration for the Restaurant Table Reservation System."""

from django.contrib import admin
from django.urls import include, path

admin.site.site_header = "VELORA — Administration"
admin.site.site_title = "VELORA Admin"
admin.site.index_title = "Reservation Database Administration"

urlpatterns = [
    path("admin/", admin.site.urls),
    path("", include("reservations.urls")),
]
