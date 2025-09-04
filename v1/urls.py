from django.urls import path
from . import views

urlpatterns = [
    # Venue endpoints
    path("venues/", views.list_venues, name="list_venues"),
    path("venues/create/", views.create_venue, name="create_venue"),
    path("venues/<int:venue_id>/", views.venue_detail, name="venue_detail"),
    path("venues/<int:venue_id>/update/", views.update_venue, name="update_venue"),
    path("venues/<int:venue_id>/delete/", views.delete_venue, name="delete_venue"),
    
    # Event endpoints
    path("events/", views.get_events, name="get_events"),
    path("events/create/", views.create_event, name="create_event"),
    path("events/<int:event_id>/", views.get_event_detail, name="get_event_detail"),
    path("events/<int:event_id>/update/", views.update_event, name="update_event"),
    path("events/<int:event_id>/delete/", views.delete_event, name="delete_event"),
    
    #Order endpoints
    path("orders/place/", views.place_order, name="place_order"),
    path("orders/<str:order_id>/", views.order_details, name="order_details"),
]
