from rest_framework import serializers
from .models import Venue, VenueDetail, VenueCard, Event, EventDetail, EventPackage, EventOrder, EventOrderItem, Customer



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
class EventDetailSerializer(serializers.ModelSerializer):
    class Meta:
        model = EventDetail
        fields = "__all__"


class EventPackageSerializer(serializers.ModelSerializer):
    class Meta:
        model = EventPackage
        fields = "__all__"


class EventSerializer(serializers.ModelSerializer):
    cover_image = serializers.SerializerMethodField()
    detail = EventDetailSerializer()
    package = EventPackageSerializer()

    class Meta:
        model = Event
        fields = ["id", "event_name", "event_date", "cover_image", "description", "detail", "package"]

    def get_cover_image(self, obj):
        request = self.context.get("request")
        if obj.cover_image and request:
            return request.build_absolute_uri(obj.cover_image.url)
        return None

    def create(self, validated_data):
        detail_data = validated_data.pop("detail")
        package_data = validated_data.pop("package")

        detail = EventDetail.objects.create(**detail_data)
        package = EventPackage.objects.create(**package_data)

        event = Event.objects.create(detail=detail, package=package, **validated_data)
        return event

    def update(self, instance, validated_data):
        detail_data = validated_data.pop("detail", None)
        package_data = validated_data.pop("package", None)

        # update Event fields
        for attr, value in validated_data.items():
            setattr(instance, attr, value)
        instance.save()

        # update EventDetail
        if detail_data:
            for attr, value in detail_data.items():
                setattr(instance.detail, attr, value)
            instance.detail.save()

        # update EventPackage
        if package_data:
            for attr, value in package_data.items():
                setattr(instance.package, attr, value)
            instance.package.save()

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


