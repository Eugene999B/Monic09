from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [("core", "0046_verified_owner_email_reports")]
    operations = [migrations.AddField(model_name="company", name="online_payments_enabled", field=models.BooleanField(default=False, help_text="Enable provider-backed payments and online delivery. Off: manually record payments and receive order requests."))]
