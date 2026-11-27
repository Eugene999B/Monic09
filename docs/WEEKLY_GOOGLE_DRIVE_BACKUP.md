# MO9 weekly encrypted backup to company Google Drive

Status: **prepared, not activated** until the company owner completes Google Apps Script authorization, secret configuration and a successful restore-validation test.

## Owner and destination

- Google account: **monic09enterprise@gmail.com** (never the owner's personal account).
- Company Drive folder: [MONIC 09 Enterprise - Encrypted Weekly Backups](https://drive.google.com/drive/folders/15HUuUOLo6oDqP-RKd2WuKb4flm1EsNo9). This folder belongs to the MONIC 09 Enterprise Google account.
- Scheduler: a private Google Apps Script owned by the **MONIC 09 Enterprise** account. **No Railway cron, separate Railway app, new database, webhook queue or worker** is used.
- Target schedule: **Sunday, 02:00–03:00 GMT (Ghana time)**. Apps Script clock triggers are approximate, not second-exact.
- Format: existing MO9 AES-256-GCM encrypted signed full-system backup, \`.monic09.enc\`.
- File names: \`MO9-FULL-BACKUP-YYYY-MM-DD-HHmm.monic09.enc\`.
- Retention: the **most recent four verified** backups; previous backups survive failed exports/uploads.
- Verification: SHA-256 of downloaded bytes must equal server header, and Google Drive re-read must produce the same SHA-256 and size. **This does not prove an actual restore**.

## Costs

No new Railway service or background polling. Google Apps Script and Drive may be free **within account quotas**. One export per week uses some existing Railway CPU, memory and outgoing bandwidth, so **zero Railway usage charge cannot be guaranteed**. Google's URL Fetch has a 50 MB response limit and Apps Script execution has a 6-minute limit. We conservatively reject server exports larger than 40 MiB; there is no truncation or partial success. The existing in-site encrypted backup can support at most 100 MiB; applications exceeding Apps Script's limit need a different transport (not a blind increase in limit).

## One-time owner setup (required for activation)

1. From **Railway → MO9 → monic09-web → Variables** only (not the SMS worker), configure:
   - \`MONIC09_GDRIVE_BACKUP_ENABLED=1\`
   - \`MONIC09_GDRIVE_BACKUP_HMAC_KEY=<random secret of >=32 characters>\`
   - \`MONIC09_GDRIVE_BACKUP_PASSPHRASE=<strong unique secret of >=24 characters>\`
   Use independently generated secrets. These values are never hardcoded in repository code or URLs.
2. **Store the encryption passphrase offline** in the company recovery register, away from the Google Drive account and away from Railway; retain the original **DJANGO_SECRET_KEY** in a separate privileged recovery/escrow process too. Existing restore uses an HMAC derived from that Django key, so losing/rotating it may invalidate historical signatures. Never paste these into emails, Google Drive files or Apps Script source. A Google script does **not** require either the backup passphrase or the Django key.
3. While signed into \`monic09enterprise@gmail.com\`, create a **new private project** at https://script.google.com/ . Copy all source from \`ops/google_drive_weekly_backup.gs\` into the project's \`Code.gs\`. Do not share it publicly or with non-administrators.
4. Under **Project settings → Script properties**, set:
   - \`MONIC09_BACKUP_SIGNING_KEY\` = the exact value of Railway \`MONIC09_GDRIVE_BACKUP_HMAC_KEY\`
   - \`MONIC09_BACKUP_FOLDER_ID=15HUuUOLo6oDqP-RKd2WuKb4flm1EsNo9\`
5. Save and run \`installWeeklyMonic09Trigger\` **once**. The company Google account must **approve Google's consent screens** for Drive, Mail and external HTTPS requests. The function replaces only the weekly MO9 trigger, avoiding duplicates.
6. Run \`weeklyMonic09Backup\` **once manually** and verify a dated encrypted file appears in the folder, with a \`verified-sha256=\` description and a success email to \`monic09enterprise@gmail.com\`. Verify the file's bytes match the digest. Then, in MO9's existing **Settings → Backup → Validate**, test that file using the offline encryption passphrase. Record a separate restoration rehearsal in an isolated database.
7. Check Google Apps Script **Executions** after the first scheduled Sunday and ensure the **latest four backups** are present. A failed attempt sends an alert and **never deletes previous successful backups**.

**Do not enable a schedule and leave it untested.** Until steps 1–7 succeed, automated backups are **not running**.

## Data security and controls

- Server endpoint: \`POST https://staff.monic09.invalid/settings/backup/google/export/\`.
- This is *export-only*. It cannot restore or reset data and never uses the administrator password.
- A versioned HMAC-SHA256 signature covers method, fixed path and short-lived Unix timestamp. Request signature is provided in HTTP headers, **never in a query string**. The server enforces a 5-minute signature window and a separate long secret, with the feature **disabled by default**.
- Accepts requests only on the official staff hostname. The script does not accept an arbitrary export URL, reducing accidental delivery to third parties.
- Backup content is already encrypted server-side **before Google receives it**. Google script only sees ciphertext.
- The Google app does not store the encryption passphrase. This means a stolen Drive account alone is not enough to decrypt content, but the offline passphrase and the original MO9 signing key must remain recoverable.
- The script uses a single-instance lock and skips duplicate confirmed backups on the same Ghana date. Old files are pruned **only after** successfully downloading, uploading, re-reading and hashing a fresh archive.
- Existing manual Backup, Validate, Restore and Reset workflows remain unchanged.
- The script can validate upload integrity, not plaintext DB/business consistency. A restore rehearsal is required, and MO9 currently requires matching migration schema for a restore. **Releases must retain a compatible recovery path for backups from older weeks.**

## Troubleshooting

- HTTP 404: feature disabled, missing server secrets or incorrect host.
- HTTP 403: HMAC mismatch or expired timestamp; check Script Properties and UTC clock.
- HTTP 409: an export is already underway.
- HTTP 413: MO9's encrypted backup exceeds export/script size limits or the existing archive cap. **Do not increase thresholds blindly**; plan a streaming/bulk snapshot transport with chunking or separate storage.
- HTTP 503: database snapshot could not be acquired or exporter failed. Existing backups must be kept.
- Google Drive quota exceeded: do **not** delete the last known-good backups merely to clear space; review quota and safe relocation first.
- No success email: check Drive folder, Google Apps Script Executions and Script Property \`MONIC09_LAST_BACKUP_SUCCESS_UTC\`; mail delivery can fail separately after a valid upload.
- If a Sunday schedule fails, fix the problem and rerun manually; do not assume it will retry automatically.

## Verification evidence required

- Passing Django unit tests \`core.test_google_drive_backup\`, full MO9 CI and no unintended Android/Hubtel changes.
- One **successful real backup**, matching SHA-256 and file size, and explicit MO9 website Validate confirmation.
- Successful **isolated restore test** before describing the backup strategy as disaster-recovery-complete.
- Last four successful weekly backup dates and independently stored owner recovery credentials.
