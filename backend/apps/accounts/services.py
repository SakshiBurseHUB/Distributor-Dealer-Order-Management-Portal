from .models import Role, User

# (card title, phase that will supply the figure)
UPCOMING_CARDS = {
    Role.COMPANY_ADMIN: [("Pending orders", 6), ("Total sales", 10), ("Low stock", 5)],
    Role.SALES_MANAGER: [("Regional sales", 10), ("Distributor performance", 10)],
    Role.DISTRIBUTOR: [("My dealers", 3), ("My orders", 6), ("Outstanding", 8)],
    Role.DEALER: [("Recent orders", 6), ("Delivery status", 7), ("Available credit", 8)],
    Role.WAREHOUSE_MANAGER: [("Orders to pack", 7), ("Dispatches", 7), ("Low stock", 5)],
    Role.FINANCE_MANAGER: [("Invoices", 8), ("Payments due", 8), ("Overdue", 8)],
}


def get_dashboard_cards(user):
    """Return the dashboard cards for this user's role."""
    cards = []
    if user.can_view_users:
        counts = [
            ("Total users", User.objects.count()),
            ("Active users", User.objects.filter(is_active=True).count()),
            ("Distributor users", User.objects.filter(role=Role.DISTRIBUTOR).count()),
            ("Dealer users", User.objects.filter(role=Role.DEALER).count()),
        ]
        cards = [{"title": t, "value": v, "note": "Live data"} for t, v in counts]
    for title, phase in UPCOMING_CARDS.get(user.role, []):
        cards.append({"title": title, "value": "-", "note": f"Comes in Phase {phase}"})
    return cards