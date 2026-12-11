from decimal import Decimal
from types import SimpleNamespace

from django.test import TestCase
from django.utils import timezone

from .export_views import _rows
from .models import Audit, Movement
from .tests import Fixtures


class LaunchExportTests(Fixtures, TestCase):
    def setUp(self):
        self.setup_data()
        self.authenticate_client()
        self.day = timezone.localdate()

    def rows(self, dataset):
        return _rows(SimpleNamespace(), dataset, self.branch, self.day, self.day)[0]

    def test_quantity_added_uses_positive_movements_and_location_scope(self):
        for branch, delta, balance in [(self.branch, 7, 17), (self.branch, -2, 15), (self.other, 5, 5)]:
            Movement.objects.create(branch=branch, product=self.product, delta=delta, balance=balance,
                                    actor=self.user, reference="TEST", reason="test stock")
        result = [row for row in self.rows("quantity_added") if row["reference"] == "TEST"]
        self.assertEqual(len(result), 1)
        self.assertEqual((result[0]["added"], result[0]["before"], result[0]["after"]), (7, 10, 17))

    def test_price_changes_only_real_changes_and_numeric_difference(self):
        Audit.objects.create(branch=self.branch, actor=self.user, action="product.saved",
                             reference=self.product.sku, detail={"before": {"retail_unit": "10.00", "cost": "2"},
                             "after": {"retail_unit": "12", "cost": "2.00"}})
        rows = self.rows("price_changes")
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["difference"], Decimal("2"))
        self.assertEqual(rows[0]["field"], "Retail unit")
