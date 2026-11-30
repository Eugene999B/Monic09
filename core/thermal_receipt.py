"""Dedicated, monochrome POS receipts sized to actual thermal paper.

No changes to transaction values; all amounts are the stored ledger values.
The roll length is measured from the actual wrapped content, not line counts.
"""
import io
from xml.sax.saxutils import escape
from django.http import HttpResponse
from django.utils import timezone
from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER, TA_RIGHT
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.units import mm
from reportlab.platypus import BaseDocTemplate, Frame, PageTemplate, Paragraph, Image, Spacer, Table, TableStyle, KeepTogether, HRFlowable
from PIL import Image as PILImage
from .brand_art import official_logo_bytes, print_fonts
from .document_verification import new_file_url, qr_png, register_file
from .services import balance
from .language_catalog import tr

def text(value):
    return escape(str(value if value is not None else "")).replace("\n", "<br/>")

def render_thermal_receipt(document, company, format_name):
    narrow = format_name == "thermal58"
    physical = (58 if narrow else 80)*mm
    # Common 58mm mechanisms have 48mm printable width; 80mm have 72mm.
    width = (48 if narrow else 72)*mm
    margin = (physical-width)/2
    top = bottom = 3*mm
    regular, bold = print_fonts()
    black = colors.black
    base = 8.2 if narrow else 9.2
    def style(name,size=base,font=regular,align=0):
        return ParagraphStyle(name,fontName=font,fontSize=size,leading=size*1.27,
                              textColor=black,alignment=align,splitLongWords=True,
                              spaceBefore=0,spaceAfter=0)
    body = style("thermal-body")
    small = style("thermal-small",7.4 if narrow else 8.2)
    center = style("thermal-center",base,align=TA_CENTER)
    tinycenter = style("thermal-footer",7.4 if narrow else 8.2,align=TA_CENTER)
    heading = style("thermal-title",11.5 if narrow else 13.5,bold,TA_CENTER)
    brand = style("thermal-brand",11 if narrow else 13,bold,TA_CENTER)
    item = style("thermal-item",base,bold)
    right = style("thermal-right",base,bold,TA_RIGHT)
    grand = style("thermal-grand",16 if narrow else 20,bold,TA_CENTER)
    cap = style("thermal-cap",8 if narrow else 9,bold)
    story = []
    def p(value,sty=body):
        return Paragraph(text(value),sty)
    def gap(points=4):
        story.append(Spacer(1,points))
    def rule(weight=.6):
        story.append(HRFlowable(width="100%",thickness=weight,color=black,spaceBefore=3,spaceAfter=3))
    def row(label,value,heavy=False):
        # Values retain a generous column; extremely long references can wrap.
        t=Table([[p(tr(label),item if heavy else small),p(value,right if heavy else style("thermal-value",base,align=TA_RIGHT))]],colWidths=[width*.45,width*.55])
        t.setStyle(TableStyle([("VALIGN",(0,0),(-1,-1),"TOP"),("LEFTPADDING",(0,0),(-1,-1),0),("RIGHTPADDING",(0,0),(-1,-1),0),("TOPPADDING",(0,0),(-1,-1),2),("BOTTOMPADDING",(0,0),(-1,-1),2)]))
        return t
    def money(value):
        return f"{company.currency} {value:,.2f}"
    token, verify_url = new_file_url()
    # Use the exact official identity, composited onto paper and thresholded for
    # thermal output. Avoid grey gradients, filled black bands and tiny logos.
    original=PILImage.open(io.BytesIO(official_logo_bytes())).convert("RGBA")
    paper=PILImage.new("RGBA",original.size,"white")
    paper.alpha_composite(original)
    logo=paper.convert("L").point(lambda x: 0 if x<185 else 255,mode="1")
    # Crop white margins around the actual mark/wordmark.
    from PIL import ImageChops
    box=ImageChops.invert(logo.convert("L")).getbbox()
    if box: logo=logo.crop(box)
    buf=io.BytesIO();logo.save(buf,format="PNG");buf.seek(0)
    logo_width=(43 if narrow else 58)*mm
    art=Image(buf,width=logo_width,height=logo_width*logo.height/logo.width)
    art.hAlign="CENTER"
    story.extend([art,Spacer(1,4),p(company.name,brand)])
    location=document.branch.address or company.address or document.branch.name
    if document.branch.name != location: story.append(p(document.branch.name,center))
    story.append(p(location,center))
    contacts=" / ".join(x.strip() for x in (company.phone,company.secondary_phone) if x and x.strip())
    if contacts: story.append(p(contacts,tinycenter))
    rule(1)
    story.extend([p(tr(document.get_kind_display().upper()+" RECEIPT"),heading),p(document.reference,center),p(timezone.localtime(document.created_at).strftime("%d %b %Y · %H:%M"),tinycenter)])
    rule()
    if document.party:
        label="Supplier / creditor" if document.kind in ("purchase","creditor_charge","supplier_return","supplier_payment") else "Customer"
        story.append(Paragraph("<b>"+text(tr(label))+":</b> "+text(document.party.name),body))
        if company.receipt_show_contact_phone and document.party.phone: story.append(p(document.party.phone,small))
    if company.receipt_show_staff:
        staff=document.created_by.get_full_name() or document.created_by.username
        story.append(Paragraph(" <b>"+text(tr("Staff:"))+"</b> "+text(staff),small))
    if document.document_date: story.append(row("Invoice date",document.document_date.strftime("%d %b %Y")))
    if document.external_reference: story.append(Paragraph(" <b>"+text(tr("Supplier ref:"))+"</b> "+text(document.external_reference),small))
    if document.due_date: story.append(row("Due date",document.due_date.strftime("%d %b %Y")))
    if document.original_id: story.append(Paragraph(" <b>"+text(tr("Original:"))+"</b> "+text(document.original.reference),small))
    modes={"retail_pack":"Retail pack","retail_unit":"Retail","wholesale_pack":"Wholesale pack","wholesale_unit":"Wholesale","writeoff":"Write-off"}
    lines=list(document.lines.all())
    if lines:
        rule();story.append(p(tr("ITEMS"),cap));gap(3)
        for line in lines:
            quantity=str(line.quantity)+(" x "+str(line.factor) if line.factor>1 else "")
            detail=quantity+" @ "+f"{line.unit_price:,.2f}"+" · "+tr(modes.get(line.mode,line.mode.replace("_"," ").title()))
            entries=[p(line.description,item)]
            if narrow:
                entries.extend([p(detail,small),p(money(line.total),right)])
            else:
                entries.append(row(detail,money(line.total),True))
            if line.discount_percent:
                entries.append(p(tr("Discount:")+" "+f"{line.discount_percent:g}%" + (" · List "+f"{line.list_price:,.2f}" if line.list_price is not None else ""),small))
            elif line.list_price is not None and line.list_price!=line.unit_price:
                entries.append(p(tr("List price:")+" "+f"{line.list_price:,.2f}",small))
            entries.extend([Spacer(1,2),HRFlowable(width="100%",thickness=.3,color=black,spaceBefore=1,spaceAfter=3)])
            story.append(KeepTogether(entries))
    elif not document.note:
        gap(4);story.append(p(tr(document.get_kind_display()),body))
    if document.kind=="supplier_payment":
        allocations=list(document.allocations.select_related("invoice"))
        if allocations:
            rule();story.append(p(tr("APPLIED TO BILLS"),cap))
            for allocation in allocations:
                invoice=allocation.invoice
                story.append(KeepTogether([p(invoice.reference,item),row(invoice.external_reference or "Applied",money(allocation.amount))]))
    rule(1)
    total_label={"inventory_writeoff":"INVENTORY LOSS","creditor_charge":"BILL TOTAL","supplier_payment":"PAYMENT TOTAL"}.get(document.kind,"TOTAL")
    totalbox=Table([[p(tr(total_label),style("thermal-total-label",9,bold,TA_CENTER))],[p(money(document.total),grand)]],colWidths=[width])
    totalbox.setStyle(TableStyle([("BOX",(0,0),(-1,-1),1,black),("TOPPADDING",(0,0),(-1,-1),4),("BOTTOMPADDING",(0,0),(-1,-1),4),("LEFTPADDING",(0,0),(-1,-1),2),("RIGHTPADDING",(0,0),(-1,-1),2)]))
    story.append(totalbox);gap(4)
    if document.kind not in ("inventory_writeoff","creditor_charge","supplier_payment"):
        story.append(row("Paid / refunded at posting",money(document.paid)))
    if document.kind in ("sale","purchase","creditor_charge"):
        story.append(row("Current outstanding",money(balance(document)),True))
    payments=list(document.payments.all())
    if payments:
        gap(4);story.append(p(tr("PAYMENT DETAILS"),cap))
        for payment in payments:
            parts=[row(payment.get_method_display(),money(payment.amount))]
            if company.receipt_show_payment_reference and payment.reference:
                parts.append(Paragraph(" <b>"+text(tr("Ref:"))+"</b> "+text(payment.reference),small))
            story.append(KeepTogether(parts))
    if document.note:
        rule();story.append(Paragraph(" <b>"+text(tr("Note:"))+"</b> "+text(document.note),small))
    rule()
    qr_size=(33 if narrow else 38)*mm
    qr=Image(io.BytesIO(qr_png(verify_url)),width=qr_size,height=qr_size)
    qr.hAlign="CENTER"
    footer=[qr,p(tr("Scan to verify this receipt"),style("thermal-verify",8.5,bold,TA_CENTER)),Spacer(1,4)]
    if company.receipt_footer: footer.append(p(company.receipt_footer,tinycenter))
    story.append(KeepTogether(footer))
    # Measure the real content. KeepTogether's wrap returns an artificial height;
    # measure its child flowables instead, preserving the grouped layout.
    def height(flow):
        if isinstance(flow,KeepTogether):
            return sum(height(child) for child in flow._content)
        _,h=flow.wrap(width,100000)
        return h+flow.getSpaceBefore()+flow.getSpaceAfter()
    measured=sum(height(flow) for flow in story)
    # One exact-length page for normal receipts. Very long transactions paginate
    # at a manageable roll segment rather than producing oversized PDF pages.
    page_height=max(75*mm,min(900*mm,measured+top+bottom+5*mm))
    output=io.BytesIO()
    pdf=BaseDocTemplate(output,pagesize=(physical,page_height),title=document.reference,author=company.name,
                        leftMargin=margin,rightMargin=margin,topMargin=top,bottomMargin=bottom)
    frame=Frame(margin,bottom,width,page_height-top-bottom,leftPadding=0,rightPadding=0,topPadding=0,bottomPadding=0)
    pdf.addPageTemplates(PageTemplate(id="thermal",frames=[frame]))
    pdf.build(story)
    payload=output.getvalue()
    register_file(token,payload,"pdf",document)
    response=HttpResponse(payload,content_type="application/pdf")
    response["Content-Disposition"]=f'inline; filename="{document.reference}-{format_name}.pdf"'
    response["Cache-Control"]="private, no-store"
    response["X-Document-Verification"]=verify_url
    return response
