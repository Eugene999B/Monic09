from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [("core", "0046_verified_owner_email_reports")]
    operations = [migrations.AlterField(model_name="company", name="reference_prefix", field=models.CharField(max_length=8, blank=True, default="MO9")), migrations.AlterField(model_name="company", name="receipt_footer", field=models.CharField(max_length=240, default="Thank you for trading with MONIC 09 Enterprise.")), migrations.AddField(model_name="company", name="online_payments_enabled", field=models.BooleanField(default=False, help_text="Enable provider-backed payments and online delivery. Off: manually record payments and receive order requests."))]
