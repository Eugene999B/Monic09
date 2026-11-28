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

    def test_manual_review_returns_json_and_blocks_unconfigured_sms(self):
        payload={"action":"preview_compose","key":str(uuid.uuid4()),"target":"manual","channel":"sms","body":"Isolated verification","phone":"0240000002"}
        preview=self.client.post("/communications/",payload,HTTP_ACCEPT="application/json")
        self.assertEqual(preview.status_code,200,preview.content)
        self.assertEqual(preview.json()["count"],1)
        self.assertEqual(preview.json()["segments"],1)
        self.assertFalse(Message.objects.filter(recipient="+233240000002").exists())
        payload.update(action="send_compose",review_token=preview.json()["token"],review_confirm="yes")
        response=self.client.post("/communications/",payload)
        self.assertEqual(response.status_code,200,response.content)
        self.assertContains(response,"SMS is disabled")
        self.assertFalse(Message.objects.filter(recipient="+233240000002").exists())

    @override_settings(SMS_ENABLED=True)
    def test_staff_and_history_surfaces(self):
        self.user.access.recovery_phone = "+233240000001"
        self.user.access.save(update_fields=["recovery_phone"])
        self.assertContains(self.client.get("/communications/"), "Staff &amp; Customer SMS Center")
        self.assertContains(self.client.get("/communications/"), "staff_ids")
        payload={"action":"preview_compose","key":str(uuid.uuid4()),"target":"staff","channel":"sms","body":"Meeting reminder","staff_ids":[self.user.access.pk],"confirm_staff":"yes"}
        preview=self.client.post("/communications/",payload)
        self.assertEqual(preview.status_code,200,preview.content)
        payload.update(action="send_compose", review_token=preview.json()["token"], review_confirm="yes")
        from unittest.mock import patch
        with patch("core.sms.service.validate_config"), patch("core.sms.service.send_messages_now", side_effect=lambda user,branch,ids: list(Message.objects.filter(pk__in=ids))):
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


class SenderIdentityTests(TestCase):
    @override_settings(ARKESEL_API_KEY="isolated-test-key", SMS_SENDER_ID="MONIC-09")
    def test_hyphenated_sender_id_is_preserved_in_provider_request(self):
        from unittest.mock import patch, Mock
        from core.sms.providers import Arkesel
        response=Mock(status_code=200)
        response.json.return_value={"status":"success","data":[{"id":"test-message","recipient":"233240000009"}]}
        with patch("core.sms.providers.requests.post",return_value=response) as post:
            Arkesel().submit_many(["+233240000009"],"Test","MONIC-09","",False)
            self.assertEqual(post.call_args.kwargs["json"]["sender"],"MONIC-09")

    @override_settings(ARKESEL_API_KEY="isolated-test-key")
    def test_invalid_sender_ids_rejected(self):
        from django.core.exceptions import ValidationError
        from core.sms.providers import Arkesel
        for value in ("", "-----------", "MONIC/09", "TOO-LONG-123", "MONIC\n09"):
            with self.subTest(value=value), override_settings(SMS_SENDER_ID=value), self.assertRaises(ValidationError):
                Arkesel().validate()

    @override_settings(ARKESEL_API_KEY="isolated-test-key", SMS_SENDER_ID="MONIC 09")
    def test_status_lookup_uses_current_sender_without_sending(self):
        from unittest.mock import patch, Mock
        from core.sms.providers import Arkesel
        response = Mock(status_code=200)
        response.json.return_value={"data":{"status":"pending"}}
        with patch("core.sms.providers.requests.get", return_value=response) as get, patch("core.sms.providers.requests.post") as post:
            result=Arkesel().sender_status()
            self.assertEqual(result["status"],"pending")
            self.assertEqual(result["sender"],"MONIC 09")
            self.assertTrue(get.call_args.args[0].endswith("/MONIC%2009/status"))
            post.assert_not_called()
