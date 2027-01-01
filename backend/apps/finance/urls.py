from django.urls import path

from . import ageing_views, credit_views, payment_views, pdf_views, views

app_name = "finance"

urlpatterns = [
    path("invoices/", views.invoice_list, name="invoice_list"),
    path("invoices/<int:pk>/", views.invoice_detail, name="invoice_detail"),
    path("invoices/<int:pk>/pdf/", pdf_views.invoice_pdf, name="invoice_pdf"),
    path("invoices/<int:pk>/payments/", payment_views.invoice_payments, name="invoice_payments"),
    path("invoices/<int:pk>/payments/add/", payment_views.add_payment, name="add_payment"),
    path("overdue/", payment_views.overdue_list, name="overdue"),
    path("ageing/", ageing_views.ageing, name="ageing"),
    path("invoices/<int:pk>/credit-note/", credit_views.add_credit_note, name="add_credit_note"),
]
