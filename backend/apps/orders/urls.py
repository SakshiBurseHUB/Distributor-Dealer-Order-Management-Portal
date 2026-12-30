from django.urls import path

from . import action_views, decision_views, draft_views, submit_views

app_name = "orders"

urlpatterns = [
    path("", draft_views.order_list, name="list"),
    path("new/", draft_views.order_new, name="new"),
    path("<int:pk>/", draft_views.order_detail, name="detail"),
    path("<int:pk>/items/add/", draft_views.order_add_item, name="add_item"),
    path("<int:pk>/submit/", submit_views.order_submit, name="submit"),
    path("<int:pk>/cancel/", action_views.order_cancel, name="cancel"),
    path("<int:pk>/withdraw/", action_views.order_withdraw, name="withdraw"),
    path("<int:pk>/decision/", decision_views.order_decision, name="decision"),
    path("items/<int:pk>/update/", draft_views.order_update_item, name="update_item"),
    path("items/<int:pk>/remove/", draft_views.order_remove_item, name="remove_item"),
]
