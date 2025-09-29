from rest_framework import serializers
from .models import Venue, VenueDetail, VenueCard, Event, EventDetail, EventPackage, EventOrder, EventOrderItem, Customer, PromoCode,ContactDetail,EventGalleryImage
import json



# -------- Venue Serializers --------
class VenueCardSerializer(serializers.ModelSerializer):
    cover_image = serializers.SerializerMethodField()
    id = serializers.IntegerField(read_only=True)  # Add ID

    class Meta:
        model = VenueCard
        fields = ["id", "title", "subtitle", "description", "cover_image"]
        
    def get_cover_image(self, obj):
        request = self.context.get("request")
        if obj.cover_image and request:
            return request.build_absolute_uri(obj.cover_image.url)
        elif obj.cover_image:
            return obj.cover_image.url
        return None


class VenueDetailSerializer(serializers.ModelSerializer):
    cards = VenueCardSerializer(many=True, required=False)
    cover_image = serializers.SerializerMethodField()
    id = serializers.IntegerField(read_only=True)  # Add ID

    class Meta:
        model = VenueDetail
        fields = ["id", "cover_image", "subtitle", "description", "why_choose_us", "cards"]
        
    def get_cover_image(self, obj):
        request = self.context.get("request")
        if obj.cover_image and request:
            return request.build_absolute_uri(obj.cover_image.url)
        elif obj.cover_image:
            return obj.cover_image.url
        return None


class VenueSerializer(serializers.ModelSerializer):
    detail = VenueDetailSerializer()
    cover_image = serializers.SerializerMethodField()
    id = serializers.IntegerField(read_only=True)  # Add ID

    class Meta:
        model = Venue
        fields = ["id", "name", "cover_image", "detail"]

    def create(self, validated_data):
        detail_data = validated_data.pop("detail")
        cards_data = detail_data.pop("cards", [])

        request = self.context.get("request")

        # VenueDetail image
        if request and 'detail_cover_image' in request.FILES:
            detail_data['cover_image'] = request.FILES['detail_cover_image']

        venue_detail = VenueDetail.objects.create(**detail_data)

        # VenueCard images
        for i, card in enumerate(cards_data):
            if request and f'card_{i}_cover_image' in request.FILES:
                card['cover_image'] = request.FILES[f'card_{i}_cover_image']
            VenueCard.objects.create(venue_detail=venue_detail, **card)

        # Venue image
        if request and 'cover_image' in request.FILES:
            validated_data['cover_image'] = request.FILES['cover_image']

        venue = Venue.objects.create(detail=venue_detail, **validated_data)
        return venue
    
    def get_cover_image(self, obj):
        request = self.context.get("request")
        if obj.cover_image and request:
            return request.build_absolute_uri(obj.cover_image.url)
        elif obj.cover_image:
            return obj.cover_image.url
        return None



# -------- Event Serializers --------

class EventGalleryImageSerializer(serializers.ModelSerializer):
    image = serializers.ImageField()

    class Meta:
        model = EventGalleryImage
        fields = ["id", "image"]
        
    def get_image(self, obj):
        request = self.context.get("request")
        if obj.image and request:
            return request.build_absolute_uri(obj.image.url)
        elif obj.image:
            return obj.image.url
        return None



class EventPackageSerializer(serializers.ModelSerializer):
    planType = serializers.CharField(source="plan_type")
    planImage = serializers.SerializerMethodField()
    description = serializers.JSONField()
    price = serializers.DecimalField(max_digits=10, decimal_places=2)
    pricingType = serializers.CharField(source="pricing_type")
    label = serializers.CharField(required=False, allow_blank=True, allow_null=True)
    id = serializers.IntegerField(read_only=True)

    class Meta:
        model = EventPackage
        fields = ["id", "planType", "planImage", "description", "price", "pricingType", "label"]

    def get_planImage(self, obj):
        request = self.context.get("request")
        if obj.plan_image and request:
            return request.build_absolute_uri(obj.plan_image.url)
        elif obj.plan_image:
            return obj.plan_image.url
        return None




class EventDetailSerializer(serializers.ModelSerializer):
    class Meta:
        model = EventDetail
        fields = ["venue_address", "venue_description", "guest_arrival_time", "program_begins_time", "event_concludes_time"]



class EventSerializer(serializers.ModelSerializer):
    heroImage = serializers.ImageField(source="cover_image", required=False, allow_null=True)
    eventName = serializers.CharField(source="event_name")
    date = serializers.CharField(source="event_date")
    dressCode = serializers.CharField(source="dress_code", required=False, allow_blank=True)
    inclusions = serializers.JSONField(required=False)

    galleryImages = serializers.SerializerMethodField()
    venue = serializers.SerializerMethodField()
    time = serializers.SerializerMethodField()
    plans = serializers.SerializerMethodField()

    class Meta:
        model = Event
        fields = [
            "id", "heroImage", "eventName", "venue", "date", "time",
            "dressCode", "inclusions", "galleryImages", "plans"
        ]

    def get_galleryImages(self, obj):
        request = self.context.get("request")
        return [request.build_absolute_uri(img.image.url) if request else img.image.url for img in obj.gallery_images.all()]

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

    def get_plans(self, obj):
        return EventPackageSerializer(obj.plans.all(), many=True, context=self.context).data

    def create(self, validated_data):
        request = self.context["request"]
        data = request.data

        # Parse venue/time
        venue = json.loads(data.get("venue", "{}")) if isinstance(data.get("venue"), str) else data.get("venue", {})
        time = json.loads(data.get("time", "{}")) if isinstance(data.get("time"), str) else data.get("time", {})

        # EventDetail
        detail = EventDetail.objects.create(
            venue_address=venue.get("address", ""),
            venue_description=venue.get("description", ""),
            guest_arrival_time=time.get("guestArrival", ""),
            program_begins_time=time.get("programBegin", ""),
            event_concludes_time=time.get("eventConclude", ""),
        )

        # Hero Image
        hero_image = request.FILES.get("heroImage")

        # Event
        event = Event.objects.create(
            event_name=validated_data.get("event_name"),
            event_date=validated_data.get("event_date"),
            cover_image=hero_image,
            dress_code=validated_data.get("dress_code", ""),
            inclusions=validated_data.get("inclusions", []),
            detail=detail,
        )

        # Gallery Images
        for file in request.FILES.getlist("galleryImages"):
            EventGalleryImage.objects.create(event=event, image=file)

        # Event Packages
        plans_data = data.get("plans", [])
        if isinstance(plans_data, str):
            plans_data = json.loads(plans_data)

        for idx, plan in enumerate(plans_data):
            plan_image = request.FILES.get(f"plan_{idx}_planImage")
            EventPackage.objects.create(
                event=event,
                plan_type=plan["planType"],
                plan_image=plan_image,
                description=plan.get("description", []),
                price=plan["price"],
                pricing_type=plan["pricingType"],
                label=plan.get("label"),
            )

        return event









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
    number_of_people = serializers.IntegerField(min_value=1, required=True)
    payment_id = serializers.CharField(required=False, allow_blank=True)
    payment_status = serializers.ChoiceField(
        choices=[("pending","Pending"), ("success","Success"), ("failed","Failed")],
        default="pending",
        required=False
    )
    promo_code = serializers.CharField(required=False, allow_blank=True)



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

