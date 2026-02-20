from django.contrib import admin
from .models import StorageUnit, Booking

@admin.register(StorageUnit)
class StorageUnitAdmin(admin.ModelAdmin):
    list_display = ('storage_id', 'storage_name', 'capacity', 'temperature', 'is_available', 'price_per_day', 'location')
    list_filter = ('is_available', 'temperature')
    search_fields = ('storage_id', 'storage_name', 'location')

@admin.register(Booking)
class BookingAdmin(admin.ModelAdmin):
    list_display = ('user', 'storage_unit', 'start_date', 'end_date', 'status', 'total_price')
    list_filter = ('status', 'start_date', 'end_date')
    search_fields = ('user__username', 'storage_unit__storage_name')
