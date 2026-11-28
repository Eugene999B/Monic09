"""Verify issued documents without exposing private financial data."""
import base64
import hashlib
import io
import uuid
from django.conf import settings
from django.http import Http404
from django.shortcuts import get_object_or_404, render
from django.urls import reverse
from django.utils.crypto import salted_hmac, constant_time_compare
from django.views.decorators.http import require_safe
from PIL import Image, ImageDraw
from reportlab.graphics.barcode.qr import QrCodeWidget
from .models import Document, IssuedBusinessFile

def document_signature(doc):
    return salted_hmac("mo9.document.reference.v1", str(doc.pk), algorithm="sha256").hexdigest()[:40]

def document_url(doc):
    return settings.PUBLIC_SITE_ORIGIN.rstrip("/") + reverse("verify_document", args=[doc.pk, document_signature(doc)])

def new_file_url():
    token = uuid.uuid4()
    return token, settings.PUBLIC_SITE_ORIGIN.rstrip("/") + reverse("verify_business_file", args=[token])

def register_file(token, payload, format, document=None):
    IssuedBusinessFile.objects.create(id=token, sha256=hashlib.sha256(payload).hexdigest(), format=format, document=document)

def qr_png(url):
    qr = QrCodeWidget(url, barLevel="M").qr
    qr.make()
    count = qr.getModuleCount()
    scale = 8
    image = Image.new("RGB", ((count+8)*scale, (count+8)*scale), "white")
    draw = ImageDraw.Draw(image)
    for y in range(count):
        for x in range(count):
            if qr.isDark(y,x):
                left, top = (x+4)*scale, (y+4)*scale
                draw.rectangle((left,top,left+scale-1,top+scale-1), fill="black")
    output = io.BytesIO()
    image.save(output, format="PNG")
    return output.getvalue()

def qr_data(url):
    return "data:image/png;base64," + base64.b64encode(qr_png(url)).decode("ascii")

def record_status(doc):
    if not doc.finalized:
        return "Not finalized"
    if Document.objects.filter(original=doc,kind="reversal",finalized=True).exists():
        return "Reversed"
    return "Issued"

def verification_response(request, context):
    response = render(request,"verify_business_document.html",context)
    response["Cache-Control"] = "no-store"
    response["X-Robots-Tag"] = "noindex, nofollow, noarchive"
    response["Referrer-Policy"] = "no-referrer"
    return response

@require_safe
def verify_document(request, pk, signature):
    doc = get_object_or_404(Document,pk=pk)
    if not constant_time_compare(document_signature(doc),signature):
        raise Http404
    return verification_response(request,{"doc":doc,"status":record_status(doc)})

@require_safe
def verify_file(request, token):
    issued = get_object_or_404(IssuedBusinessFile.objects.select_related("document"),pk=token)
    return verification_response(request,{"issued":issued,"doc":issued.document,"status":record_status(issued.document) if issued.document else "Issued"})
