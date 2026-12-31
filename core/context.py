from django.conf import settings
from .models import Branch, Company


def branch_selection(request):
    """Resolve authorized active branches without loading shell-wide counters."""
    branches = Branch.objects.filter(active=True)
    if request.user.is_authenticated and not request.user.is_superuser:
        branches = branches.filter(access__user=request.user)
    if not request.user.is_authenticated:
        branches = Branch.objects.none()
    current = branches.filter(pk=request.session.get("branch")).first() or branches.first()
    return branches, current


def shell(request):
    branches, current = branch_selection(request)
    online_order_attention = 0
    market_unread = 0
    if request.user.is_authenticated:
        from marketplace.models import ConversationMessage, OnlineOrder
        if current:
            online_order_attention = OnlineOrder.objects.filter(
                branch=current,
                status__in=["request_received", "request_reviewed", "paid", "confirmed", "preparing", "ready_pickup", "out_for_delivery"],
            ).count()
        market_unread = ConversationMessage.objects.filter(
            read_by_staff=False
        ).exclude(sender_type="staff").count()
    company = Company.objects.first() or Company()
    return {
        "company": company,
        "online_payments_enabled": company.online_payments_enabled,
        "branches": branches,
        "current_branch": current,
        "online_order_attention": online_order_attention,
        "market_unread": market_unread,
        "email_center_enabled": settings.MONIC09_EMAIL_CENTER_ENABLED,
    }
