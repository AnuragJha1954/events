from django.shortcuts import render
from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import AllowAny
from django.template.loader import render_to_string
from rest_framework.response import Response
from rest_framework import status
from drf_yasg.utils import swagger_auto_schema
from drf_yasg import openapi
from django.core.mail import send_mail
from django.conf import settings
from .models import Venue, Event, EventDetail, EventPackage,VenueCard,VenueDetail, Customer, EventOrderItem, EventOrder
from .serializers import VenueSerializer, EventSerializer, EventOrderCreateSerializer, EventOrderSerializer


# Create your views here.

@swagger_auto_schema(
    method="get",
    operation_summary="List Venues",
    operation_description="Get a list of all venues with details and cards.",
    responses={200: VenueSerializer(many=True)},
)
@api_view(["GET"])
@permission_classes([AllowAny])
def list_venues(request):
    venues = Venue.objects.all()
    serializer = VenueSerializer(venues, many=True)
    return Response(serializer.data)


@swagger_auto_schema(
    method="get",
    operation_summary="Get Venue Details",
    operation_description="Retrieve details of a specific venue by ID.",
    manual_parameters=[
        openapi.Parameter("venue_id", openapi.IN_PATH, description="ID of the venue", type=openapi.TYPE_INTEGER),
    ],
    responses={
        200: VenueSerializer,
        404: "Venue not found"
    },
)
@api_view(["GET"])
@permission_classes([AllowAny])
def venue_detail(request, venue_id):
    try:
        venue = Venue.objects.get(id=venue_id)
    except Venue.DoesNotExist:
        return Response({"error": "Venue not found"}, status=status.HTTP_404_NOT_FOUND)

    serializer = VenueSerializer(venue)
    return Response(serializer.data)


@swagger_auto_schema(
    method="post",
    operation_summary="Create Venue",
    operation_description="Create a new venue along with details and cards.",
    request_body=VenueSerializer,
    responses={
        201: VenueSerializer,
        400: "Validation error"
    },
)
@api_view(["POST"])
@permission_classes([AllowAny])
def create_venue(request):
    serializer = VenueSerializer(data=request.data)
    if serializer.is_valid():
        venue = serializer.save()
        return Response(VenueSerializer(venue).data, status=status.HTTP_201_CREATED)
    return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)


@swagger_auto_schema(
    method="put",
    operation_summary="Update Venue",
    operation_description="Update an existing venue, its details, and its cards.",
    request_body=VenueSerializer,
    manual_parameters=[
        openapi.Parameter("venue_id", openapi.IN_PATH, description="ID of the venue", type=openapi.TYPE_INTEGER),
    ],
    responses={
        200: VenueSerializer,
        400: "Validation error",
        404: "Venue not found"
    },
)
@swagger_auto_schema(
    method="patch",
    operation_summary="Partial Update Venue",
    operation_description="Partially update a venue, its details, and its cards.",
    request_body=VenueSerializer,
    manual_parameters=[
        openapi.Parameter("venue_id", openapi.IN_PATH, description="ID of the venue", type=openapi.TYPE_INTEGER),
    ],
    responses={
        200: VenueSerializer,
        400: "Validation error",
        404: "Venue not found"
    },
)
@api_view(["PUT", "PATCH"])
@permission_classes([AllowAny])
def update_venue(request, venue_id):
    try:
        venue = Venue.objects.get(id=venue_id)
    except Venue.DoesNotExist:
        return Response({"error": "Venue not found"}, status=status.HTTP_404_NOT_FOUND)

    serializer = VenueSerializer(venue, data=request.data, partial=(request.method == "PATCH"))
    if serializer.is_valid():
        venue = serializer.save()
        return Response(VenueSerializer(venue).data)
    return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)


@swagger_auto_schema(
    method="delete",
    operation_summary="Delete Venue",
    operation_description="Delete a venue and all associated details/cards.",
    manual_parameters=[
        openapi.Parameter("venue_id", openapi.IN_PATH, description="ID of the venue", type=openapi.TYPE_INTEGER),
    ],
    responses={
        204: "Venue deleted successfully",
        404: "Venue not found"
    },
)
@api_view(["DELETE"])
@permission_classes([AllowAny])
def delete_venue(request, venue_id):
    try:
        venue = Venue.objects.get(id=venue_id)
    except Venue.DoesNotExist:
        return Response({"error": "Venue not found"}, status=status.HTTP_404_NOT_FOUND)

    venue.delete()
    return Response({"message": "Venue deleted successfully"}, status=status.HTTP_204_NO_CONTENT)




@swagger_auto_schema(
    method="get",
    responses={200: EventSerializer(many=True)},
    operation_summary="Get List of events",
    operation_description="Get list of all events"
)
@api_view(["GET"])
@permission_classes([AllowAny])
def get_events(request):
    events = Event.objects.all()
    serializer = EventSerializer(events, many=True)
    return Response(serializer.data)


@swagger_auto_schema(
    method="get",
    responses={200: EventSerializer()},
    operation_summary="Get Specific Event Details",
    operation_description="Get details of a particular event by ID"
)
@api_view(["GET"])
@permission_classes([AllowAny])
def get_event_detail(request, event_id):
    try:
        event = Event.objects.get(id=event_id)
    except Event.DoesNotExist:
        return Response({"error": "Event not found"}, status=status.HTTP_404_NOT_FOUND)

    serializer = EventSerializer(event)
    return Response(serializer.data)


@swagger_auto_schema(
    method="post",
    request_body=EventSerializer,
    responses={201: EventSerializer()},
    operation_summary="Create Event",
    operation_description="Create a new event with details and packages"
)
@api_view(["POST"])
@permission_classes([AllowAny])
def create_event(request):
    serializer = EventSerializer(data=request.data)
    if serializer.is_valid():
        serializer.save()
        return Response(serializer.data, status=status.HTTP_201_CREATED)
    return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)


@swagger_auto_schema(
    method="put",
    request_body=EventSerializer,
    responses={200: EventSerializer()},
    operation_summary="Update Event",
    operation_description="Update an existing event and its details/packages"
)
@api_view(["PUT"])
@permission_classes([AllowAny])
def update_event(request, event_id):
    try:
        event = Event.objects.get(id=event_id)
    except Event.DoesNotExist:
        return Response({"error": "Event not found"}, status=status.HTTP_404_NOT_FOUND)

    serializer = EventSerializer(event, data=request.data)
    if serializer.is_valid():
        serializer.save()
        return Response(serializer.data)
    return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)


@swagger_auto_schema(
    method="delete",
    responses={204: "Event deleted successfully"},
    operation_summary="Delete Venue",
    operation_description="Delete an event by ID"
)
@api_view(["DELETE"])
@permission_classes([AllowAny])
def delete_event(request, event_id):
    try:
        event = Event.objects.get(id=event_id)
    except Event.DoesNotExist:
        return Response({"error": "Event not found"}, status=status.HTTP_404_NOT_FOUND)

    event.delete()
    return Response({"message": "Event deleted successfully"}, status=status.HTTP_204_NO_CONTENT)


booking_request_body = openapi.Schema(
    type=openapi.TYPE_OBJECT,
    properties={
        "customer": openapi.Schema(
            type=openapi.TYPE_OBJECT,
            properties={
                "email": openapi.Schema(type=openapi.TYPE_STRING, example="john.doe@example.com"),
                "name": openapi.Schema(type=openapi.TYPE_STRING, example="John Doe"),
                "phone": openapi.Schema(type=openapi.TYPE_STRING, example="9876543210"),
                "address": openapi.Schema(type=openapi.TYPE_STRING, example="221B Baker Street, London"),
            },
            required=["email"],
        ),
        "bookings": openapi.Schema(
            type=openapi.TYPE_ARRAY,
            items=openapi.Schema(
                type=openapi.TYPE_OBJECT,
                properties={
                    "event_package_id": openapi.Schema(type=openapi.TYPE_INTEGER, example=3),
                    "quantity": openapi.Schema(type=openapi.TYPE_INTEGER, example=2),
                },
                required=["event_package_id", "quantity"],
            ),
        ),
    },
    required=["customer", "bookings"],
)

@swagger_auto_schema(
    method="post",
    operation_summary="Place an event booking",
    operation_description="Create a new event booking with customer details and package selections.",
    request_body=booking_request_body,
    responses={201: "Booking created successfully", 400: "Validation error"},
)
@api_view(["POST"])
@permission_classes([AllowAny])
def place_order(request):
    serializer = EventOrderCreateSerializer(data=request.data)
    if serializer.is_valid():
        customer_data = serializer.validated_data["customer"]
        items_data = serializer.validated_data["items"]

        # Create/get customer
        customer, created = Customer.objects.get_or_create(
            email=customer_data["email"], defaults=customer_data
        )
        if not created:
            for k, v in customer_data.items():
                setattr(customer, k, v)
            customer.save()

        # Create order
        order = EventOrder.objects.create(customer=customer)
        total_amount = 0

        for item in items_data:
            package = EventPackage.objects.get(id=item["package"])
            quantity = item["quantity"]
            price = package.price
            total_price = price * quantity

            EventOrderItem.objects.create(
                order=order, package=package, quantity=quantity,
                price=price, total_price=total_price
            )
            total_amount += total_price

        order.total_amount = total_amount
        order.save()

        # Send confirmation email
        html_message = render_to_string("emails/order_confirmation.html", {
            "order": order,
            "customer": customer,
            "items": order.items.all()
        })
        send_mail(
            subject=f"Order Confirmation - {order.order_id}",
            message="",
            from_email=settings.DEFAULT_FROM_EMAIL,
            recipient_list=[customer.email],
            html_message=html_message
        )

        return Response(EventOrderSerializer(order).data, status=status.HTTP_201_CREATED)
    return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)




@swagger_auto_schema(
    method="get",
    operation_summary="Get specific order details",
    operation_description="Get all the details of a specific order by order ID",
    responses={201: "Order fetched successfully", 400: "Validation error"},
)
@api_view(["GET"])
@permission_classes([AllowAny])
def order_details(request, order_id):
    try:
        order = EventOrder.objects.get(order_id=order_id)
    except EventOrder.DoesNotExist:
        return Response({"error": "Order not found"}, status=status.HTTP_404_NOT_FOUND)
    return Response(EventOrderSerializer(order).data)