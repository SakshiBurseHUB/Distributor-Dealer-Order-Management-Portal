from django.urls import path

from . import views

app_name = "inventory"

urlpatterns = [
    path("warehouses/", views.WarehouseListView.as_view(), name="warehouse_list"),
    path("warehouses/add/", views.WarehouseCreateView.as_view(), name="warehouse_add"),
    path("warehouses/<int:pk>/", views.WarehouseDetailView.as_view(), name="warehouse_detail"),
    path("warehouses/<int:pk>/stock/add/", views.add_stock_row, name="stock_add"),
]
