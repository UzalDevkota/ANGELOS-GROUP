ANGELOS GROUP PVT. LTD. — LOCAL RECRUITMENT DEMO
===================================

START ON WINDOWS — ONLY ON THIS COMPUTER
1. Right-click the ZIP and select Extract All. Choose a folder you can write to, then select Extract. Do not run files from inside the ZIP.
2. Open the extracted Recruitment-Platform folder. Double-click "Start recruitment platform.cmd". Keep its black window open while you use the site.
3. In your browser's address bar, type http://127.0.0.1:8765 and press Enter. This address works only on this computer; it does not publish anything online.
4. Use the portal links to sign in with the demo accounts below. The contact form saves messages in this computer's database; it does not send email.
5. To stop the site, return to the black window and press Ctrl+C, then close it.

If the page doesn't open, check that the black window is still open and retry the address. If its message says the port is already in use, another copy may already be running: close that copy before starting this one, or use the existing copy at the same address. Do not assume an existing copy contains the newest changes. The bundled Python runtime is for 64-bit Windows; no internet connection is needed after extraction.

DEMO ACCOUNTS
Admin:      admin@demo.local       Admin@12345
Agency:     agency@demo.local      Agency@12345
Candidate:  candidate@demo.local   Candidate@12345
Agency 2:   agency2@demo.local     Agency@12345
Use the separate portal sign-in for each account. Candidate, agency and login records are fictional demo data. The company name, Nepal head office contacts and services on the public site are based on angelosgrouppvtltd.com. WhatsApp is intentionally not configured because a Nepal office number was not confirmed. Use fictional data only. Changing a password does not make this application safe for real candidate information.

WHAT WORKS
Candidate and agency self-registration (agency login needs admin approval); admin candidate creation and review; profile editing; unique candidate IDs and duplicate email, phone and passport checks; approved agency assignments; status changes and a chronological activity history; selected candidates and agency-specific document stages; interview scheduling and completion; internal messages and notifications; private local file uploads, previews and downloads (50 MB each); document search; candidate Excel export; generated printable CV; public contact enquiries.
Status is a global candidate field; document stages and selections are specific to each agency. When a candidate leaves Selected, current agency selection markers are cleared; historic activity remains. A new agency must select the candidate again to place them on its own My Selection list.
Files marked for agencies are visible only to approved agencies assigned that candidate. Admins see all files. Candidates see their own; they can delete files that they uploaded. In the candidate portal, Documents & media has a separate upload box for each document category. Choose one or more files in the relevant box (on Windows hold Ctrl to select multiple files), choose whether assigned agencies may view each selected file, then press that box's upload button. The sharing choice applies separately to every file in that upload. Up to 10 files can be uploaded at once, up to 50 MB per file and 200 MB total; if one file fails validation, none in the batch are saved. Repeat uploads add files and never replace existing ones. Introduction videos in MP4, WebM or MOV can be played on the profile when the browser supports the file's codec, with standard play and seek controls. MP4 with H.264/AAC or WebM with VP8/VP9 is recommended; download or convert unsupported videos. Candidate edits send the profile back for admin review. Users can change their passwords.

IMPORTANT LIMITS
This is a LOCAL DEMO / STARTER, not a production-ready recruitment service. SQLite records and uploaded files are stored unencrypted in the data subfolder on this computer, NOT in cloud storage. Anyone with access to that folder can read or copy them. Back up the entire data folder while the server is stopped. Do not put passports or other real sensitive personal data here without proper security, consent and privacy review. The demo credentials are public, and there is no account recovery, email delivery, multi-factor authentication, brute-force protection, external security audit or cloud backup. The server listens only on 127.0.0.1; it is not a shared online service. HTTPS, secure cloud storage, robust file-content/malware scanning and a production deployment must be added before real-world use.

Not yet included: WhatsApp/maps integration, real-time push (refresh to see others' updates), a public live-chat widget, bulk assignment of documents to multiple candidate profiles, folder/rename/replace controls, candidate or agency deletion, agency editing, granular per-agency file permissions, bulk exports of selected-only candidates, charts, automatic CV PDF, automatic interview reminders, and a full audit trail of administrative account/assignment changes. No real email or WhatsApp is sent. Assigned agencies share any file explicitly marked for agency access; they cannot see other agencies' remarks or conversations. Documents can be updated by uploading another version and deleting the old file where permitted. File-type checking is extension-based only; do not upload untrusted files.

BEFORE PUBLIC DEPLOYMENT — NOT READY TO PUBLISH
Do not expose this local server to the internet or upload real personal records. A qualified developer or security team must first:
- Replace the public demo accounts and seed data with real, independently provisioned accounts, add stronger authentication, account recovery, MFA, rate limiting, secure sessions and a way to revoke access.
- Provision a supported server and HTTPS, production secrets and a managed database with encrypted storage, private object storage, strict per-user authorization and tested backups. Never place private files in a public web folder.
- Add file content validation and malware scanning, production logging/monitoring and an independent security review and penetration test. Confirm authorization and privacy risks are addressed before real use.
- Arrange a privacy policy, consent, retention and deletion procedures and legal review for the countries involved. Configure real email delivery/contact handling and any desired WhatsApp or maps only after verifying the details.
- Test all role permissions, data migration, restore procedures and intended workflows on a private staging environment. Confirm the production domain and DNS with the owner; do not overwrite the existing public site without approval. Public deployment needs a hosting account and associated costs, none configured in this package.

The public wording no longer calls the site a demo, but this package remains a local, unencrypted test system with public demo credentials. Its appearance does not change its security status. This package does not publish a website.

EXISTING LOCAL DATA
This revised ZIP is a separate copy and starts with fresh demo data. To preserve records from the previous local version, stop both versions and back up the old version's entire data folder. Before first starting this version, copy that data folder into this version's extracted Recruitment-Platform folder. Do not replace an existing data folder without backing it up; the database, secret key and private_files subfolder must stay together. This changes no records in the old copy. Existing fictional demo agency names in a copied database are not automatically renamed.

The official Angelos Group logo was taken from https://angelosgrouppvtltd.com/wp-content/uploads/2025/08/cropped-s-e1755322506939.png. The supplied dependencies are bundled in runtime. The application source is app.py, with templates and CSS in their named folders. Data is created on the first start.
