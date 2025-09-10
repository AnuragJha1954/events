from django.contrib import admin
from .models import (
    VenueDetail, VenueCard, Venue,
    EventDetail, EventPackage, Event,
    Customer, EventOrder, EventOrderItem,
    PromoCode, ContactDetail
)


# -------- Venue --------
class VenueCardInline(admin.TabularInline):
    model = VenueCard
    extra = 1


@admin.register(VenueDetail)
class VenueDetailAdmin(admin.ModelAdmin):
    list_display = ("id", "subtitle", "why_choose_us")
    search_fields = ("subtitle", "why_choose_us")
    inlines = [VenueCardInline]


@admin.register(Venue)
class VenueAdmin(admin.ModelAdmin):
    list_display = ("id", "name", "detail")
    search_fields = ("name",)
    list_filter = ("detail",)


@admin.register(VenueCard)
class VenueCardAdmin(admin.ModelAdmin):
    list_display = ("id", "title", "subtitle", "venue_detail")
    search_fields = ("title", "subtitle")
    list_filter = ("venue_detail",)


# -------- Event --------
class EventPackageInline(admin.TabularInline):
    model = EventPackage
    extra = 1


@admin.register(EventDetail)
class EventDetailAdmin(admin.ModelAdmin):
    list_display = ("id", "venue_address", "guest_arrival_time", "program_begins_time", "event_concludes_time")
    search_fields = ("venue_address",)


@admin.register(Event)
class EventAdmin(admin.ModelAdmin):
    list_display = ("id", "event_name", "event_date", "dress_code")
    search_fields = ("event_name", "event_date")
    list_filter = ("event_date",)
    inlines = [EventPackageInline]


@admin.register(EventPackage)
class EventPackageAdmin(admin.ModelAdmin):
    list_display = ("id", "plan_type", "price", "pricing_type", "label", "event")
    search_fields = ("plan_type", "label")
    list_filter = ("pricing_type", "event")


# -------- Orders --------
class EventOrderItemInline(admin.TabularInline):
    model = EventOrderItem
    extra = 1


@admin.register(Customer)
class CustomerAdmin(admin.ModelAdmin):
    list_display = ("id", "email", "name", "phone", "created_at")
    search_fields = ("email", "name", "phone")
    list_filter = ("created_at",)


@admin.register(EventOrder)
class EventOrderAdmin(admin.ModelAdmin):
    list_display = ("id", "order_id", "customer", "total_amount", "created_at")
    search_fields = ("order_id", "customer__email")
    list_filter = ("created_at",)
    inlines = [EventOrderItemInline]


@admin.register(EventOrderItem)
class EventOrderItemAdmin(admin.ModelAdmin):
    list_display = ("id", "order", "package", "quantity", "price", "total_price", "rsvp_status")
    list_filter = ("rsvp_status", "order")


# -------- Promo Codes --------
@admin.register(PromoCode)
class PromoCodeAdmin(admin.ModelAdmin):
    list_display = ("id", "code", "discount_percent", "max_discount_amount", "valid_from", "valid_until", "is_active", "usage_limit", "usage_count")
    search_fields = ("code", "description")
    list_filter = ("is_active", "valid_from", "valid_until")


# -------- Contact --------
@admin.register(ContactDetail)
class ContactDetailAdmin(admin.ModelAdmin):
    list_display = ("id", "name", "email", "phone", "inquiry_type", "budget", "event_date", "guest_count", "privacy_consent")
    search_fields = ("name", "email", "phone", "inquiry_type", "budget")
    list_filter = ("privacy_consent", "event_date")
