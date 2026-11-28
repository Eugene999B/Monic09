import hashlib, io
from decimal import Decimal
from django.test import TestCase, override_settings
from django.contrib.auth.models import User
from django.urls import reverse
from openpyxl import load_workbook
from .models import Branch, Company, Document, IssuedBusinessFile
from .document_verification import document_signature, qr_png
from .receipt_pdf import render_receipt_pdf
from .exports import export

@override_settings(PUBLIC_SITE_ORIGIN="https://monic09.example")
class VerificationTests(TestCase):
    def setUp(self):
        self.company=Company.objects.create(name="MONIC 09 Enterprise", currency="GHS")
        self.branch=Branch.objects.create(name="Main",code="main")
        self.user=User.objects.create_user(username="private-cashier")
        self.doc=Document.objects.create(reference="MO9-TEST-001",branch=self.branch,kind="sale",total=Decimal("20.00"),paid=Decimal("20.00"),created_by=self.user,note="private-note-marker")
    def test_reference_and_invalid_signature(self):
        page=self.client.get(reverse("verify_document",args=[self.doc.pk,document_signature(self.doc)]))
        self.assertContains(page,self.doc.reference)
        self.assertNotContains(page,"private-note-marker")
        self.assertNotContains(page,"private-cashier")
        self.assertEqual(self.client.get(reverse("verify_document",args=[self.doc.pk,"wrong"])).status_code,404)
        self.assertTrue(qr_png("https://monic09.example/verify/").startswith(b"\x89PNG"))
    def test_receipt_formats_register_exact_bytes(self):
        for fmt in ("a4","thermal80","thermal58"):
            result=render_receipt_pdf(self.doc,fmt)
            self.assertTrue(result.content.startswith(b"%PDF"))
            issued=IssuedBusinessFile.objects.get(sha256=hashlib.sha256(result.content).hexdigest())
            self.assertEqual(issued.document,self.doc)
            page=self.client.get(reverse("verify_business_file",args=[issued.pk]))
            self.assertContains(page,issued.sha256)
            self.assertNotContains(page,"private-note-marker")
    def test_export_formats_have_fingerprints(self):
        for fmt in ("pdf","docx","xlsx","csv"):
            response=export([{"item":"private-report-value","amount":Decimal("2.5")}],fmt,"Private report",self.company,[("item","Item"),("amount","Amount")])
            issued=IssuedBusinessFile.objects.get(sha256=hashlib.sha256(response.content).hexdigest())
            self.assertEqual(issued.format,fmt)
            page=self.client.get(reverse("verify_business_file",args=[issued.pk]))
            self.assertContains(page,issued.sha256)
            self.assertNotContains(page,"private-report-value")
            if fmt=="xlsx":
                book=load_workbook(io.BytesIO(response.content))
                self.assertIn("Document verification",book.sheetnames)
            if fmt=="csv":
                self.assertIn(str(issued.pk),response["Content-Disposition"])

    def test_thermal_paper_width_and_single_page(self):
        import re
        for fmt, width in (("thermal80",80),("thermal58",58)):
            result=render_receipt_pdf(self.doc,fmt)
            match=re.search(rb"/MediaBox\s*\[\s*0\s+0\s+([\d.]+)\s+([\d.]+)\s*\]",result.content)
            self.assertIsNotNone(match)
            self.assertAlmostEqual(float(match.group(1))*25.4/72,width,places=2)
            self.assertEqual(len(re.findall(rb"/Type\s*/Page\b",result.content)),1)
            self.assertLess(float(match.group(2))*25.4/72,220)
