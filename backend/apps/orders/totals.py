"""Order totals: subtotal, discount, GST and grand total.

Every figure is rounded to paise (1/100 rupee), the same way as the price engine.
"""

from decimal import ROUND_HALF_UP, Decimal

PAISE = Decimal("0.01")


def _money(value):
    return value.quantize(PAISE, rounding=ROUND_HALF_UP)


def recalculate_totals(order):
    """Add up the items and save the totals on the order.

    Per line:
      gross   = unit price x quantity
      discount = gross x discount %
      taxable  = gross - discount
      GST      = taxable x GST %
    """
    subtotal = Decimal("0")
    discount_total = Decimal("0")
    gst_total = Decimal("0")

    for item in order.items.all():
        gross = _money(item.unit_price * item.quantity)
        discount = _money(gross * item.discount_percent / Decimal("100"))
        taxable = gross - discount
        gst = _money(taxable * item.gst_percent / Decimal("100"))

        if item.line_total != taxable:
            item.line_total = taxable
            item.save(update_fields=["line_total"])

        subtotal += gross
        discount_total += discount
        gst_total += gst

    order.subtotal = subtotal
    order.discount_total = discount_total
    order.gst_total = gst_total
    order.grand_total = subtotal - discount_total + gst_total
    order.save(update_fields=["subtotal", "discount_total", "gst_total", "grand_total", "updated_at"])
    return order
