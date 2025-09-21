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



class EventDetail(models.Model):
    # Venue Info
    venue_address = models.CharField(max_length=255)
    venue_description = models.TextField(blank=True, null=True)

    # Time Info
    guest_arrival_time = models.CharField(max_length=100)   # store as "5:30 PM"
    program_begins_time = models.CharField(max_length=100)
    event_concludes_time = models.CharField(max_length=100)

    def __str__(self):
        return f"Event at {self.venue_address}"


class EventPackage(models.Model):
    event = models.ForeignKey("Event", related_name="plans", on_delete=models.CASCADE)
    plan_type = models.CharField(max_length=255)          
    plan_image = models.ImageField(upload_to="event/packages/", blank=True, null=True)  
    description = models.JSONField(default=list, blank=True)  
    price = models.DecimalField(max_digits=10, decimal_places=2)
    pricing_type = models.CharField(max_length=255)       
    label = models.CharField(max_length=255, blank=True, null=True)  

    def __str__(self):
        return f"{self.plan_type} ({self.event.event_name})"



class Event(models.Model):
    event_name = models.CharField(max_length=255)
    event_date = models.CharField(max_length=255)  # "Saturday, September 14, 2025"
    cover_image = models.ImageField(upload_to="event/covers/", blank=True, null=True)  
    description = models.TextField(blank=True, null=True)

    detail = models.OneToOneField(
        "EventDetail", related_name="event", on_delete=models.CASCADE
    )

    dress_code = models.TextField(blank=True, null=True)
    inclusions = models.JSONField(default=list, blank=True)

    def __str__(self):
        return self.event_name

class EventGalleryImage(models.Model):
    event = models.ForeignKey(Event, related_name="gallery_images", on_delete=models.CASCADE)
    image = models.ImageField(upload_to="event/gallery/")

    def __str__(self):
        return f"Gallery Image for {self.event.event_name}"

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

    # New payment fields
    payment_id = models.CharField(max_length=255, blank=True, null=True)
    payment_status = models.CharField(
        max_length=50,
        choices=[("pending", "Pending"), ("success", "Success"), ("failed", "Failed")],
        default="pending"
    )

    # Number of people
    number_of_people = models.PositiveIntegerField(default=1)

    def __str__(self):
        return f"Order {self.order_id} - {self.customer.email}"


class EventOrderItem(models.Model):
    RSVP_CHOICES = [
        ("confirmed", "Confirmed"),
        ("pending", "Pending"),
        ("cancelled", "Cancelled"),
    ]

    order = models.ForeignKey(EventOrder, on_delete=models.CASCADE, related_name="items")
    package = models.ForeignKey(EventPackage, on_delete=models.CASCADE)
    quantity = models.PositiveIntegerField(default=1)
    price = models.DecimalField(max_digits=12, decimal_places=2)
    total_price = models.DecimalField(max_digits=12, decimal_places=2)
    rsvp_status = models.CharField(
        max_length=20, choices=RSVP_CHOICES, default="pending"
    )

    def __str__(self):
        return f"{self.package} x {self.quantity}"


class PromoCode(models.Model):
    code = models.CharField(max_length=50, unique=True)
    description = models.TextField(blank=True, null=True)
    discount_percent = models.DecimalField(max_digits=5, decimal_places=2, default=0)  # % discount
    max_discount_amount = models.DecimalField(max_digits=10, decimal_places=2, blank=True, null=True)
    valid_from = models.DateTimeField(default=timezone.now)
    valid_until = models.DateTimeField()
    is_active = models.BooleanField(default=True)
    usage_limit = models.PositiveIntegerField(default=0, help_text="0 means unlimited")
    usage_count = models.PositiveIntegerField(default=0)

    def __str__(self):
        return f"{self.code} ({'Active' if self.is_active else 'Inactive'})"

    def is_valid(self):
        now = timezone.now()
        if not self.is_active:
            return False
        if self.valid_from and now < self.valid_from:
            return False
        if self.valid_until and now > self.valid_until:
            return False
        if self.usage_limit > 0 and self.usage_count >= self.usage_limit:
            return False
        return True
    


class ContactDetail(models.Model):
    name = models.CharField(max_length=255)
    email = models.EmailField()
    phone = models.CharField(max_length=20)
    inquiry_type = models.CharField(max_length=100, blank=True, null=True)
    budget = models.CharField(max_length=100, blank=True, null=True)
    event_date = models.DateField(blank=True, null=True)
    guest_count = models.PositiveIntegerField(blank=True, null=True)
    byg_space = models.CharField(max_length=255, blank=True, null=True)
    event_vision = models.TextField(blank=True, null=True)
    privacy_consent = models.BooleanField(default=False)

    def __str__(self):
        return f"{self.name} - {self.email}"