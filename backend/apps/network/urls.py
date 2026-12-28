from django.urls import path

from . import credit_views, document_views, views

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
    # Documents
    path("distributors/<int:pk>/documents/", document_views.documents_page,
         name="documents"),
    path("my-documents/", document_views.my_documents, name="my_documents"),
    path("documents/<int:pk>/download/", document_views.download_document,
         name="document_download"),
    path("documents/<int:pk>/review/", document_views.review_document,
         name="document_review"),
    # Credit limits
    path("customers/<int:pk>/credit/", credit_views.credit_limit_view,
         name="credit_limit"),
]
