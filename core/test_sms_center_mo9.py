import uuid
from django.test import TestCase, override_settings
from django.contrib.auth.models import User
from django.utils import timezone
from core.tests import Fixtures
from core.models import Message

@override_settings(PRIVILEGED_MFA_ENFORCED=False,SMS_ENABLED=False)
class SmsCenterTests(Fixtures,TestCase):
    def setUp(self):
        self.setup_data()
        self.authenticate_client()
        session = self.client.session
        session['staff_session_expires_at'] = timezone.now().timestamp() + 3600
        session.save()

    def test_staff_and_history_surfaces(self):
        self.user.access.branches.add(self.branch)
        self.user.access.recovery_phone = "+233240000001"
        self.user.access.save(update_fields=["recovery_phone"])
        self.assertContains(self.client.get("/communications/"), "Staff &amp; Customer SMS Center")
        self.assertContains(self.client.get("/communications/"), "staff_ids")
        response=self.client.post("/communications/",{"action":"send_compose","key":str(uuid.uuid4()),"target":"staff","channel":"sms","body":"Meeting reminder","staff_ids":[self.user.access.pk],"confirm_staff":"yes"})
        self.assertEqual(response.status_code,302)
        item=Message.objects.get(branch=self.branch,recipient="+233240000001")
        self.client.post("/communications/",{"action":"delete","id":item.pk})
        item.refresh_from_db()
        self.assertIsNotNone(item.archived_at)
        self.assertContains(self.client.get("/communications/?history=archive"),"Restore")
        self.client.post("/communications/",{"action":"restore","id":item.pk})
        item.refresh_from_db()
        self.assertIsNone(item.archived_at)
