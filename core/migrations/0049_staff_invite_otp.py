from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [("core", "0048_issued_business_file")]
    operations = [
        migrations.AddField(model_name="staffinvitation", name="otp_digest", field=models.CharField(max_length=64, blank=True, default="")),
        migrations.AddField(model_name="staffinvitation", name="otp_expires_at", field=models.DateTimeField(null=True, blank=True)),
        migrations.AddField(model_name="staffinvitation", name="otp_sent_at", field=models.DateTimeField(null=True, blank=True)),
        migrations.AddField(model_name="staffinvitation", name="otp_attempts", field=models.PositiveIntegerField(default=0)),
        migrations.AddField(model_name="staffinvitation", name="otp_sends", field=models.PositiveIntegerField(default=0)),
        migrations.AddField(model_name="staffinvitation", name="otp_verified_nonce", field=models.CharField(max_length=64, blank=True, default="")),
    ]
