from django.urls import path

from . import discount_views, extra_views, price_views, quote_views, views

app_name = "products"

urlpatterns = [
    path("", views.ProductListView.as_view(), name="product_list"),
    path("add/", views.ProductCreateView.as_view(), name="product_add"),
    path("<int:pk>/", extra_views.product_detail, name="product_detail"),
    path("<int:pk>/edit/", views.ProductUpdateView.as_view(), name="product_edit"),
    path("<int:pk>/price-check/", quote_views.price_check, name="price_check"),
    path("<int:pk>/images/add/", extra_views.add_image, name="image_add"),
    path("images/<int:pk>/file/", extra_views.view_image, name="image_view"),
    path("images/<int:pk>/delete/", extra_views.delete_image, name="image_delete"),
    path("<int:pk>/specs/add/", extra_views.add_specification, name="spec_add"),
    path("specs/<int:pk>/delete/", extra_views.delete_specification, name="spec_delete"),
    path("<int:pk>/prices/add/", price_views.add_price_rule, name="price_add"),
    path("prices/<int:pk>/delete/", price_views.delete_price_rule, name="price_delete"),
    path("<int:pk>/discounts/add/", discount_views.add_discount, name="discount_add"),
    path("discounts/<int:pk>/delete/", discount_views.delete_discount, name="discount_delete"),
    path("categories/", views.CategoryListView.as_view(), name="category_list"),
    path("categories/add/", views.CategoryCreateView.as_view(), name="category_add"),
]
