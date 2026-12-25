from django.urls import path

from . import views

app_name = "network"

urlpatterns = [
    path("distributors/", views.DistributorListView.as_view(),
         name="distributor_list"),
    path("distributors/add/", views.DistributorCreateView.as_view(),
         name="distributor_add"),
    path("distributors/<int:pk>/", views.DistributorDetailView.as_view(),
         name="distributor_detail"),
    path("distributors/<int:pk>/status/", views.DistributorStatusView.as_view(),
         name="distributor_status"),
    path("dealers/", views.DealerListView.as_view(), name="dealer_list"),
    path("dealers/add/", views.DealerCreateView.as_view(), name="dealer_add"),
    path("dealers/<int:pk>/", views.DealerDetailView.as_view(),
         name="dealer_detail"),
    path("dealers/<int:pk>/status/", views.DealerStatusView.as_view(),
         name="dealer_status"),
]
