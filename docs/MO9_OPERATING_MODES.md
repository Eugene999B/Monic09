# MONIC 09 Enterprise operating modes

Settings → Payment & order mode controls new transactions for the entire company.

- **Manual (default):** cash, staff-confirmed MoMo, bank and card remain configurable. MoMo is a recorded tender, not a provider-verified charge. Mixed and partial payment calculations use the normal ledger. The payment reference is optional; staff must confirm actual receipt. The Market sends an unpaid request to the Order Desk. No provider call, online markup, automated delivery, reservation or sale is created. Staff contact the customer and close the request after handling it; any actual transaction is posted separately at POS.
- **Online:** provider-backed POS MoMo and Market checkout can be used only with independently configured and enabled providers. Automated delivery can be separately configured. Existing requests remain requests even after switching modes.
- Turning online mode off does not erase earlier transactions or disable signed callbacks / reconciliation for already initiated payments. The business should reconcile outstanding provider payments before changing modes.
- This initial implementation keeps request handling and sales as separate records; it does not yet convert a request directly into a linked POS sale.
- Provider credentials, verified domain, actual products, company contact details and business policies must be configured before launch.
