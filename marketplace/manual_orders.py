"""An order request is not a sale, payment, or stock reservation."""
from django.core.exceptions import ValidationError
from django.db import transaction
from core import services as core_services
from .models import OnlineOrder, OrderEvent


@transaction.atomic
def review_request(user, order, action, note=""):
    order = OnlineOrder.objects.select_for_update().get(pk=order.pk)
    if not order.is_order_request or order.payment_status != "unpaid" or order.sale_document_id or order.payment_attempts.exists():
        raise ValidationError("This is not an unpaid order request.")
    transitions = {"request_received": {"review": "request_reviewed", "cancel": "cancelled"}, "request_reviewed": {"close": "request_closed", "cancel": "cancelled"}}
    target = transitions.get(order.status, {}).get(action)
    if not target:
        raise ValidationError("That action is not available for this request.")
    note = str(note).strip()[:500]
    order.status = target
    order.staff_note = note or order.staff_note
    order.save(update_fields=["status", "staff_note", "updated_at"])
    OrderEvent.objects.create(order=order, status=target, title=order.get_status_display(), note=note, actor=user)
    core_services.audit(user, order.branch, "market.request.review", order.public_reference, {"action": action, "status": target})
    return order
