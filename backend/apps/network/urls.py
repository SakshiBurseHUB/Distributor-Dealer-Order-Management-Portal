from django.urls import path

from . import views

app_name = "network"

urlpatterns = [
    path("distributors/", views.DistributorListView.as_view(),
         name="distributor_list"),
    path("distributors/add/", views.DistributorCreateView.as_view(),
         name="distributor_add"),
]
