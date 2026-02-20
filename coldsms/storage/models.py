from django.db import models
from django.contrib.auth.models import User
from django.utils import timezone
from datetime import datetime
from django.db.models import Sum

class StorageUnit(models.Model):
    storage_id = models.CharField(max_length=10, unique=True)
    storage_name = models.CharField(max_length=100)
    capacity = models.DecimalField(max_digits=10, decimal_places=2)
    image = models.ImageField(upload_to='storage_images/', null=True, blank=True)
    location = models.CharField(max_length=200)
    price_per_day = models.DecimalField(max_digits=10, decimal_places=2)
    is_available = models.BooleanField(default=True)
    temperature = models.DecimalField(max_digits=5, decimal_places=2)

    def __str__(self):
        return f"{self.storage_name} ({self.storage_id})"

    def get_used_capacity(self):
        """Calculate the total capacity currently in use by active bookings"""
        active_bookings = self.booking_set.filter(
            status__in=['pending', 'approved'],
            end_date__gte=timezone.now().date()
        )
        return active_bookings.aggregate(total=Sum('storage_capacity'))['total'] or 0

    def get_available_capacity(self):
        """Calculate the remaining available capacity"""
        return self.capacity - self.get_used_capacity()

    def update_availability(self):
        """Update the availability status based on used capacity"""
        self.is_available = self.get_available_capacity() > 0
        self.save()

class Booking(models.Model):
    STATUS_CHOICES = [
        ('pending', 'Pending'),
        ('approved', 'Approved'),
        ('rejected', 'Rejected'),
        ('completed', 'Completed')
    ]

    user = models.ForeignKey(User, on_delete=models.CASCADE)
    storage_unit = models.ForeignKey(StorageUnit, on_delete=models.CASCADE)
    start_date = models.DateField()
    end_date = models.DateField()
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='pending')
    created_at = models.DateTimeField(auto_now_add=True)
    price_per_day = models.DecimalField(max_digits=10, decimal_places=2)
    total_price = models.DecimalField(max_digits=10, decimal_places=2)
    storage_capacity = models.DecimalField(max_digits=10, decimal_places=2, help_text="Capacity being used in cubic meters")

    def __str__(self):
        return f"Booking {self.id} - {self.storage_unit.storage_name}"

    def save(self, *args, **kwargs):
        # Calculate total days
        total_days = (self.end_date - self.start_date).days
        if total_days < 0:
            raise ValueError("End date cannot be before start date")
        
        # Set price per day from storage unit
        if not self.price_per_day:
            self.price_per_day = self.storage_unit.price_per_day
        
        # Calculate total price
        self.total_price = self.price_per_day * total_days

        # Validate storage capacity
        if self.storage_capacity > self.storage_unit.capacity:
            raise ValueError("Storage capacity cannot exceed unit capacity")
        
        # Check if there's enough available capacity
        available_capacity = self.storage_unit.get_available_capacity()
        if self.storage_capacity > available_capacity:
            raise ValueError(f"Not enough available capacity. Only {available_capacity} cubic meters available.")
        
        super().save(*args, **kwargs)
        
        # Update storage unit availability after saving
        self.storage_unit.update_availability()

    @property
    def total_days(self):
        return (self.end_date - self.start_date).days
