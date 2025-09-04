from django.db import models
from django.utils import timezone
import random, string

# Create your models here.
class VenueDetail(models.Model):
    cover_image = models.ImageField(upload_to="venue/details/covers/")
    subtitle = models.CharField(max_length=255, blank=True, null=True)
    description = models.TextField(blank=True, null=True)
    why_choose_us = models.TextField(blank=True, null=True)

    def __str__(self):
        return self.subtitle or f"VenueDetail {self.id}"


class VenueCard(models.Model):
    venue_detail = models.ForeignKey(
        VenueDetail, related_name="cards", on_delete=models.CASCADE
    )
    title = models.CharField(max_length=255)
    subtitle = models.CharField(max_length=255, blank=True, null=True)
    description = models.TextField(blank=True, null=True)
    cover_image = models.ImageField(upload_to="venue/cards/")

    def __str__(self):
        return self.title


class Venue(models.Model):
    name = models.CharField(max_length=255)
    cover_image = models.ImageField(upload_to="venue/covers/")
    detail = models.ForeignKey(
        VenueDetail, related_name="venues", on_delete=models.CASCADE
    )

    def __str__(self):
        return self.name

from django.db import models


class EventDetail(models.Model):
    # Venue Info
    venue_name = models.CharField(max_length=255)
    venue_detail = models.TextField(blank=True, null=True)
    venue_description = models.TextField(blank=True, null=True)

    # Date Info
    event_date = models.DateField()
    date_description = models.TextField(blank=True, null=True)

    # Time Info
    guest_arrival_time = models.TimeField()
    program_begins_time = models.TimeField()
    event_concludes_time = models.TimeField()

    # Dress Code
    dress_code = models.CharField(max_length=255, blank=True, null=True)

    # Inclusions (list of strings)
    inclusions = models.JSONField(default=list, blank=True)

    def __str__(self):
        return f"EventDetail for {self.venue_name} on {self.event_date}"


class EventPackage(models.Model):
    package_name = models.CharField(max_length=255)
    package_features = models.JSONField(default=list, blank=True)
    package_description = models.TextField(blank=True, null=True)
    package_price = models.DecimalField(max_digits=10, decimal_places=2)

    def __str__(self):
        return self.package_name


class Event(models.Model):
    event_name = models.CharField(max_length=255)
    event_date = models.DateField()
    cover_image = models.ImageField(upload_to="events/covers/", blank=True, null=True)
    description = models.TextField(blank=True, null=True)

    detail = models.ForeignKey(
        EventDetail, related_name="events", on_delete=models.CASCADE
    )
    package = models.ForeignKey(
        EventPackage, related_name="events", on_delete=models.CASCADE
    )

    def __str__(self):
        return self.event_name


def generate_order_id():
    letters = ''.join(random.choices(string.ascii_uppercase, k=5))
    numbers = ''.join(random.choices(string.digits, k=random.randint(7, 8)))
    return letters + numbers

class Customer(models.Model):
    email = models.EmailField(unique=True)
    name = models.CharField(max_length=150, blank=True, null=True)
    phone = models.CharField(max_length=20, blank=True, null=True)
    address = models.TextField(blank=True, null=True)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return self.email

class EventOrder(models.Model):
    order_id = models.CharField(max_length=20, unique=True, default=generate_order_id)
    customer = models.ForeignKey(Customer, on_delete=models.CASCADE, related_name="orders")
    created_at = models.DateTimeField(default=timezone.now)
    total_amount = models.DecimalField(max_digits=12, decimal_places=2, default=0)

    def __str__(self):
        return f"Order {self.order_id} - {self.customer.email}"

class EventOrderItem(models.Model):
    order = models.ForeignKey(EventOrder, on_delete=models.CASCADE, related_name="items")
    package = models.ForeignKey(EventPackage, on_delete=models.CASCADE)
    quantity = models.PositiveIntegerField(default=1)
    price = models.DecimalField(max_digits=12, decimal_places=2)
    total_price = models.DecimalField(max_digits=12, decimal_places=2)

    def __str__(self):
        return f"{self.package} x {self.quantity}"