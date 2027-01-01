"""Builds the invoice PDF. The figures come from the saved invoice, not recalculated."""

from io import BytesIO
from xml.sax.saxutils import escape

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import mm
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

NAVY = colors.HexColor("#0B1F3A")
PRIMARY = colors.HexColor("#1D4ED8")
LIGHT = colors.HexColor("#DBEAFE")
BORDER = colors.HexColor("#D1D5DB")
COMPANY_NAME = "Distributor & Dealer Order Portal"


def _money(value):
    return f"{value:,.2f}"


def _text(value):
    return escape(str(value or ""))


def build_invoice_pdf(invoice):
    buffer = BytesIO()
    doc = SimpleDocTemplate(
        buffer, pagesize=A4, leftMargin=15 * mm, rightMargin=15 * mm,
        topMargin=15 * mm, bottomMargin=15 * mm, title=invoice.invoice_number,
    )
    base = getSampleStyleSheet()
    title = ParagraphStyle("title", parent=base["Title"], textColor=NAVY, fontSize=18, spaceAfter=4)
    small = ParagraphStyle("small", parent=base["Normal"], fontSize=9, leading=12)
    cell = ParagraphStyle("cell", parent=small, fontSize=8.5, leading=10.5)
    note = ParagraphStyle("note", parent=small, textColor=colors.HexColor("#4B5563"), fontSize=8)

    order = invoice.order
    customer_address = _text(invoice.customer_address)
    story = [
        Paragraph("Tax Invoice", title),
        Paragraph(_text(COMPANY_NAME), small),
        Spacer(1, 6),
    ]

    header = Table([
        [Paragraph(f"<b>Invoice:</b> {_text(invoice.invoice_number)}", small),
         Paragraph(f"<b>Order:</b> {_text(order.order_number)}", small)],
        [Paragraph(f"<b>Date:</b> {invoice.issued_at:%d-%m-%Y}", small),
         Paragraph(f"<b>Place of supply:</b> {_text(invoice.place_of_supply)}", small)],
    ], colWidths=[90 * mm, 90 * mm])
    header.setStyle(TableStyle([("VALIGN", (0, 0), (-1, -1), "TOP"),
                                ("BOTTOMPADDING", (0, 0), (-1, -1), 3)]))
    story += [header, Spacer(1, 8)]

    story.append(Paragraph(
        f"<b>Bill to:</b><br/>{_text(invoice.customer_name)}<br/>{customer_address}<br/>"
        f"GSTIN: {_text(invoice.customer_gstin) or 'Not provided'}",
        small,
    ))
    story.append(Spacer(1, 10))

    rows = [["SKU", "Item", "Qty", "Rate", "Taxable", "GST %", "GST", "Amount"]]
    for line in invoice.lines.all():
        gst = line.cgst + line.sgst + line.igst
        rows.append([
            Paragraph(_text(line.sku), cell),
            Paragraph(_text(line.description), cell),
            str(line.quantity),
            _money(line.unit_price),
            _money(line.taxable_value),
            f"{line.gst_percent}%",
            _money(gst),
            _money(line.line_total),
        ])
    items = Table(rows, colWidths=[20 * mm, 50 * mm, 12 * mm, 20 * mm, 22 * mm, 13 * mm, 20 * mm, 23 * mm],
                  repeatRows=1)
    items.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), LIGHT),
        ("TEXTCOLOR", (0, 0), (-1, 0), NAVY),
        ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
        ("FONTSIZE", (0, 0), (-1, -1), 8.5),
        ("ALIGN", (2, 1), (-1, -1), "RIGHT"),
        ("GRID", (0, 0), (-1, -1), 0.4, BORDER),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
    ]))
    story += [items, Spacer(1, 10)]

    totals = Table([
        ["Taxable amount", _money(invoice.taxable_amount)],
        ["CGST", _money(invoice.cgst_total)],
        ["SGST", _money(invoice.sgst_total)],
        ["IGST", _money(invoice.igst_total)],
        ["Grand total (INR)", _money(invoice.grand_total)],
    ], colWidths=[50 * mm, 35 * mm], hAlign="RIGHT")
    totals.setStyle(TableStyle([
        ("ALIGN", (1, 0), (1, -1), "RIGHT"),
        ("FONTSIZE", (0, 0), (-1, -1), 9),
        ("LINEABOVE", (0, -1), (-1, -1), 0.8, NAVY),
        ("FONTNAME", (0, -1), (-1, -1), "Helvetica-Bold"),
        ("TEXTCOLOR", (0, -1), (-1, -1), PRIMARY),
    ]))
    story += [totals, Spacer(1, 14)]
    story.append(Paragraph("This is a computer-generated invoice and does not need a signature.", note))

    doc.build(story)
    return buffer.getvalue()
