# MONIC 09 launch readiness — 11 December 2026

This review does not modify the production database.

## Changes staged
- Date-range quantity-added report reads positive movements and preserves source, before/after balances and operator.
- Price register uses actual audit snapshots; new purchase-driven weighted cost changes are recorded. Older unrecorded changes must not be invented.
- Weighted purchase cost uses actual invoice value, and invalid closing amounts are flagged instead of crashing.
- Staff SMS invitations require a separate five-minute code, with a cooldown and database-backed attempt and resend limits. Existing administrator policy remains stronger.
- Unused online-order, delivery and return exports are hidden from the export selector in manual mode. Historical authorized downloads remain possible.
- Automated workflow runs on pull requests to main.

## Remaining release gates
- Full PostgreSQL test suite and browser smoke tests; review all financial discrepancies from the existing Financial Integrity export (no automatic alteration of historical ledger).
- Confirm SMS provider credentials, MONIC 09 sender ID approval, credit and real delivery using a consenting test phone. No real messages have been sent by this patch.
- Verify production staff-site origin before domain migration; after purchase configure DNS, SSL, permitted host and CSRF origins.
- Inventory of native-app, payment, delivery, email and WhatsApp modules with route/import/test dependencies before irreversible code deletion. Retain manual MoMo, receipts, debts, customer records, inventory and financial security controls. Do not remove migrations or historical data.
- Evaluate shared product-cost policy across locations and historical pack-cost precision with the owner before changing accounting policy.
