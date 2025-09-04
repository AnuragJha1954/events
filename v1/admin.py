from django.contrib import admin
from .models import Venue, VenueDetail, VenueCard, Event, EventDetail, EventPackage


# -------- Venue Admin --------
class VenueCardInline(admin.TabularInline):
    model = VenueCard
    extra = 1


@admin.register(VenueDetail)
class VenueDetailAdmin(admin.ModelAdmin):
    list_display = ("id", "subtitle", "why_choose_us")
    search_fields = ("subtitle", "description", "why_choose_us")
    inlines = [VenueCardInline]


@admin.register(Venue)
class VenueAdmin(admin.ModelAdmin):
    list_display = ("id", "name", "detail")
    search_fields = ("name",)
    list_filter = ("detail",)


@admin.register(VenueCard)
class VenueCardAdmin(admin.ModelAdmin):
    list_display = ("id", "title", "subtitle", "venue_detail")
    search_fields = ("title", "subtitle", "description")
    list_filter = ("venue_detail",)


# -------- Event Admin --------
@admin.register(EventDetail)
class EventDetailAdmin(admin.ModelAdmin):
    list_display = ("id", "venue_name", "event_date", "dress_code")
    search_fields = ("venue_name", "venue_description", "dress_code")
    list_filter = ("event_date",)


@admin.register(EventPackage)
class EventPackageAdmin(admin.ModelAdmin):
    list_display = ("id", "package_name", "package_price")
    search_fields = ("package_name", "package_description")
    list_filter = ("package_price",)


@admin.register(Event)
class EventAdmin(admin.ModelAdmin):
    list_display = ("id", "event_name", "event_date", "detail", "package")
    search_fields = ("event_name", "description")
    list_filter = ("event_date", "package")
