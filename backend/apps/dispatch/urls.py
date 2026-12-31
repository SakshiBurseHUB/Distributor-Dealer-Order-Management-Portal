from django.urls import path

from . import shipping_views, views

app_name = "dispatch"

urlpatterns = [
    path("picking/", views.picking_list, name="picking_list"),
    path("picking/<int:pk>/", views.packing_list, name="packing_list"),
    path("picking/<int:pk>/start/", views.start_picking_view, name="start_picking"),
    path("picking/<int:pk>/dispatch/", shipping_views.dispatch_view, name="dispatch"),
    path("shipments/", shipping_views.shipment_list, name="shipments"),
    path("shipments/<int:pk>/delivery/", shipping_views.delivery_view, name="delivery"),
]
