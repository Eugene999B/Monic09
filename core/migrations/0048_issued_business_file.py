import uuid
import django.db.models.deletion
from django.db import migrations, models

class Migration(migrations.Migration):
    dependencies = [("core", "0047_online_payments_mode")]
    operations = [migrations.CreateModel(name="IssuedBusinessFile", fields=[
        ("id", models.UUIDField(default=uuid.uuid4, editable=False, primary_key=True, serialize=False)),
        ("format", models.CharField(max_length=12)),
        ("sha256", models.CharField(max_length=64)),
        ("issued_at", models.DateTimeField(auto_now_add=True)),
        ("document", models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.PROTECT, to="core.document")),
    ])]
