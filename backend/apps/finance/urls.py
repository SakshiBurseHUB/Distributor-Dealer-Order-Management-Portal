from django.urls import path

from . import payment_views, pdf_views, views

app_name = "finance"

urlpatterns = [
    path("invoices/", views.invoice_list, name="invoice_list"),
    path("invoices/<int:pk>/", views.invoice_detail, name="invoice_detail"),
    path("invoices/<int:pk>/pdf/", pdf_views.invoice_pdf, name="invoice_pdf"),
    path("invoices/<int:pk>/payments/", payment_views.invoice_payments, name="invoice_payments"),
    path("invoices/<int:pk>/payments/add/", payment_views.add_payment, name="add_payment"),
    path("overdue/", payment_views.overdue_list, name="overdue"),
]
