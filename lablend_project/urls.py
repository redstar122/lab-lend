"""Main URL configuration for LabLend."""

from django.contrib import admin
from django.urls import include, path

urlpatterns = [
    path('admin/', admin.site.urls),
    # All LabLend pages (login, dashboard, equipment, borrowing, API)
    path('', include('equipment.urls')),
]
