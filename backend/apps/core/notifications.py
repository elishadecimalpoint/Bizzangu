"""Transactional emails. Failures are logged, never raised into the request."""
import logging

from django.conf import settings
from django.core.mail import send_mail

logger = logging.getLogger("bizzangu")


def _send(subject, body, to):
    to = [t for t in to if t]
    if not to:
        return False
    try:
        send_mail(subject, body, settings.DEFAULT_FROM_EMAIL, to, fail_silently=False)
        return True
    except Exception:
        logger.exception("Email failed: %s", subject)
        return False


def order_confirmation(order):
    if not order.customer or not order.customer.email:
        return False
    lines = "\n".join(f"  {i.quantity} × {i.title} — {order.currency} {i.line_total:.2f}" for i in order.items.all())
    body = (
        f"Hello {order.customer.name},\n\n"
        f"Thank you for your order. Your payment has been received.\n\n"
        f"Order reference: {order.reference}\n{lines}\n"
        f"  Shipping — {order.currency} {order.shipping_charged:.2f}\n"
        f"  Total — {order.currency} {order.total:.2f}\n\n"
        f"Track your order: {settings.STORE_URL}/track?reference={order.reference}\n\n"
        f"Bizzangu Store"
    )
    return _send(f"Order {order.reference} confirmed", body, [order.customer.email])


def shipment_update(shipment):
    order = shipment.order
    if not order.customer or not order.customer.email or order.channel != "bizzangu_store":
        return False
    body = (
        f"Hello {order.customer.name},\n\nYour order {order.reference} has shipped"
        f"{' with ' + shipment.carrier if shipment.carrier else ''}.\n"
        f"Tracking number: {shipment.tracking_number or 'to follow'}\n"
        f"{shipment.tracking_url}\n\nTrack it any time: {settings.STORE_URL}/track?reference={order.reference}\n\n"
        f"Bizzangu Store"
    )
    return _send(f"Your order {order.reference} has shipped", body, [order.customer.email])


def enquiry_received(enquiry):
    body = (
        f"New enquiry from {enquiry.name} <{enquiry.email}>\n"
        f"Company: {enquiry.company or '-'}   Country: {enquiry.country or '-'}\n"
        f"Interested in: {enquiry.get_service_interest_display()}\n\n{enquiry.message}\n\n"
        f"Open in Bizzangu: {settings.APP_URL}/enquiries"
    )
    return _send(f"New enquiry: {enquiry.name}", body, settings.ENQUIRY_NOTIFY_EMAILS)


def ticket_reply(ticket, message):
    to = []
    if ticket.requester_email:
        to.append(ticket.requester_email)
    body = (f"There is a new reply on your support request \"{ticket.subject}\" (#{ticket.pk}):\n\n"
            f"{message.body}\n\nBizzangu Support")
    return _send(f"Re: {ticket.subject} [#{ticket.pk}]", body, to)


def password_reset(user, link):
    body = (f"Hello {user.first_name or user.username},\n\nSomeone asked to reset the password for your Bizzangu account.\n"
            f"Reset it here (the link works once, for 3 days):\n{link}\n\n"
            f"If this wasn't you, ignore this email; your password won't change.\n\nBizzangu")
    return _send("Reset your Bizzangu password", body, [user.email])


def shopper_password_reset(shopper, link):
    body = (f"Hello {shopper.name},\n\nReset your Bizzangu Store password here (valid for 24 hours):\n{link}\n\n"
            f"If you didn't ask for this, you can ignore this email.\n\nBizzangu Store")
    return _send("Reset your Bizzangu Store password", body, [shopper.email])


def purchase_needs_review(po, extra=""):
    to = list(getattr(settings, "PROCUREMENT_ALERT_EMAILS", []) or settings.ENQUIRY_NOTIFY_EMAILS)
    body = (f"Supplier order {po.reference} for customer order {po.order.reference} needs attention.\n\n"
            f"Supplier: {po.supplier or 'not linked'}\nReason: {extra or po.review_reason}\n\n"
            f"Open it: {settings.APP_URL}/purchasing")
    return _send(f"Action needed: {po.reference}", body, to)
