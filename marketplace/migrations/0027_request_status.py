from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [("marketplace", "0026_merge_customer_email"), ("core", "0047_online_payments_mode")]
    operations = [migrations.AlterField(model_name="onlineorder", name="status", field=models.CharField(max_length=24, default="awaiting_payment", choices=[("request_received", "Request received"), ("request_reviewed", "Under review"), ("request_closed", "Request closed"), ("awaiting_payment", "Awaiting payment"), ("paid", "Paid"), ("confirmed", "Confirmed"), ("preparing", "Preparing"), ("ready_pickup", "Ready for pickup"), ("out_for_delivery", "Out for delivery"), ("delivered", "Delivered"), ("picked_up", "Picked up"), ("cancelled", "Cancelled"), ("refund_pending", "Refund pending"), ("refunded", "Refunded")]))]
