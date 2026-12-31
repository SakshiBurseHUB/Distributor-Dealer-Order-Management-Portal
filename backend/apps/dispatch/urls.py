from django.urls import path

from . import views

app_name = "dispatch"

urlpatterns = [
    path("picking/", views.picking_list, name="picking_list"),
    path("picking/<int:pk>/", views.packing_list, name="packing_list"),
    path("picking/<int:pk>/start/", views.start_picking_view, name="start_picking"),
]
