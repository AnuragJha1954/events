from rest_framework import serializers
from .models import Venue, VenueDetail, VenueCard, Event, EventDetail, EventPackage, EventOrder, EventOrderItem, Customer, PromoCode,ContactDetail,EventGalleryImage



# -------- Venue Serializers --------
class VenueCardSerializer(serializers.ModelSerializer):
    cover_image = serializers.SerializerMethodField()

    class Meta:
        model = VenueCard
        fields = ["id", "title", "subtitle", "description", "cover_image"]

    def get_cover_image(self, obj):
        request = self.context.get("request")
        if obj.cover_image and request:
            return request.build_absolute_uri(obj.cover_image.url)
        return None


class VenueDetailSerializer(serializers.ModelSerializer):
    cover_image = serializers.SerializerMethodField()
    cards = VenueCardSerializer(many=True, required=False)

    class Meta:
        model = VenueDetail
        fields = ["id", "cover_image", "subtitle", "description", "why_choose_us", "cards"]

    def get_cover_image(self, obj):
        request = self.context.get("request")
        if obj.cover_image and request:
            return request.build_absolute_uri(obj.cover_image.url)
        return None

    def create(self, validated_data):
        cards_data = validated_data.pop("cards", [])
        detail = VenueDetail.objects.create(**validated_data)
        for card_data in cards_data:
            VenueCard.objects.create(venue_detail=detail, **card_data)
        return detail

    def update(self, instance, validated_data):
        cards_data = validated_data.pop("cards", [])

        for attr, value in validated_data.items():
            setattr(instance, attr, value)
        instance.save()

        instance.cards.all().delete()
        for card_data in cards_data:
            VenueCard.objects.create(venue_detail=instance, **card_data)

        return instance


class VenueSerializer(serializers.ModelSerializer):
    cover_image = serializers.SerializerMethodField()
    detail = VenueDetailSerializer()

    class Meta:
        model = Venue
        fields = ["id", "name", "cover_image", "detail"]

    def get_cover_image(self, obj):
        request = self.context.get("request")
        if obj.cover_image and request:
            return request.build_absolute_uri(obj.cover_image.url)
        return None

    def create(self, validated_data):
        detail_data = validated_data.pop("detail")
        detail_serializer = VenueDetailSerializer(data=detail_data)
        detail_serializer.is_valid(raise_exception=True)
        detail = detail_serializer.save()
        venue = Venue.objects.create(detail=detail, **validated_data)
        return venue

    def update(self, instance, validated_data):
        detail_data = validated_data.pop("detail", None)

        for attr, value in validated_data.items():
            setattr(instance, attr, value)
        instance.save()

        if detail_data:
            detail_serializer = VenueDetailSerializer(instance.detail, data=detail_data)
            detail_serializer.is_valid(raise_exception=True)
            detail_serializer.save()

        return instance


# -------- Event Serializers --------

class EventGalleryImageSerializer(serializers.ModelSerializer):
    image = serializers.ImageField()

    class Meta:
        model = EventGalleryImage
        fields = ["id", "image"]


class EventPackageSerializer(serializers.ModelSerializer):
    planType = serializers.CharField(source="plan_type")
    planImage = serializers.ImageField(source="plan_image", required=False, allow_null=True)
    description = serializers.JSONField()
    price = serializers.DecimalField(max_digits=10, decimal_places=2)
    pricingType = serializers.CharField(source="pricing_type")
    label = serializers.CharField(required=False, allow_blank=True, allow_null=True)

    class Meta:
        model = EventPackage
        fields = ["planType", "planImage", "description", "price", "pricingType", "label"]



class EventDetailSerializer(serializers.ModelSerializer):
    class Meta:
        model = EventDetail
        fields = ["venue_address", "venue_description", "guest_arrival_time", "program_begins_time", "event_concludes_time"]


class EventSerializer(serializers.ModelSerializer):
    # Existing mappings
    heroImage = serializers.ImageField(source="cover_image", required=False)
    eventName = serializers.CharField(source="event_name")
    date = serializers.CharField(source="event_date")
    dressCode = serializers.CharField(source="dress_code", required=False, allow_blank=True)
    inclusions = serializers.JSONField(required=False)
    galleryImages = EventGalleryImageSerializer(many=True, read_only=True)

    venue = serializers.SerializerMethodField()
    time = serializers.SerializerMethodField()

    # Nested packages
    plans = EventPackageSerializer(many=True, required=False)

    class Meta:
        model = Event
        fields = [
            "id",
            "heroImage",
            "eventName",
            "venue",
            "date",
            "time",
            "dressCode",
            "inclusions",
            "galleryImages",
            "plans",
        ]

    def get_venue(self, obj):
        return {
            "address": obj.detail.venue_address,
            "description": obj.detail.venue_description,
        }

    def get_time(self, obj):
        return {
            "guestArrival": obj.detail.guest_arrival_time,
            "programBegin": obj.detail.program_begins_time,
            "eventConclude": obj.detail.event_concludes_time,
        }

    def create(self, validated_data):
        # Extract event + packages
        plans_data = validated_data.pop("plans", [])
        hero_image = validated_data.pop("cover_image", None)
        event_name = validated_data.pop("event_name")
        event_date = validated_data.pop("event_date")
        dress_code = validated_data.pop("dress_code", "")
        inclusions = validated_data.pop("inclusions", [])
        gallery_images = validated_data.pop("gallery_images", [])

        request_data = self.context["request"].data
        venue = request_data.get("venue", {})
        time = request_data.get("time", {})

        detail = EventDetail.objects.create(
            venue_address=venue.get("address", ""),
            venue_description=venue.get("description", ""),
            guest_arrival_time=time.get("guestArrival", ""),
            program_begins_time=time.get("programBegin", ""),
            event_concludes_time=time.get("eventConclude", ""),
        )

        event = Event.objects.create(
            event_name=event_name,
            event_date=event_date,
            cover_image=hero_image,
            dress_code=dress_code,
            inclusions=inclusions,
            gallery_images=gallery_images,
            detail=detail,
        )

        # Create event packages
        for plan in plans_data:
            EventPackage.objects.create(
                event=event,
                plan_type=plan["plan_type"],
                plan_image=plan.get("plan_image"),
                description=plan.get("description", []),
                price=plan["price"],
                pricing_type=plan["pricing_type"],
                label=plan.get("label"),
            )

        return event

    def update(self, instance, validated_data):
        plans_data = validated_data.pop("plans", None)
        request_data = self.context["request"].data

        # Update Event
        instance.event_name = validated_data.get("event_name", instance.event_name)
        instance.event_date = validated_data.get("event_date", instance.event_date)
        instance.cover_image = validated_data.get("cover_image", instance.cover_image)
        instance.dress_code = validated_data.get("dress_code", instance.dress_code)
        instance.inclusions = validated_data.get("inclusions", instance.inclusions)
        instance.gallery_images = validated_data.get("gallery_images", instance.gallery_images)
        instance.save()

        # Update EventDetail
        if request_data.get("venue"):
            instance.detail.venue_address = request_data["venue"].get("address", instance.detail.venue_address)
            instance.detail.venue_description = request_data["venue"].get("description", instance.detail.venue_description)

        if request_data.get("time"):
            instance.detail.guest_arrival_time = request_data["time"].get("guestArrival", instance.detail.guest_arrival_time)
            instance.detail.program_begins_time = request_data["time"].get("programBegin", instance.detail.program_begins_time)
            instance.detail.event_concludes_time = request_data["time"].get("eventConclude", instance.detail.event_concludes_time)

        instance.detail.save()

        # Update Packages
        if plans_data is not None:
            instance.plans.all().delete()  # simple approach: delete old, recreate
            for plan in plans_data:
                EventPackage.objects.create(
                    event=instance,
                    plan_type=plan["plan_type"],
                    plan_image=plan.get("plan_image"),
                    description=plan.get("description", []),
                    price=plan["price"],
                    pricing_type=plan["pricing_type"],
                    label=plan.get("label"),
                )

        return instance





class CustomerSerializer(serializers.ModelSerializer):
    class Meta:
        model = Customer
        fields = ["id", "email", "name", "phone", "address"]

class EventOrderItemSerializer(serializers.ModelSerializer):
    class Meta:
        model = EventOrderItem
        fields = ["package", "quantity", "price", "total_price"]

class EventOrderSerializer(serializers.ModelSerializer):
    items = EventOrderItemSerializer(many=True, read_only=True)
    customer = CustomerSerializer(read_only=True)

    class Meta:
        model = EventOrder
        fields = ["order_id", "customer", "created_at", "total_amount", "items"]

class EventOrderCreateSerializer(serializers.Serializer):
    customer = CustomerSerializer()
    items = serializers.ListField(
        child=serializers.DictField(
            child=serializers.IntegerField(),
        )
    )

    def validate_items(self, value):
        for item in value:
            if "package" not in item or "quantity" not in item:
                raise serializers.ValidationError("Each item must contain package and quantity")
        return value


class GetCustomerSerializer(serializers.ModelSerializer):
    total_orders = serializers.SerializerMethodField()

    class Meta:
        model = Customer
        fields = [
            "id",
            "email",
            "name",
            "phone",
            "address",
            "created_at",
            "total_orders",
        ]

    def get_total_orders(self, obj):
        return obj.orders.count()
    
    
class PromoCodeSerializer(serializers.ModelSerializer):
    class Meta:
        model = PromoCode
        fields = "__all__"
        
        
class EventReportSerializer(serializers.ModelSerializer):
    total_guests = serializers.IntegerField()
    total_revenue = serializers.DecimalField(max_digits=12, decimal_places=2)
    rsvp_summary = serializers.DictField()

    class Meta:
        model = Event
        fields = ["id", "event_name", "event_date", "total_guests", "total_revenue", "rsvp_summary"]        





class ContactDetailSerializer(serializers.ModelSerializer):
    class Meta:
        model = ContactDetail
        fields = "__all__"

