"""Branded invoice PDFs (ReportLab)."""
import io
from decimal import Decimal

from django.conf import settings
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.units import mm
from reportlab.pdfgen import canvas

INK = colors.HexColor("#0B0F19")
ROYAL = colors.HexColor("#2346D8")
SKY = colors.HexColor("#38BDF8")
BROWN = colors.HexColor("#8B5A2B")
GREY = colors.HexColor("#64748B")


def invoice_pdf(invoice) -> bytes:
    buf = io.BytesIO()
    c = canvas.Canvas(buf, pagesize=A4)
    w, h = A4
    c.setTitle(f"Invoice {invoice.number}")
    # Header band
    c.setFillColor(INK)
    c.rect(0, h - 42 * mm, w, 42 * mm, fill=1, stroke=0)
    c.setFillColor(SKY)
    c.rect(0, h - 44 * mm, w, 2 * mm, fill=1, stroke=0)
    c.setFillColor(colors.white)
    c.setFont("Helvetica-Bold", 22)
    c.drawString(20 * mm, h - 22 * mm, "Bizzangu")
    c.setFont("Helvetica", 9)
    c.drawString(20 * mm, h - 29 * mm, "Bizzangu Technologies · Nairobi, Kenya")
    c.drawString(20 * mm, h - 34 * mm, settings.DEFAULT_FROM_EMAIL.split("<")[-1].rstrip(">"))
    c.setFont("Helvetica-Bold", 26)
    c.drawRightString(w - 20 * mm, h - 22 * mm, "INVOICE")
    c.setFont("Helvetica", 10)
    c.drawRightString(w - 20 * mm, h - 30 * mm, invoice.number)
    status = invoice.get_status_display().upper()
    c.setFillColor(SKY if invoice.status != "paid" else colors.HexColor("#22C55E"))
    c.drawRightString(w - 20 * mm, h - 36 * mm, status)

    # Bill to / dates
    y = h - 60 * mm
    cl = invoice.client
    c.setFillColor(GREY)
    c.setFont("Helvetica-Bold", 8)
    c.drawString(20 * mm, y, "BILL TO")
    c.drawString(120 * mm, y, "DETAILS")
    c.setFillColor(INK)
    c.setFont("Helvetica-Bold", 11)
    c.drawString(20 * mm, y - 6 * mm, cl.business_name)
    c.setFont("Helvetica", 9)
    yy = y - 11 * mm
    for line in filter(None, [cl.contact_person, cl.email, cl.country]):
        c.drawString(20 * mm, yy, line)
        yy -= 4.5 * mm
    rows = [("Issue date", invoice.issue_date.strftime("%d %b %Y")), ("Due date", invoice.due_date.strftime("%d %b %Y"))]
    if invoice.period_start and invoice.period_end:
        rows.append(("Service period", f"{invoice.period_start:%d %b} – {invoice.period_end:%d %b %Y}"))
    yy = y - 6 * mm
    for k, v in rows:
        c.setFillColor(GREY); c.drawString(120 * mm, yy, k)
        c.setFillColor(INK); c.drawRightString(w - 20 * mm, yy, v)
        yy -= 5 * mm

    # Lines table
    y = h - 100 * mm
    c.setFillColor(ROYAL)
    c.rect(20 * mm, y - 2 * mm, w - 40 * mm, 8 * mm, fill=1, stroke=0)
    c.setFillColor(colors.white)
    c.setFont("Helvetica-Bold", 9)
    c.drawString(23 * mm, y + 0.5 * mm, "Description")
    c.drawRightString(135 * mm, y + 0.5 * mm, "Qty")
    c.drawRightString(162 * mm, y + 0.5 * mm, "Unit price")
    c.drawRightString(w - 23 * mm, y + 0.5 * mm, "Amount")
    c.setFont("Helvetica", 9)
    y -= 9 * mm
    for i, l in enumerate(invoice.lines.all()):
        if i % 2:
            c.setFillColor(colors.HexColor("#F1F5F9")); c.rect(20 * mm, y - 2.5 * mm, w - 40 * mm, 7.5 * mm, fill=1, stroke=0)
        c.setFillColor(INK)
        c.drawString(23 * mm, y, l.description[:70])
        c.drawRightString(135 * mm, y, f"{l.quantity.normalize():f}")
        c.drawRightString(162 * mm, y, f"{invoice.currency} {l.unit_price:,.2f}")
        c.drawRightString(w - 23 * mm, y, f"{invoice.currency} {l.amount:,.2f}")
        y -= 7.5 * mm
        if y < 60 * mm:
            c.showPage(); y = h - 30 * mm; c.setFont("Helvetica", 9)
    # Total
    y -= 4 * mm
    c.setStrokeColor(BROWN); c.setLineWidth(1)
    c.line(120 * mm, y + 4 * mm, w - 20 * mm, y + 4 * mm)
    c.setFont("Helvetica-Bold", 12)
    c.drawString(120 * mm, y - 2 * mm, "Total due")
    c.drawRightString(w - 23 * mm, y - 2 * mm, f"{invoice.currency} {invoice.total:,.2f}")
    if invoice.status == "paid":
        c.setFont("Helvetica", 9); c.setFillColor(GREY)
        c.drawString(120 * mm, y - 8 * mm, f"Paid {invoice.paid_at:%d %b %Y} · ref {invoice.payment_reference}" if invoice.paid_at else "Paid")
    # Footer
    c.setFillColor(GREY); c.setFont("Helvetica", 8)
    pay_link = f"{settings.SITE_URL.rstrip('/')}/invoice/{invoice.public_token}"
    if invoice.status not in ("paid", "void"):
        c.drawString(20 * mm, 30 * mm, "Pay online by card:")
        c.setFillColor(ROYAL); c.drawString(20 * mm, 25 * mm, pay_link)
        c.setFillColor(GREY)
    if invoice.notes:
        c.drawString(20 * mm, 40 * mm, invoice.notes[:120])
    c.drawString(20 * mm, 15 * mm, "Thank you for your business. · Bizzangu Technologies")
    c.showPage()
    c.save()
    return buf.getvalue()


def amount_minor(total: Decimal) -> int:
    return int((total * 100).quantize(Decimal("1")))
