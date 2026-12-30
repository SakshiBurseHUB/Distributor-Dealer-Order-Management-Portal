"""Two requests at the same moment must not oversell stock.

These tests use TransactionTestCase, because each thread needs its own database
connection, and the data must be committed to be visible to the other threads.
Each test cleans the database afterwards.
"""

import threading
from decimal import Decimal

from django.core.exceptions import ValidationError
from django.db import connection
from django.test import TransactionTestCase

from apps.accounts.models import Role, User
from apps.inventory.models import Stock, Warehouse
from apps.inventory.reservation_services import reserve_stock
from apps.network.models import Customer
from apps.products.models import Category, Product

from .decision_services import approve_order
from .draft_services import set_draft_item
from .models import OrderStatus as S
from .services import create_order
from .submit_services import submit_order

PASSWORD = "Test@Pass2026"  # dummy password for tests


def run_together(calls):
    """Start every call at the same moment, in its own thread.

    Returns one result per call: "ok", "blocked" (a ValidationError) or an error message.
    """
    barrier = threading.Barrier(len(calls))
    results = [None] * len(calls)

    def worker(index, call):
        try:
            barrier.wait()  # all threads wait here, then start together
            call()
            results[index] = "ok"
        except ValidationError:
            results[index] = "blocked"
        except Exception as problem:  # unexpected: shown in the assertion message
            results[index] = f"error: {type(problem).__name__}: {problem}"
        finally:
            connection.close()  # give the thread's database connection back

    threads = [threading.Thread(target=worker, args=(i, call)) for i, call in enumerate(calls)]
    for thread in threads:
        thread.start()
    for thread in threads:
        thread.join()
    return results


class ConcurrentStockTests(TransactionTestCase):
    def setUp(self):
        self.admin = User.objects.create_user(
            email="admin@example.com", password=PASSWORD,
            full_name="Company Admin", role=Role.COMPANY_ADMIN,
        )
        dist_user = User.objects.create_user(
            email="dist@example.com", password=PASSWORD,
            full_name="Distributor", role=Role.DISTRIBUTOR, is_active=True,
        )
        self.distributor = Customer.objects.create(
            user=dist_user, customer_type=Customer.Type.DISTRIBUTOR, company_name="Shree",
            status=Customer.Status.APPROVED, created_by=self.admin,
            credit_limit=Decimal("5000000.00"),
        )
        self.product = Product.objects.create(
            sku="LED-9W", name="LED Bulb 9W", category=Category.objects.create(name="Lighting"),
            standard_price=Decimal("850.00"), gst_percent=18,
        )
        self.warehouse = Warehouse.objects.create(code="PUNE-01", name="Pune", city="Pune", state="MH")
        self.stock = Stock.objects.create(warehouse=self.warehouse, product=self.product, quantity=10)

    def pending_order(self):
        order = create_order(self.distributor, self.admin)
        set_draft_item(order.pk, self.product, 10)
        self.assertEqual(submit_order(order.pk, self.distributor.user), [])
        return order

    def assert_stock_is_consistent(self):
        self.stock.refresh_from_db()
        self.assertGreaterEqual(self.stock.quantity, 0)
        self.assertGreaterEqual(self.stock.reserved_quantity, 0)
        self.assertLessEqual(self.stock.reserved_quantity, self.stock.quantity)
        active = sum(r.quantity for r in self.stock.reservations.filter(status="ACTIVE"))
        self.assertEqual(active, self.stock.reserved_quantity)

    def test_two_approvals_at_the_same_moment_sell_the_stock_once(self):
        first, second = self.pending_order(), self.pending_order()
        results = run_together([
            lambda: approve_order(first.pk, self.admin),
            lambda: approve_order(second.pk, self.admin),
        ])
        self.assertEqual(sorted(results), ["blocked", "ok"], results)
        self.stock.refresh_from_db()
        self.assertEqual(self.stock.reserved_quantity, 10)
        self.assert_stock_is_consistent()

    def test_two_reservations_at_the_same_moment_take_the_stock_once(self):
        results = run_together([
            lambda: reserve_stock(self.stock.pk, 10, "ORD-A", self.admin),
            lambda: reserve_stock(self.stock.pk, 10, "ORD-B", self.admin),
        ])
        self.assertEqual(sorted(results), ["blocked", "ok"], results)
        self.assert_stock_is_consistent()

    def test_placed_orders_may_exceed_stock_but_approval_stops_the_extra(self):
        # Placing checks the stock but does not reserve it (Phase 6.4).
        # So two placed orders can both pass; the approval step is the real guard.
        first, second = self.pending_order(), self.pending_order()
        self.stock.refresh_from_db()
        self.assertEqual(self.stock.reserved_quantity, 0)
        approve_order(first.pk, self.admin)
        with self.assertRaises(ValidationError):
            approve_order(second.pk, self.admin)
        second.refresh_from_db()
        self.assertEqual(second.status, S.PENDING_APPROVAL)
        self.assert_stock_is_consistent()
