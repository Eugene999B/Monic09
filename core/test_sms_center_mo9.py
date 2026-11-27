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
        self.user.access.branches.add(self.branch)
        response = self.client.post("/login/", {"username":self.user.username,"password":"test-password-long-enough"})
        self.assertEqual(response.status_code,302)

    def test_staff_and_history_surfaces(self):
        self.user.access.recovery_phone = "+233240000001"
        self.user.access.save(update_fields=["recovery_phone"])
        self.assertContains(self.client.get("/communications/"), "Staff &amp; Customer SMS Center")
        self.assertContains(self.client.get("/communications/"), "staff_ids")
        payload={"action":"preview_compose","key":str(uuid.uuid4()),"target":"staff","channel":"sms","body":"Meeting reminder","staff_ids":[self.user.access.pk],"confirm_staff":"yes"}
        preview=self.client.post("/communications/",payload)
        self.assertEqual(preview.status_code,200,preview.content)
        payload.update(action="send_compose", review_token=preview.json()["token"], review_confirm="yes")
        response=self.client.post("/communications/",payload)
        self.assertEqual(response.status_code,302)
        item=Message.objects.get(branch=self.branch,recipient="+233240000001")
        self.client.post("/communications/",{"action":"delete","id":item.pk})
        item.refresh_from_db()
        self.assertIsNotNone(item.archived_at)
        self.assertContains(self.client.get("/communications/?history=archive"),"Restore")
        self.client.post("/communications/",{"action":"restore","id":item.pk})
        item.refresh_from_db()
        self.assertIsNone(item.archived_at)
