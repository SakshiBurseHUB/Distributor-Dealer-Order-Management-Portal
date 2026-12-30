from django.urls import path

from . import movement_views, replenishment_views, report_views, reservation_views, views

app_name = "inventory"

urlpatterns = [
    path("warehouses/", views.WarehouseListView.as_view(), name="warehouse_list"),
    path("warehouses/add/", views.WarehouseCreateView.as_view(), name="warehouse_add"),
    path("warehouses/<int:pk>/", views.WarehouseDetailView.as_view(), name="warehouse_detail"),
    path("warehouses/<int:pk>/stock/add/", views.add_stock_row, name="stock_add"),
    path("stock/<int:pk>/", movement_views.stock_detail, name="stock_detail"),
    path("stock/<int:pk>/move/", movement_views.record_stock_movement, name="stock_move"),
    path("stock/<int:pk>/reserve/", reservation_views.reserve_view, name="stock_reserve"),
    path("stock/<int:pk>/reorder/", report_views.set_reorder_level, name="stock_reorder"),
    path("stock/report/", report_views.stock_report, name="stock_report"),
    path("reservations/<int:pk>/release/", reservation_views.release_view, name="reservation_release"),
    path("reservations/<int:pk>/dispatch/", reservation_views.dispatch_view, name="reservation_dispatch"),
    path("replenishment/", replenishment_views.replenishment_list, name="replenishment_list"),
    path("replenishment/new/<int:pk>/", replenishment_views.replenishment_new, name="replenishment_new"),
    path("replenishment/<int:pk>/action/", replenishment_views.replenishment_action, name="replenishment_action"),
]
