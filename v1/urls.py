from django.urls import path
from . import views

urlpatterns = [
    # Venue endpoints
    path("venues/", views.list_venues, name="list_venues"),
    path("venues/create/", views.create_venue, name="create_venue"),
    path("venues/<int:venue_id>/", views.venue_detail, name="venue_detail"),
    path("venues/<int:venue_id>/update/", views.update_venue, name="update_venue"),
    path("venues/<int:venue_id>/delete/", views.delete_venue, name="delete_venue"),
    
    # Event CRUD
    path("events/", views.list_events, name="list-events"),
    path("events/create/", views.create_event, name="create-event"),
    path("events/<int:pk>/", views.get_event, name="get-event"),
    path("events/<int:pk>/update/", views.update_event, name="update-event"),
    path("events/<int:pk>/delete/", views.delete_event, name="delete-event"),

    # Package CRUD
    path("packages/", views.list_packages, name="list-packages"),
    path("packages/<int:pk>/", views.get_package, name="get-package"),
    path("packages/<int:pk>/update/", views.update_package, name="update-package"),
    path("packages/<int:pk>/delete/", views.delete_package, name="delete-package"),
    
    #Order endpoints
    path("orders/place/", views.place_order, name="place_order"),
    path("orders/<str:order_id>/", views.order_details, name="order_details"),
    
    #Order endpoints
    path("dashboard/", views.dashboard_data, name="dashboard-data"),
    
    #Customer endpoints
    path("customers/", views.customer_list, name="customer-list"),
    path("customers/<int:pk>/", views.customer_detail, name="customer-detail"),
    path("customers/create/", views.customer_create, name="customer-create"),
    path("customers/<int:pk>/update/", views.customer_update, name="customer-update"),
    path("customers/<int:pk>/delete/", views.customer_delete, name="customer-delete"),
    
    #Promocode endpoints
    path("promocodes/", views.promocode_list, name="promocode-list"),
    path("promocodes/create/", views.promocode_create, name="promocode-create"),
    path("promocodes/<int:pk>/", views.promocode_detail, name="promocode-detail"),
    path("promocodes/<int:pk>/update/", views.promocode_update, name="promocode-update"),
    path("promocodes/<int:pk>/delete/", views.promocode_delete, name="promocode-delete"),
    
    #EventWiseReport endpoints
    path("reports/events/", views.event_report, name="event-report"),
    
    #Contact Us endpoints
    path("contacts/", views.list_contacts, name="list_contacts"),
    path("contacts/create/", views.create_contact, name="create_contact"),
    path("contacts/<int:pk>/", views.get_contact, name="get_contact"),
    path("contacts/<int:pk>/update/", views.update_contact, name="update_contact"),
    path("contacts/<int:pk>/delete/", views.delete_contact, name="delete_contact"),
]
