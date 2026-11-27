# MO9 role-based Email Centre (safe rollout)

## Architecture

- Cloudflare **Free** Email Routing receives `@monic09.invalid` mail.
- The optional Cloudflare Email Worker (`cloudflare/monic09-email-router.js`)
  posts a signed, bounded RFC822 message to
  `https://staff.monic09.invalid/email/ingest/`.
- Django validates timestamp, HMAC, recipient and size, and saves plain text
  in PostgreSQL under the matching departmental mailbox.
- Staff sign into their existing MO9 accounts. Authorized staff see only
  mailbox assignments with branch scoping; only staff also holding the
  `core.send_messages` permission may send from assigned addresses.
- Internal MO9-to-MO9 messages are delivered directly into PostgreSQL.
- External human messages and automated reports are queued by MO9 and
  delivered through the existing Brevo **HTTPS API** using `monic09-sms`.
- Cloudflare is **not** used for outbound delivery and needs no paid plan.
  Brevo's current free sending allowance is separate and subject to limits.

## Status after merging (feature flag defaults OFF)

No inbound routing is changed as part of this code change. Cloudflare's existing
forwarding rules and catch-all to the verified company Gmail remain intact.
No user, finance, customer or sale records are migrated or overwritten.
This feature does not store attachments or HTML email bodies. Messages with
attachments, HTML-only messages or larger than 1 MiB fall back to verified
Gmail, not MO9.

To activate safely:

1. Wait until Cloudflare Email Routing is active; confirm an external test to
   `support@monic09.invalid` arrives at the verified company Gmail.
2. Create and verify a Brevo account and authenticate `monic09.invalid` as
   a sender domain (add Brevo's actual DKIM/verification records to Cloudflare;
   **do not replace Cloudflare's MX or add multiple SPF records**).
3. Set the following on **both** `monic09-web` and `monic09-sms`:
   - `MONIC09_EMAIL_PROVIDER=brevo`
   - `MONIC09_EMAIL_ENABLED=1`
   - `MONIC09_BREVO_API_KEY=...` (secure secret, never commit)
   - `MONIC09_BREVO_SECURITY_FROM_EMAIL=security@monic09.invalid`
   - `MONIC09_BREVO_TRANSACTION_FROM_EMAIL=transactions@monic09.invalid`
   - `MONIC09_SUPPORT_REPLY_TO_EMAIL=support@monic09.invalid`
4. Choose a strong independent 48+ character random
   `MONIC09_EMAIL_INGEST_SECRET`, assign it to `monic09-web` and add as
   Cloudflare Worker **secret**, not plain-text source.
5. Deploy the Email Worker from `cloudflare/monic09-email-router.js`; configure
   `FALLBACK_EMAIL=monic09enterprise@gmail.com` (verified destination).
   **Do not point live routing rules to it yet.**
6. On `monic09-web`, set `MONIC09_EMAIL_CENTER_ENABLED=1`; use the staff
   `/email/` page to assign read/send rights. Test an internal message.
7. Test the Worker with a controlled external sender using ONE temporary rule.
   Ensure the signed MO9 inbound message is visible to its authorized staff,
   verify failed ingestion forwards to Gmail, and verify duplicates are ignored.
8. Move the desired Cloudflare email patterns from Gmail forwarding to the Worker.
   To support future dynamic inbox addresses, route the catch-all to the Worker
   too. Unknown aliases, failures and oversized mail will be forwarded to the
   existing company Gmail by the Worker.
9. After verified sender delivery, set `MONIC09_EMAIL_CENTER_ENABLED=1`
   also on `monic09-sms` and verify the `deliver_outgoing` worker job.
   Existing email notices require their separate
   `MONIC09_EMAIL_NOTIFICATIONS_ENABLED=1` opt-in flag.
10. Only after reviewing verified staff email identities and notification
    consent, enable closing reports. Reports are queued exactly once per
    closing for superusers and branch-authorized report viewers.

## Safety and troubleshooting

- Railway Hobby blocks SMTP ports. This integration uses HTTPS APIs only.
- Never place Brevo credentials in GitHub, Cloudflare Worker source or chats.
- Cloudflare Worker processing on Free is subject to resource limits. Fallback
  is the verified business Gmail account, not an unverified destination.
- HMAC includes UTC Unix seconds, envelope recipient, and SHA-256 of raw MIME;
  messages outside a 5-minute window are rejected.
- Received mail only stores safe plain text. No HTML execution or attachment
  hosting is introduced. Missing or HTML-only parts require sender follow-up.
- Brevo HTTP 201 means **submitted**, not recipient delivered. Provider timeouts
  are marked **uncertain** and require review rather than blind re-sending.
- Existing MO9 `core.email_identity` automatic notifications continue to
  use the existing outbox, consent and verification checks.
- Staff cannot grant themselves mailbox access. Owner actions are recorded in
  MO9's business audit trail.
- Roll back by setting `MONIC09_EMAIL_CENTER_ENABLED=0` on web and worker, and
  restore Cloudflare forwarding rules to Gmail. Keep the additive DB tables.
