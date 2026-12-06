from django.contrib.auth import views as auth_views
from django.urls import path

from . import views
from .forms import CustodianLoginForm

urlpatterns = [
    # Authentication (Django's built-in login view, custodian accounts only)
    path(
        'login/',
        auth_views.LoginView.as_view(
            template_name='login.html',
            authentication_form=CustodianLoginForm,
            redirect_authenticated_user=True,
        ),
        name='login',
    ),
    path('logout/', views.logout_view, name='logout'),

    # Dashboard
    path('', views.dashboard, name='dashboard'),

    # Equipment
    path('equipment/', views.equipment_list, name='equipment_list'),
    path('equipment/add/', views.equipment_add, name='equipment_add'),
    path('equipment/<int:pk>/edit/', views.equipment_edit, name='equipment_edit'),
    path('equipment/<int:pk>/delete/', views.equipment_delete, name='equipment_delete'),

    # Borrowing records
    path('borrowing/', views.borrow_list, name='borrow_list'),
    path('borrowing/add/', views.borrow_add, name='borrow_add'),
    path('borrowing/<int:pk>/edit/', views.borrow_edit, name='borrow_edit'),
    path('borrowing/<int:pk>/delete/', views.borrow_delete, name='borrow_delete'),
    path('borrowing/<int:pk>/return/', views.borrow_return, name='borrow_return'),

    # JSON API
    path('api/equipment/', views.api_equipment, name='api_equipment'),
]
