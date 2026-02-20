from django.urls import path
from . import views

urlpatterns = [
    path('', views.home, name='home'),
    path('about/', views.about, name='about'),
    path('login/', views.user_login, name='user_login'),
    path('admin-login/', views.admin_login, name='admin_login'),
    path('logout/', views.user_logout, name='user_logout'),
    path('register/', views.user_register, name='user_register'),
    path('dashboard/', views.dashboard, name='dashboard'),
    path('book-storage/', views.book_storage, name='book_storage'),
    path('change-password/', views.change_password, name='change_password'),
    path('storage/', views.storage_view, name='storage_view'),
    path('admin-dashboard/', views.admin_dashboard, name='admin_dashboard'),
    path('update-booking-status/<int:booking_id>/', views.update_booking_status, name='update_booking_status'),
    path('add-storage-unit/', views.add_storage_unit, name='add_storage_unit'),
    path('edit-storage-unit/<int:unit_id>/', views.edit_storage_unit, name='edit_storage_unit'),
    path('delete-storage-unit/<int:unit_id>/', views.delete_storage_unit, name='delete_storage_unit'),
    path('delete-booking/<int:booking_id>/', views.delete_booking, name='delete_booking'),
    path('forgot-password/', views.forgot_password, name='forgot_password'),
    path('reset-password/', views.reset_password, name='reset_password'),
    path('edit-booking/<int:booking_id>/', views.edit_booking, name='edit_booking'),
    path('delete-user-booking/<int:booking_id>/', views.delete_user_booking, name='delete_user_booking'),
    path('user-list/', views.user_list, name='user_list'),
    path('user-detail/<int:user_id>/', views.user_detail, name='user_detail'),
    path('edit-user/<int:user_id>/', views.edit_user, name='edit_user'),
    path('delete-user/<int:user_id>/', views.delete_user, name='delete_user'),
]