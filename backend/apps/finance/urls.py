from django.urls import path

from . import pdf_views, views

app_name = "finance"

urlpatterns = [
    path("invoices/", views.invoice_list, name="invoice_list"),
    path("invoices/<int:pk>/", views.invoice_detail, name="invoice_detail"),
    path("invoices/<int:pk>/pdf/", pdf_views.invoice_pdf, name="invoice_pdf"),
]
