import os

from django.contrib.auth.models import User
from django.contrib.auth.password_validation import validate_password
from django.core.management import call_command
from django.core.management.base import BaseCommand
from django.db import connection, transaction

from core.models import Access
from core.services import audit


class Command(BaseCommand):
    help = "Apply migrations and explicitly bootstrap a fresh deployment when the one-time password is supplied."

    def handle(self, *args, **options):
        # Web and worker releases share a database. Serialize all migration runners.
        with connection.cursor() as cursor:
            cursor.execute("SELECT pg_advisory_lock(734001620)")
        try:
            call_command("migrate", interactive=False)
            if os.environ.get("MONIC09_INITIAL_ADMIN_PASSWORD"):
                if User.objects.filter(username__iexact="ADMIN").exists():
                    self.stdout.write("ADMIN already exists; credentials and permissions were preserved.")
                else:
                    call_command("bootstrap_admin", confirm_initial_setup=True)
            if os.environ.get("MONIC09_OWNER_ADMIN_PHONE", "").strip():
                call_command("provision_owner_admin", confirm_owner_admin=True)

            if os.environ.get("MONIC09_SECOND_ADMIN_PHONE", "").strip():
                call_command("provision_owner_admin", confirm_owner_admin=True, account="second")

            rotation_password = os.environ.get("MONIC09_ADMIN_ROTATION_PASSWORD", "")
            if rotation_password:
                admin = User.objects.filter(username__iexact="ADMIN").first()
                if admin:
                    validate_password(rotation_password, user=admin)
                    with transaction.atomic():
                        admin = User.objects.select_for_update().get(pk=admin.pk)
                        access, _ = Access.objects.select_for_update().get_or_create(user=admin)
                        if not (admin.is_active and admin.is_superuser and access.force_password_change and not access.totp_secret):
                            self.stdout.write("Existing claimed administrator preserved; no credential or MFA changes.")
                        elif admin.check_password(rotation_password):
                            self.stdout.write("Temporary ADMIN credential is already configured.")
                        else:
                            admin.set_password(rotation_password)
                            admin.save(update_fields=["password"])
                            access.session_version += 1
                            access.save(update_fields=["session_version"])
                            audit(None, None, "admin.initial_credential_rotated", admin.pk, {"force_password_change": True}, category="security", severity="critical", entity_type="user", entity_id=str(admin.pk))
                            self.stdout.write("Unclaimed ADMIN temporary credential rotated; password change required.")
                else:
                    self.stdout.write("No ADMIN account exists; use initial bootstrap.")
            if os.environ.get("MONIC09_LOAD_RETAIL_TRIAL", "").strip() == "1":
                call_command("load_retail_trial")
            if os.environ.get("MONIC09_LOAD_SHOWCASE_DATA", "").strip() == "1":
                call_command("load_showcase_data", confirm_live_showcase=True)
            # Existing showcase environments must keep pace with newly added MO9 modules.
            # This command is a guarded no-op unless the SHOWCASE-DATA-V1 marker exists.
            call_command("complete_showcase_data", confirm_live_showcase=True)
        finally:
            with connection.cursor() as cursor:
                cursor.execute("SELECT pg_advisory_unlock(734001620)")

        # Read-only provider verification, outside the migration lock. Never block
        # a healthy business deployment on an external SMS status endpoint.
        from django.conf import settings
        if settings.SMS_ENABLED and settings.SMS_PROVIDER == "arkesel":
            try:
                from core.sms.providers import Arkesel
                result = Arkesel().sender_status()
                self.stdout.write("SMS sender diagnostic: sender={sender!r} HTTP={http_status} status={status} code={code}".format(**result))
            except Exception as exc:
                self.stderr.write("SMS sender diagnostic unavailable: " + type(exc).__name__)
