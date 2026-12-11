"""Owner-provisioned staff onboarding. No temporary passwords or public registration."""

import hashlib
import secrets
from datetime import timedelta

import requests
from django.conf import settings
from django.contrib import messages
from django.contrib.auth.password_validation import CommonPasswordValidator, UserAttributeSimilarityValidator, validate_password
from django.core.exceptions import ValidationError
from django.db import transaction
from django.http import HttpResponseNotAllowed
from django.shortcuts import redirect, render
from django.urls import reverse
from django.utils import timezone
from django.utils.crypto import constant_time_compare, salted_hmac
from django.views.decorators.cache import never_cache
from django.views.decorators.debug import sensitive_post_parameters

from .models import Access, StaffInvitation
from .sms.providers import get_provider
from .sms.service import normalize_phone
from . import email_identity
from . import services as audit_services


def validate_delivery(channel, destination, *, whatsapp_opt_in=False):
    """Reject unusable channels before owner creates a dormant staff record."""
    if channel not in {"sms", "email", "whatsapp"}:
        raise ValidationError("Choose SMS, WhatsApp or company email for the invitation.")
    if channel == "email":
        recipient = email_identity.normalize_email(destination)
        if not email_identity.delivery_ready():
            raise ValidationError("MO9 business email is not connected yet. Choose SMS or configure email first.")
        return recipient
    recipient = normalize_phone(destination)
    if channel == "sms":
        if not settings.SMS_ENABLED:
            raise ValidationError("MO9 SMS is disabled. Enable the existing SMS provider first.")
        get_provider(settings.SMS_PROVIDER).validate()
    else:
        from .whatsapp_delivery import configuration_error
        template = getattr(settings, "MONIC09_STAFF_INVITE_WHATSAPP_TEMPLATE", "")
        error = configuration_error(template_name=template)
        if error:
            raise ValidationError(error)
        if not whatsapp_opt_in:
            raise ValidationError("Confirm the staff member opted in to WhatsApp invitations.")
    return recipient


def issue(user, owner, channel, destination):
    """Create a hashed, single-use grant; raw token exists only in delivery memory."""
    token = secrets.token_urlsafe(32)
    digest = hashlib.sha256(token.encode("ascii")).hexdigest()
    invitation, _ = StaffInvitation.objects.update_or_create(
        user=user,
        defaults={
            "created_by": owner,
            "token_digest": digest,
            "channel": channel,
            "destination": destination,
            "expires_at": timezone.now() + timedelta(hours=1),
            "consumed_at": None, "delivered_at": None,
            "delivery_state": "pending",
            "otp_digest": "", "otp_expires_at": None, "otp_sent_at": None,
            "otp_attempts": 0, "otp_sends": 0, "otp_verified_nonce": "",
        },
    )
    url = settings.MONIC09_STAFF_SITE_ORIGIN.rstrip("/") + reverse(
        "staff_invitation_open", args=[invitation.pk, token],
    )
    return invitation, url


def deliver(invitation, url):
    """Send an invitation; no raw token in database, audit events or logs."""
    body = (
        "MONIC 09 Enterprise invited you to activate your staff account. "
        "Open this private link (expires in 1 hour), verify your phone if invited by SMS, then set your own password: " + url
        + " If unexpected, ignore this message."
    )
    try:
        if invitation.channel == "email":
            accepted = email_identity._send_monic09_mail(
                "Activate your MO9 staff account", body,
                [invitation.destination], purpose="security",
            )
            if accepted != 1:
                raise ValidationError("The email provider did not confirm accepting this invitation.")
        elif invitation.channel == "sms":
            provider = get_provider(settings.SMS_PROVIDER)
            result = provider.submit(
                invitation.destination, body, settings.SMS_SENDER_ID, "", False,
            )
            if result.status not in {"accepted", "delivered", "unknown"}:
                raise ValidationError("The SMS provider did not accept the invitation.")
        elif invitation.channel == "whatsapp":
            template_name = getattr(settings, "MONIC09_STAFF_INVITE_WHATSAPP_TEMPLATE", "")
            from .whatsapp_delivery import configuration_error
            error = configuration_error(template_name=template_name)
            if error:
                raise ValidationError(error)
            payload = {
                "messaging_product": "whatsapp",
                "to": invitation.destination.lstrip("+"),
                "type": "template",
                "template": {
                    "name": template_name,
                    "language": {"code": getattr(settings, "MONIC09_STAFF_INVITE_WHATSAPP_LANGUAGE", "en")},
                    "components": [{"type": "body", "parameters": [
                        {"type": "text", "text": url},
                    ]}],
                },
            }
            response = requests.post(
                f"https://graph.facebook.com/{settings.WHATSAPP_GRAPH_VERSION}/{settings.WHATSAPP_PHONE_NUMBER_ID}/messages",
                headers={"Authorization": "Bearer " + settings.WHATSAPP_ACCESS_TOKEN},
                json=payload, timeout=settings.WHATSAPP_TIMEOUT_SECONDS,
                allow_redirects=False,
            )
            if not response.ok or not response.json().get("messages"):
                raise ValidationError("The WhatsApp provider did not accept this invitation.")
        else:
            raise ValidationError("Invalid invitation delivery channel.")
    except (ValidationError, requests.RequestException, ValueError, TypeError) as exc:
        StaffInvitation.objects.filter(pk=invitation.pk).update(delivery_state="failed")
        raise ValidationError(
            "Invitation could not be confirmed. The staff account stays inactive; "
            "check the provider before resending."
        ) from exc
    StaffInvitation.objects.filter(pk=invitation.pk).update(
        delivery_state="submitted", delivered_at=timezone.now(),
    )


def valid(invitation, digest):
    return bool(
        invitation and not invitation.consumed_at and invitation.expires_at > timezone.now()
        and not invitation.user.is_active
        and constant_time_compare(invitation.token_digest, digest)
    )


@never_cache
def open_invitation(request, pk, token):
    if request.method != "GET":
        return HttpResponseNotAllowed(["GET"])
    digest = hashlib.sha256(token.encode("utf-8")).hexdigest()
    invitation = StaffInvitation.objects.select_related("user").filter(pk=pk).first()
    if not valid(invitation, digest):
        request.session.pop("staff_invitation_pending", None)
        response = render(request, "staff_invitation_expired.html", status=410)
    else:
        request.session["staff_invitation_pending"] = {"pk": pk, "digest": digest}
        request.session.pop("staff_invitation_verified", None)
        response = redirect("staff_invitation_complete")
    response["Referrer-Policy"] = "no-referrer"
    response["Cache-Control"] = "private, no-store"
    response["X-Robots-Tag"] = "noindex, nofollow, noarchive"
    return response


def privileged_staff(user):
    # Django has_perm returns False for inactive users; inspect assigned
    # permissions explicitly while an invitation is pending.
    privileged = ("manage_company", "approve_operations", "operate_finance")
    return bool(user.is_superuser or user.is_staff
                or user.user_permissions.filter(content_type__app_label="core", codename__in=privileged).exists()
                or user.groups.filter(permissions__content_type__app_label="core", permissions__codename__in=privileged).exists())


def staff_password(password, user):
    if privileged_staff(user):
        validate_password(password, user=user)
        return
    if len(password) < 6:
        raise ValidationError("Use at least 6 characters.")
    if not (any(c.isalpha() for c in password) and any(c.isdigit() for c in password)
            and any(not c.isalnum() and not c.isspace() for c in password)):
        raise ValidationError("Use a letter, a number and a symbol such as ! or @.")
    validate_password(password, user=user, password_validators=[
        CommonPasswordValidator(), UserAttributeSimilarityValidator(),
    ])


def otp_hash(invitation, code):
    return salted_hmac("mo9.staff-invite.otp", invitation.token_digest + ":" + code,
                       algorithm="sha256").hexdigest()


def otp_verified(request, invitation):
    nonce = request.session.get("staff_invitation_verified", "")
    return invitation.channel != "sms" or bool(
        nonce and invitation.otp_verified_nonce
        and constant_time_compare(nonce, invitation.otp_verified_nonce)
    )


def send_invite_otp(request, invitation, digest):
    with transaction.atomic():
        locked = StaffInvitation.objects.select_for_update().select_related("user").get(pk=invitation.pk)
        if not valid(locked, digest):
            raise ValidationError("This invitation is no longer valid.")
        now = timezone.now()
        if locked.otp_sends >= 3:
            raise ValidationError("Code requests exhausted. Ask your administrator for a new invitation.")
        if locked.otp_sent_at and (now - locked.otp_sent_at).total_seconds() < 60:
            raise ValidationError("Wait 60 seconds before requesting another code.")
        if not settings.SMS_ENABLED:
            raise ValidationError("SMS is not available. Ask your administrator for assistance.")
        code = f"{secrets.randbelow(1000000):06d}"
        locked.otp_digest = otp_hash(locked, code)
        locked.otp_expires_at = min(now + timedelta(minutes=5), locked.expires_at)
        locked.otp_sent_at = now
        locked.otp_attempts = 0
        locked.otp_sends += 1
        locked.otp_verified_nonce = ""
        locked.save(update_fields=["otp_digest", "otp_expires_at", "otp_sent_at",
                                   "otp_attempts", "otp_sends", "otp_verified_nonce"])
        destination = locked.destination
        request.session.pop("staff_invitation_verified", None)
    try:
        result = get_provider(settings.SMS_PROVIDER).submit(
            destination, f"MONIC 09 staff verification code: {code}. Expires in 5 minutes. Do not share.",
            settings.SMS_SENDER_ID, "", False,
        )
        if result.status not in {"accepted", "delivered", "unknown"}:
            raise ValidationError("SMS provider did not accept the verification code.")
    except (ValidationError, requests.RequestException, ValueError, TypeError):
        raise ValidationError("SMS could not be confirmed. Wait before requesting another code.") from None
    messages.success(request, "Verification code requested. Check your phone.")


def verify_invite_otp(request, invitation, digest, code):
    error = None
    nonce = ""
    with transaction.atomic():
        locked = StaffInvitation.objects.select_for_update().select_related("user").get(pk=invitation.pk)
        if not valid(locked, digest):
            raise ValidationError("This invitation is no longer valid.")
        if not locked.otp_digest or not locked.otp_expires_at or locked.otp_expires_at <= timezone.now():
            raise ValidationError("Request a new verification code.")
        if locked.otp_attempts >= 5:
            raise ValidationError("Too many attempts. Request a new code.")
        locked.otp_attempts += 1
        if len(code) != 6 or not code.isascii() or not code.isdigit() or not constant_time_compare(locked.otp_digest, otp_hash(locked, code)):
            locked.save(update_fields=["otp_attempts"])
            error = "Incorrect verification code."
        else:
            nonce = secrets.token_hex(32)
            locked.otp_verified_nonce = nonce
            locked.otp_digest = ""
            locked.save(update_fields=["otp_attempts", "otp_verified_nonce", "otp_digest"])
    if error:
        raise ValidationError(error)
    request.session["staff_invitation_verified"] = nonce


@never_cache
@sensitive_post_parameters("password", "password_confirm", "code")
def complete_invitation(request):
    pending = request.session.get("staff_invitation_pending") or {}
    invitation = StaffInvitation.objects.select_related("user").filter(pk=pending.get("pk")).first()
    if not valid(invitation, pending.get("digest", "")):
        request.session.pop("staff_invitation_pending", None)
        response = render(request, "staff_invitation_expired.html", status=410)
    elif request.method == "POST" and not otp_verified(request, invitation):
        try:
            action = request.POST.get("action")
            if action == "send_code":
                send_invite_otp(request, invitation, pending["digest"])
            elif action == "verify_code":
                verify_invite_otp(request, invitation, pending["digest"], request.POST.get("code", "").strip())
            else:
                raise ValidationError("Verify your phone before creating a password.")
        except ValidationError as exc:
            messages.error(request, "; ".join(exc.messages))
        return redirect("staff_invitation_complete")
    elif request.method == "POST":
        password = request.POST.get("password", "")
        confirm = request.POST.get("password_confirm", "")
        try:
            if password != confirm:
                raise ValidationError("The two passwords must match.")
            staff_password(password, invitation.user)
            with transaction.atomic():
                locked = StaffInvitation.objects.select_for_update().select_related("user").get(pk=invitation.pk)
                if not valid(locked, pending["digest"]) or not otp_verified(request, locked):
                    raise ValidationError("This invitation is no longer valid.")
                user = locked.user
                user.set_password(password)
                user.is_active = True
                user.save(update_fields=["password", "is_active"])
                Access.objects.filter(user=user).update(force_password_change=False)
                locked.consumed_at = timezone.now()
                locked.otp_digest = ""
                locked.otp_verified_nonce = ""
                locked.save(update_fields=["consumed_at", "otp_digest", "otp_verified_nonce"])
                if locked.channel == "email":
                    from marketplace.models import EmailIdentity
                    EmailIdentity.objects.update_or_create(
                        kind="staff", owner_id=user.pk,
                        defaults={"email": locked.destination, "verified_at": timezone.now()},
                    )
                audit_services.audit(None, None, "staff.invitation_activated", user.pk)
            request.session.pop("staff_invitation_pending", None)
            request.session.pop("staff_invitation_verified", None)
            messages.success(request, "Your MO9 staff password is ready. Sign in to your private workspace.")
            return redirect("login")
        except ValidationError as exc:
            messages.error(request, "; ".join(exc.messages))
        response = render(request, "staff_invitation_complete.html", {"invitation": invitation, "otp_required": not otp_verified(request, invitation), "minimum_password_length": 12 if privileged_staff(invitation.user) else 6})
    elif request.method == "GET":
        response = render(request, "staff_invitation_complete.html", {"invitation": invitation, "otp_required": not otp_verified(request, invitation), "minimum_password_length": 12 if privileged_staff(invitation.user) else 6})
    else:
        return HttpResponseNotAllowed(["GET", "POST"])
    response["Referrer-Policy"] = "no-referrer"
    response["Cache-Control"] = "private, no-store"
    response["X-Robots-Tag"] = "noindex, nofollow, noarchive"
    return response
