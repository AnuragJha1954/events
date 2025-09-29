from django.shortcuts import render
from rest_framework.decorators import api_view, permission_classes, parser_classes
from rest_framework.permissions import AllowAny
from django.template.loader import render_to_string
from rest_framework.response import Response
from rest_framework import status
from drf_yasg.utils import swagger_auto_schema
from drf_yasg import openapi
from django.core.mail import send_mail
from django.conf import settings
from .models import Venue, Event, EventDetail, EventPackage,VenueCard,VenueDetail, Customer, EventOrderItem, EventOrder, PromoCode,ContactDetail,EventGalleryImage
from .serializers import VenueSerializer, EventSerializer, EventOrderCreateSerializer, EventOrderSerializer, GetCustomerSerializer, PromoCodeSerializer,EventReportSerializer,EventPackageSerializer,ContactDetailSerializer
from django.db.models import Count, Q, Sum
from rest_framework.pagination import PageNumberPagination
from rest_framework.parsers import MultiPartParser, FormParser, JSONParser
import json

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
@parser_classes([MultiPartParser, FormParser, JSONParser])
def create_venue(request):
    data = request.data.copy()

    # ----------------------------
    # Step 1: Parse `detail` JSON if sent as string
    # ----------------------------
    if "detail" in data and isinstance(data["detail"], str):
        try:
            data["detail"] = json.loads(data["detail"])
        except json.JSONDecodeError:
            return Response({"detail": "Invalid JSON for detail"}, status=status.HTTP_400_BAD_REQUEST)

    detail_data = data.get("detail", {})
    cards_data = detail_data.pop("cards", [])

    # ----------------------------
    # Step 2: Attach images from request.FILES
    # ----------------------------
    if "cover_image" in request.FILES:
        data["cover_image"] = request.FILES["cover_image"]

    if "detail_cover_image" in request.FILES:
        detail_data["cover_image"] = request.FILES["detail_cover_image"]

    for i, card in enumerate(cards_data):
        card_file = request.FILES.get(f"card_{i}_cover_image")
        if card_file:
            card["cover_image"] = card_file

    # ----------------------------
    # Step 3: Create objects manually
    # ----------------------------
    venue_detail = VenueDetail.objects.create(**detail_data)

    for card in cards_data:
        VenueCard.objects.create(venue_detail=venue_detail, **card)

    venue = Venue.objects.create(
        name=data.get("name"),
        cover_image=data.get("cover_image"),
        detail=venue_detail
    )

    # ----------------------------
    # Step 4: Serialize and return response
    # ----------------------------
    serializer = VenueSerializer(venue, context={"request": request})
    return Response(serializer.data, status=status.HTTP_201_CREATED)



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




# -------------------- Event CRUD --------------------

@swagger_auto_schema(
    method="post",
    request_body=EventSerializer,
    responses={201: EventSerializer, 400: "Bad Request"},
    operation_description="Create a new Event along with EventDetail."
)
@api_view(["POST"])
@permission_classes([AllowAny])
@parser_classes([MultiPartParser, FormParser])
def create_event(request):
    data = request.data

    # ----------------------------
    # Parse JSON fields manually
    # ----------------------------
    def parse_json(field_name):
        value = data.get(field_name, {})
        if isinstance(value, str):
            try:
                return json.loads(value)
            except json.JSONDecodeError:
                return {}
        return value

    venue_data = parse_json("venue")
    time_data = parse_json("time")
    plans_json = parse_json("plans")  # original JSON without images
    inclusions_data = parse_json("inclusions")

    # ----------------------------
    # Create EventDetail
    # ----------------------------
    event_detail = EventDetail.objects.create(
        venue_address=venue_data.get("address", ""),
        venue_description=venue_data.get("description", ""),
        guest_arrival_time=time_data.get("guestArrival", ""),
        program_begins_time=time_data.get("programBegin", ""),
        event_concludes_time=time_data.get("eventConclude", "")
    )

    # ----------------------------
    # Create Event with hero image
    # ----------------------------
    hero_image = request.FILES.get("heroImage")
    print(hero_image)
    event = Event.objects.create(
        event_name=data.get("eventName", ""),
        event_date=data.get("date", ""),
        cover_image=hero_image,
        dress_code=data.get("dressCode", ""),
        inclusions=inclusions_data if isinstance(inclusions_data, list) else [],
        detail=event_detail
    )

    # ----------------------------
    # Create gallery images
    # ----------------------------
    gallery_files = request.FILES.getlist("galleryImages")
    gallery_list = []
    for file in gallery_files:
        gallery = EventGalleryImage.objects.create(event=event, image=file)
        gallery_list.append(request.build_absolute_uri(gallery.image.url))

    # ----------------------------
    # Manually construct plans with images
    # ----------------------------
    packages_list = []
    for idx, plan_json in enumerate(plans_json):
        # Take image from separate form-data field
        plan_image = request.FILES.get(f"plan_{idx}_planImage")

        # Construct plan manually
        package = EventPackage.objects.create(
            event=event,
            plan_type=plan_json.get("planType"),
            plan_image=plan_image,
            description=plan_json.get("description", []),
            price=plan_json.get("price", 0),
            pricing_type=plan_json.get("pricingType", ""),
            label=plan_json.get("label", "")
        )

        packages_list.append({
            "id": package.id,
            "planType": package.plan_type,
            "planImage": request.build_absolute_uri(package.plan_image.url) if package.plan_image else None,
            "description": package.description,
            "price": str(package.price),
            "pricingType": package.pricing_type,
            "label": package.label
        })

    # ----------------------------
    # Build response with absolute URLs
    # ----------------------------
    response_data = {
        "id": event.id,
        "heroImage": request.build_absolute_uri(event.cover_image.url) if event.cover_image else None,
        "eventName": event.event_name,
        "venue": {
            "address": event.detail.venue_address,
            "description": event.detail.venue_description
        },
        "date": event.event_date,
        "time": {
            "guestArrival": event.detail.guest_arrival_time,
            "programBegin": event.detail.program_begins_time,
            "eventConclude": event.detail.event_concludes_time
        },
        "dressCode": event.dress_code,
        "inclusions": event.inclusions,
        "galleryImages": gallery_list,
        "plans": packages_list
    }

    return Response(response_data, status=status.HTTP_201_CREATED)


@swagger_auto_schema(
    method="get",
    responses={200: EventSerializer(many=True)},
    operation_description="List all events."
)
@api_view(["GET"])
@permission_classes([AllowAny])
def list_events(request):
    events = Event.objects.all()
    serializer = EventSerializer(events, many=True, context={"request": request})
    return Response(serializer.data)


@swagger_auto_schema(
    method="get",
    manual_parameters=[openapi.Parameter("pk", openapi.IN_PATH, description="Event ID", type=openapi.TYPE_INTEGER)],
    responses={200: EventSerializer, 404: "Not Found"},
    operation_description="Retrieve an event by ID."
)
@api_view(["GET"])
@permission_classes([AllowAny])
def get_event(request, pk):
    try:
        event = Event.objects.get(pk=pk)
    except Event.DoesNotExist:
        return Response({"error": "Event not found"}, status=status.HTTP_404_NOT_FOUND)

    serializer = EventSerializer(event, context={"request": request})
    return Response(serializer.data)


@swagger_auto_schema(
    method="put",
    request_body=EventSerializer,
    responses={200: EventSerializer, 400: "Bad Request"},
    operation_description="Update an existing Event and its details."
)
@api_view(["PUT", "PATCH"])
@permission_classes([AllowAny])
def update_event(request, pk):
    try:
        event = Event.objects.get(pk=pk)
    except Event.DoesNotExist:
        return Response({"error": "Event not found"}, status=status.HTTP_404_NOT_FOUND)

    serializer = EventSerializer(event, data=request.data, partial=True, context={"request": request})
    if serializer.is_valid():
        event = serializer.save()

        # ✅ Add new gallery images
        gallery_files = request.FILES.getlist("galleryImages")
        for file in gallery_files:
            EventGalleryImage.objects.create(event=event, image=file)

        # ✅ Remove selected gallery images
        remove_ids = request.data.get("removeGalleryIds", [])
        if isinstance(remove_ids, str):
            # In case frontend sends it as JSON string
            import json
            try:
                remove_ids = json.loads(remove_ids)
            except Exception:
                remove_ids = []
        if isinstance(remove_ids, list):
            EventGalleryImage.objects.filter(event=event, id__in=remove_ids).delete()

        return Response(EventSerializer(event, context={"request": request}).data)

    return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)


@swagger_auto_schema(
    method="delete",
    manual_parameters=[openapi.Parameter("pk", openapi.IN_PATH, description="Event ID", type=openapi.TYPE_INTEGER)],
    responses={204: "No Content", 404: "Not Found"},
    operation_description="Delete an Event by ID."
)
@api_view(["DELETE"])
@permission_classes([AllowAny])
def delete_event(request, pk):
    try:
        event = Event.objects.get(pk=pk)
    except Event.DoesNotExist:
        return Response({"error": "Event not found"}, status=status.HTTP_404_NOT_FOUND)

    event.delete()
    return Response({"message": "Event deleted successfully"}, status=status.HTTP_204_NO_CONTENT)


# -------------------- Package CRUD --------------------
@swagger_auto_schema(
    method="get",
    responses={200: EventPackageSerializer(many=True)},
    operation_description="List all Packages.",
)

@api_view(["GET"])
@permission_classes([AllowAny])
def list_packages(request):
    packages = EventPackage.objects.all()
    serializer = EventPackageSerializer(packages, many=True)
    return Response(serializer.data)

@swagger_auto_schema(
    method="get",
    manual_parameters=[
        openapi.Parameter("pk", openapi.IN_PATH, description="Package ID", type=openapi.TYPE_INTEGER)
    ],
    responses={200: EventPackageSerializer, 404: "Not Found"},
    operation_description="Retrieve an Event Package by ID."
)
@api_view(["GET"])
@permission_classes([AllowAny])
def get_package(request, pk):
    try:
        package = EventPackage.objects.get(pk=pk)
    except EventPackage.DoesNotExist:
        return Response({"error": "Package not found"}, status=status.HTTP_404_NOT_FOUND)

    serializer = EventPackageSerializer(package)
    return Response(serializer.data)


@swagger_auto_schema(
    method="put",
    request_body=EventPackageSerializer,
    responses={200: EventPackageSerializer, 400: "Bad Request"},
    operation_description="Update an Event Package."
)
@api_view(["PUT", "PATCH"])
@permission_classes([AllowAny])
def update_package(request, pk):
    try:
        package = EventPackage.objects.get(pk=pk)
    except EventPackage.DoesNotExist:
        return Response({"error": "Package not found"}, status=status.HTTP_404_NOT_FOUND)

    serializer = EventPackageSerializer(package, data=request.data, partial=True)
    if serializer.is_valid():
        serializer.save()
        return Response(serializer.data)
    return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)


@swagger_auto_schema(
    method="delete",
    manual_parameters=[
        openapi.Parameter("pk", openapi.IN_PATH, description="Package ID", type=openapi.TYPE_INTEGER)
    ],
    responses={204: "No Content", 404: "Not Found"},
    operation_description="Delete an Event Package by ID."
)
@api_view(["DELETE"])
@permission_classes([AllowAny])
def delete_package(request, pk):
    try:
        package = EventPackage.objects.get(pk=pk)
    except EventPackage.DoesNotExist:
        return Response({"error": "Package not found"}, status=status.HTTP_404_NOT_FOUND)

    package.delete()
    return Response({"message": "Package deleted successfully"}, status=status.HTTP_204_NO_CONTENT)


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
        promo_code_value = serializer.validated_data.get("promo_code")
        number_of_people = serializer.validated_data.get("number_of_people", 1)
        payment_id = serializer.validated_data.get("payment_id", None)
        payment_status = serializer.validated_data.get("payment_status", "pending")

        # Get or create customer (do NOT update if exists)
        customer, created = Customer.objects.get_or_create(
            email=customer_data["email"],
            defaults=customer_data  # only used if new
        )

        # Create order
        order = EventOrder.objects.create(
            customer=customer,
            number_of_people=number_of_people,
            payment_id=payment_id,
            payment_status=payment_status
        )
        total_amount = 0

        # Create order items
        for item in items_data:
            package = EventPackage.objects.get(id=item["package"])
            quantity = item["quantity"]
            price = package.price  # replace with actual price field
            total_price = price * quantity

            EventOrderItem.objects.create(
                order=order,
                package=package,
                quantity=quantity,
                price=price,
                total_price=total_price
            )
            total_amount += total_price

        discount_applied = 0
        applied_promo = None

        # Promo code handling
        if promo_code_value:
            try:
                promo = PromoCode.objects.get(code=promo_code_value)
                if promo.is_valid():
                    discount_applied = (promo.discount_percent / 100) * total_amount
                    if promo.max_discount_amount and discount_applied > promo.max_discount_amount:
                        discount_applied = promo.max_discount_amount
                    total_amount -= discount_applied
                    applied_promo = promo
                    promo.usage_count += 1
                    promo.save()
                else:
                    return Response({"error": "Promo code is invalid or expired."}, status=400)
            except PromoCode.DoesNotExist:
                return Response({"error": "Promo code not found."}, status=404)

        # Save final total
        order.total_amount = total_amount
        order.save()

        # Send confirmation email (optional)
        html_message = render_to_string("order_confirmation.html", {
            "order": order,
            "customer": customer,
            "items": order.items.all(),
            "discount_applied": discount_applied,
            "promo_code": applied_promo.code if applied_promo else None,
        })
        send_mail(
            subject=f"Order Confirmation - {order.order_id}",
            message="",
            from_email=settings.DEFAULT_FROM_EMAIL,
            recipient_list=[customer.email],
            html_message=html_message
        )

        response_data = EventOrderSerializer(order).data
        response_data["discount_applied"] = float(discount_applied)
        response_data["promo_code"] = applied_promo.code if applied_promo else None
        response_data["payment_id"] = payment_id
        response_data["payment_status"] = payment_status
        response_data["number_of_people"] = number_of_people

        return Response(response_data, status=201)

    return Response(serializer.errors, status=400)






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







class StandardResultsSetPagination(PageNumberPagination):
    page_size = 10
    page_size_query_param = "page_size"
    max_page_size = 50

@swagger_auto_schema(
    method="get",
    operation_summary="Get Customer List with Search and Pagination",
    manual_parameters=[
        openapi.Parameter(
            "search",
            openapi.IN_QUERY,
            description="Search customers by name, email, or phone",
            type=openapi.TYPE_STRING,
        ),
        openapi.Parameter(
            "page",
            openapi.IN_QUERY,
            description="Page number for pagination",
            type=openapi.TYPE_INTEGER,
        ),
        openapi.Parameter(
            "page_size",
            openapi.IN_QUERY,
            description="Number of records per page",
            type=openapi.TYPE_INTEGER,
        ),
    ],
    responses={200: "List of customers with summary stats"},
)
@api_view(["GET"])
@permission_classes([AllowAny])
def customer_list(request):
    """
    List all customers with search, pagination, and summary stats.
    """
    search = request.GET.get("search", "")

    customers = Customer.objects.all()

    if search:
        customers = customers.filter(
            Q(name__icontains=search)
            | Q(email__icontains=search)
            | Q(phone__icontains=search)
        )

    paginator = StandardResultsSetPagination()
    result_page = paginator.paginate_queryset(customers, request)
    serializer = GetCustomerSerializer(result_page, many=True)

    # Summary stats
    total_customers = Customer.objects.count()
    active_customers = (
        Customer.objects.annotate(order_count=Count("orders"))
        .filter(order_count__gt=0)
        .count()
    )

    return paginator.get_paginated_response(
        {
            "customers": serializer.data,
            "total_customers": total_customers,
            "active_customers": active_customers,
        }
    )





@swagger_auto_schema(
    method="get",
    operation_summary="Get specific customer details",
    responses={200: GetCustomerSerializer(), 404: "Customer not found"},
)
@api_view(["GET"])
@permission_classes([AllowAny])
def customer_detail(request, pk):
    """
    Retrieve a single customer.
    """
    try:
        customer = Customer.objects.get(pk=pk)
    except Customer.DoesNotExist:
        return Response({"error": "Customer not found"}, status=status.HTTP_404_NOT_FOUND)

    serializer = GetCustomerSerializer(customer)
    return Response(serializer.data)



@swagger_auto_schema(
    method="post",
    operation_summary="Create a new customer",
    request_body=GetCustomerSerializer,
    responses={201: GetCustomerSerializer(), 400: "Validation error"},
)
@api_view(["POST"])
@permission_classes([AllowAny])
def customer_create(request):
    """
    Create a new customer.
    """
    serializer = GetCustomerSerializer(data=request.data)
    if serializer.is_valid():
        serializer.save()
        return Response(serializer.data, status=status.HTTP_201_CREATED)
    return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)




@swagger_auto_schema(
    method="put",
    operation_summary="Update customer details",
    request_body=GetCustomerSerializer,
    responses={200: GetCustomerSerializer(), 400: "Validation error", 404: "Customer not found"},
)
@swagger_auto_schema(
    method="patch",
    operation_summary="Update customer details",
    request_body=GetCustomerSerializer,
    responses={200: GetCustomerSerializer(), 400: "Validation error", 404: "Customer not found"},
)
@api_view(["PUT", "PATCH"])
@permission_classes([AllowAny])
def customer_update(request, pk):
    """
    Update customer details.
    """
    try:
        customer = Customer.objects.get(pk=pk)
    except Customer.DoesNotExist:
        return Response({"error": "Customer not found"}, status=status.HTTP_404_NOT_FOUND)

    serializer = GetCustomerSerializer(customer, data=request.data, partial=True)
    if serializer.is_valid():
        serializer.save()
        return Response(serializer.data)
    return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)





@swagger_auto_schema(
    method="delete",
    operation_summary="Delete a customer",
    responses={204: "Customer deleted successfully", 404: "Customer not found"},
)
@api_view(["DELETE"])
@permission_classes([AllowAny])
def customer_delete(request, pk):
    """
    Delete a customer.
    """
    try:
        customer = Customer.objects.get(pk=pk)
    except Customer.DoesNotExist:
        return Response({"error": "Customer not found"}, status=status.HTTP_404_NOT_FOUND)

    customer.delete()
    return Response({"message": "Customer deleted successfully"}, status=status.HTTP_204_NO_CONTENT)





@swagger_auto_schema(
    method="get",
    operation_summary="Get dashboard statistics",
    operation_description="Returns overall dashboard stats including sales, customers, events, orders, top package, and recent orders.",
    responses={
        200: openapi.Schema(
            type=openapi.TYPE_OBJECT,
            properties={
                "total_sales": openapi.Schema(type=openapi.TYPE_NUMBER, description="Total sales amount"),
                "total_customers": openapi.Schema(type=openapi.TYPE_INTEGER, description="Total customers"),
                "active_customers": openapi.Schema(type=openapi.TYPE_INTEGER, description="Customers who placed at least 1 order"),
                "total_events": openapi.Schema(type=openapi.TYPE_INTEGER, description="Total number of events"),
                "total_orders": openapi.Schema(type=openapi.TYPE_INTEGER, description="Total number of orders"),
                "total_packages": openapi.Schema(type=openapi.TYPE_INTEGER, description="Total number of packages"),
                "top_package": openapi.Schema(
                    type=openapi.TYPE_OBJECT,
                    description="Most frequently ordered package",
                    properties={
                        "package__package_name": openapi.Schema(type=openapi.TYPE_STRING),
                        "total_quantity": openapi.Schema(type=openapi.TYPE_INTEGER),
                    },
                ),
                "recent_orders": openapi.Schema(
                    type=openapi.TYPE_ARRAY,
                    items=openapi.Items(
                        type=openapi.TYPE_OBJECT,
                        properties={
                            "order_id": openapi.Schema(type=openapi.TYPE_STRING),
                            "customer__name": openapi.Schema(type=openapi.TYPE_STRING),
                            "total_amount": openapi.Schema(type=openapi.TYPE_NUMBER),
                            "created_at": openapi.Schema(type=openapi.TYPE_STRING, format="date-time"),
                        },
                    ),
                ),
            },
        )
    },
)
@api_view(["GET"])
@permission_classes([AllowAny])
def dashboard_data(request):
    """
    Dashboard stats including sales, customers, events, orders, and packages.
    """

    # ----------------------------
    # Total sales
    # ----------------------------
    total_sales = EventOrder.objects.aggregate(total=Sum("total_amount"))["total"] or 0

    # ----------------------------
    # Customers stats
    # ----------------------------
    total_customers = Customer.objects.count()
    active_customers = (
        Customer.objects.annotate(order_count=Count("orders"))
        .filter(order_count__gt=0)
        .count()
    )

    # ----------------------------
    # Event stats
    # ----------------------------
    total_events = Event.objects.count()
    total_packages = EventPackage.objects.count()
    total_orders = EventOrder.objects.count()

    # ----------------------------
    # Top ordered package
    # ----------------------------
    top_package = (
        EventOrderItem.objects.values("package__plan_type")
        .annotate(total_quantity=Sum("quantity"))
        .order_by("-total_quantity")
        .first()
    )
    if top_package:
        top_package_data = {
            "planType": top_package["package__plan_type"],
            "total_quantity": top_package["total_quantity"]
        }
    else:
        top_package_data = None

    # ----------------------------
    # Recent 5 orders
    # ----------------------------
    recent_orders = (
        EventOrder.objects.select_related("customer")
        .order_by("-created_at")[:5]
        .values(
            "order_id",
            "customer__name",
            "customer__email",
            "total_amount",
            "created_at"
        )
    )

    # ----------------------------
    # Build response
    # ----------------------------
    data = {
        "total_sales": total_sales,
        "total_customers": total_customers,
        "active_customers": active_customers,
        "total_events": total_events,
        "total_orders": total_orders,
        "total_packages": total_packages,
        "top_package": top_package_data,
        "recent_orders": list(recent_orders),
    }

    return Response(data)






@swagger_auto_schema(
    method="get",
    operation_summary="List all promo codes",
    responses={200: PromoCodeSerializer(many=True)},
)
@api_view(["GET"])
@permission_classes([AllowAny])
def promocode_list(request):
    promocodes = PromoCode.objects.all().order_by("-valid_until")
    serializer = PromoCodeSerializer(promocodes, many=True)
    return Response(serializer.data)


@swagger_auto_schema(
    method="get",
    operation_summary="Retrieve promo code details",
    responses={200: PromoCodeSerializer(), 404: "Not Found"},
)
@api_view(["GET"])
@permission_classes([AllowAny])
def promocode_detail(request, pk):
    try:
        promocode = PromoCode.objects.get(pk=pk)
    except PromoCode.DoesNotExist:
        return Response({"error": "PromoCode not found"}, status=status.HTTP_404_NOT_FOUND)

    serializer = PromoCodeSerializer(promocode)
    return Response(serializer.data)


@swagger_auto_schema(
    method="post",
    operation_summary="Create a new promo code",
    request_body=PromoCodeSerializer,
    responses={201: PromoCodeSerializer(), 400: "Validation Error"},
)
@api_view(["POST"])
@permission_classes([AllowAny])
def promocode_create(request):
    serializer = PromoCodeSerializer(data=request.data)
    if serializer.is_valid():
        serializer.save()
        return Response(serializer.data, status=status.HTTP_201_CREATED)
    return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)


@swagger_auto_schema(
    method="put",
    operation_summary="Update a promo code",
    request_body=PromoCodeSerializer,
    responses={200: PromoCodeSerializer(), 400: "Validation Error", 404: "Not Found"},
)
@swagger_auto_schema(
    method="patch",
    operation_summary="Partially update a promo code",
    request_body=PromoCodeSerializer,
    responses={200: PromoCodeSerializer(), 400: "Validation Error", 404: "Not Found"},
)
@api_view(["PUT", "PATCH"])
@permission_classes([AllowAny])
def promocode_update(request, pk):
    try:
        promocode = PromoCode.objects.get(pk=pk)
    except PromoCode.DoesNotExist:
        return Response({"error": "PromoCode not found"}, status=status.HTTP_404_NOT_FOUND)

    serializer = PromoCodeSerializer(promocode, data=request.data, partial=True)
    if serializer.is_valid():
        serializer.save()
        return Response(serializer.data)
    return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)


@swagger_auto_schema(
    method="delete",
    operation_summary="Delete a promo code",
    responses={204: "Deleted", 404: "Not Found"},
)
@api_view(["DELETE"])
@permission_classes([AllowAny])
def promocode_delete(request, pk):
    try:
        promocode = PromoCode.objects.get(pk=pk)
    except PromoCode.DoesNotExist:
        return Response({"error": "PromoCode not found"}, status=status.HTTP_404_NOT_FOUND)

    promocode.delete()
    return Response({"message": "PromoCode deleted successfully"}, status=status.HTTP_204_NO_CONTENT)






@swagger_auto_schema(
    method="get",
    operation_summary="Event-wise Reporting",
    manual_parameters=[
        openapi.Parameter("event_id", openapi.IN_QUERY, description="Filter by event ID", type=openapi.TYPE_INTEGER)
    ],
    responses={200: EventReportSerializer(many=True)},
)
@api_view(["GET"])
@permission_classes([AllowAny])
def event_report(request):
    """
    Event-wise reporting with guest count, revenue, and RSVP summary.
    """
    event_id = request.GET.get("event_id")

    events = Event.objects.all()
    if event_id:
        events = events.filter(id=event_id)

    reports = []
    for event in events:
        items = EventOrderItem.objects.filter(package__events=event)

        total_guests = items.aggregate(total=Sum("quantity"))["total"] or 0
        total_revenue = items.aggregate(total=Sum("total_price"))["total"] or 0

        rsvp_summary = {
            "confirmed": items.filter(rsvp_status="confirmed").aggregate(total=Sum("quantity"))["total"] or 0,
            "pending": items.filter(rsvp_status="pending").aggregate(total=Sum("quantity"))["total"] or 0,
            "cancelled": items.filter(rsvp_status="cancelled").aggregate(total=Sum("quantity"))["total"] or 0,
        }

        reports.append({
            "id": event.id,
            "event_name": event.event_name,
            "event_date": event.event_date,
            "total_guests": total_guests,
            "total_revenue": total_revenue,
            "rsvp_summary": rsvp_summary,
        })

    return Response(reports)





# Create Contact Detail
@swagger_auto_schema(
    method="post",
    request_body=ContactDetailSerializer,
    responses={201: ContactDetailSerializer, 400: "Validation Error"},
    operation_description="Create a new Contact Detail entry."
)
@api_view(["POST"])
@permission_classes([AllowAny])
def create_contact(request):
    serializer = ContactDetailSerializer(data=request.data)
    if serializer.is_valid():
        contact = serializer.save()

        # Prepare email content
        subject = "New Contact Entry Done"
        message = f"""
        New contact has been submitted:

        Name: {contact.name}
        Email: {contact.email}
        Phone: {contact.phone}
        Inquiry Type: {contact.inquiry_type}
        Budget: {contact.budget}
        Event Date: {contact.event_date}
        Guest Count: {contact.guest_count}
        BYG Space: {contact.byg_space}
        Event Vision: {contact.event_vision}
        Privacy Consent: {contact.privacy_consent}
        """

        # Send email
        send_mail(
            subject=subject,
            message=message,
            from_email=settings.DEFAULT_FROM_EMAIL,
            recipient_list=["anurag2001jha@gmail.com"],
            fail_silently=False,
        )

        return Response(serializer.data, status=status.HTTP_201_CREATED)
    
    return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)


# List Contact Details
@swagger_auto_schema(
    method="get",
    responses={200: ContactDetailSerializer(many=True)},
    operation_description="List all Contact Detail entries."
)
@api_view(["GET"])
@permission_classes([AllowAny])
def list_contacts(request):
    contacts = ContactDetail.objects.all()
    serializer = ContactDetailSerializer(contacts, many=True)
    return Response(serializer.data)


# Retrieve a Contact Detail
@swagger_auto_schema(
    method="get",
    manual_parameters=[openapi.Parameter("pk", openapi.IN_PATH, description="Contact ID", type=openapi.TYPE_INTEGER)],
    responses={200: ContactDetailSerializer, 404: "Not Found"},
    operation_description="Retrieve a single Contact Detail by ID."
)
@api_view(["GET"])
@permission_classes([AllowAny])
def get_contact(request, pk):
    try:
        contact = ContactDetail.objects.get(pk=pk)
    except ContactDetail.DoesNotExist:
        return Response({"error": "Contact not found"}, status=status.HTTP_404_NOT_FOUND)

    serializer = ContactDetailSerializer(contact)
    return Response(serializer.data)


# Update a Contact Detail
@swagger_auto_schema(
    method="put",
    request_body=ContactDetailSerializer,
    responses={200: ContactDetailSerializer, 400: "Validation Error", 404: "Not Found"},
    operation_description="Update an existing Contact Detail."
)
@swagger_auto_schema(
    method="patch",
    request_body=ContactDetailSerializer,
    responses={200: ContactDetailSerializer, 400: "Validation Error", 404: "Not Found"},
    operation_description="Partially update an existing Contact Detail."
)
@api_view(["PUT", "PATCH"])
@permission_classes([AllowAny])
def update_contact(request, pk):
    try:
        contact = ContactDetail.objects.get(pk=pk)
    except ContactDetail.DoesNotExist:
        return Response({"error": "Contact not found"}, status=status.HTTP_404_NOT_FOUND)

    serializer = ContactDetailSerializer(contact, data=request.data, partial=True)
    if serializer.is_valid():
        serializer.save()
        return Response(serializer.data)
    return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)


# Delete a Contact Detail
@swagger_auto_schema(
    method="delete",
    manual_parameters=[openapi.Parameter("pk", openapi.IN_PATH, description="Contact ID", type=openapi.TYPE_INTEGER)],
    responses={204: "Deleted", 404: "Not Found"},
    operation_description="Delete a Contact Detail by ID."
)
@api_view(["DELETE"])
@permission_classes([AllowAny])
def delete_contact(request, pk):
    try:
        contact = ContactDetail.objects.get(pk=pk)
    except ContactDetail.DoesNotExist:
        return Response({"error": "Contact not found"}, status=status.HTTP_404_NOT_FOUND)

    contact.delete()
    return Response(status=status.HTTP_204_NO_CONTENT)



