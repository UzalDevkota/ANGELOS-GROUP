# Production Deployment & Security Guide

This guide explains how to deploy the **Angelos Group Pvt. Ltd. Recruitment Platform** safely to a public server, VPS, or container platform.

---

## 1. Security Hardening Built Into `app.py`

When `APP_ENV=production` is set:

- **No Demo Accounts:** Demo seed users (`admin@demo.local`, etc.) are never created. An empty database bootstraps **only** from `ADMIN_EMAIL` and `ADMIN_PASSWORD`.
- **Mandatory Secret Key:** The app refuses to start unless `SECRET_KEY` is provided (`>= 32` characters).
- **Strict HTTPS Session Cookies:** Sets `__Host-angelos_session`, `HttpOnly`, `SameSite=Lax`, `Secure`, `8h` session lifetime, plus `Strict-Transport-Security` (HSTS).
- **Session Invalidation:** Changing a user's password increments `token_version` in SQLite and invalidates all older sessions.
- **Brute-Force & Spam Rate Limiting:** SQLite-backed rate limits guard `/login/<kind>` (5 attempts per IP+email and 20 per IP per 15 min), `/register/<kind>` (5 per IP per 15 min), and `/contact` (5 per IP per 15 min + honeypot field).
- **Stronger Password Policy:** Requires 10–128 characters with at least 3 character classes (uppercase, lowercase, digit, symbol), or a 14+ character passphrase with at least 2 classes.
- **Magic-Byte Upload Verification:** Uploaded files are validated by both extension and file header/signature (`PDF`, `PNG`, `JPEG`, `DOC`, `DOCX` structure check, `MP4`/`MOV`, `WEBM`) before committing; `.doc`/`.docx` downloads are forced as attachments.
- **Reverse Proxy Support (`ProxyFix`):** Honors `X-Forwarded-For`, `X-Forwarded-Proto`, `X-Forwarded-Host`, and `X-Forwarded-Port` when `TRUST_PROXY=1`.
- **Security Headers & Safe Redirects:** Enforces `CSP`, `X-Frame-Options: DENY`, `X-Content-Type-Options: nosniff`, `Referrer-Policy: same-origin`, `Permissions-Policy`, `Cross-Origin-Opener-Policy`, `Cache-Control: no-store`, and strict same-origin `urlsplit` checks on redirects.
- **Healthcheck Endpoint:** `GET /healthz` verifies SQLite connectivity and returns `{"status": "ok"}`.

---

## 2. Pre-Deployment Checklist

Before going live:

1. **Generate a strong `SECRET_KEY`:**
   ```bash
   python3 -c "import secrets; print(secrets.token_hex(32))"
   ```
2. **Set initial admin credentials** (`ADMIN_EMAIL` and `ADMIN_PASSWORD`) in your environment/secret manager, then rotate or remove `ADMIN_PASSWORD` after first startup if desired.
3. **Never copy local `data/` demo data** to production. Start with a clean `DATA_DIR` on an encrypted persistent volume.
4. **Terminate HTTPS/TLS** at your reverse proxy (Nginx, Caddy, Cloudflare, or PaaS load balancer) and allow up to `205M` request body size for multi-file uploads.
5. **Back up `DATA_DIR` regularly** (`recruitment.sqlite3` via `sqlite3 .backup` + `private_files/`) to encrypted off-server storage.
6. **Legal & Compliance:** Add your company Privacy Policy, candidate data-consent notice, and retention/deletion workflow before collecting real passport or personal records.
7. **Optional Malware Scanning:** For high-volume public uploads, run ClamAV (`clamdscan`) on `DATA_DIR/private_files` or integrate virus scanning before serving files.

---

## 3. Deploy with Docker

```bash
cp .env.example .env
# Edit .env with your generated SECRET_KEY and admin credentials

docker build -t angelos-recruitment .
docker run -d \
  --name angelos-recruitment \
  --restart unless-stopped \
  --env-file .env \
  -p 127.0.0.1:8765:8765 \
  -v angelos_data:/data \
  angelos-recruitment
```

Verify health:
```bash
curl http://127.0.0.1:8765/healthz
```

---

## 4. Nginx Reverse Proxy + HTTPS Example (Ubuntu VPS)

```nginx
server {
    listen 80;
    server_name portal.yourdomain.com;
    return 301 https://$host$request_uri;
}

server {
    listen 443 ssl http2;
    server_name portal.yourdomain.com;

    # Managed by Certbot (Let's Encrypt)
    ssl_certificate     /etc/letsencrypt/live/portal.yourdomain.com/fullchain.pem;
    ssl_certificate_key /etc/letsencrypt/live/portal.yourdomain.com/privkey.pem;

    # Match app's 200 MB batch upload limit
    client_max_body_size 205M;

    location / {
        proxy_pass http://127.0.0.1:8765;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;
        proxy_set_header X-Forwarded-Host $host;
        proxy_set_header X-Forwarded-Port $server_port;
        proxy_read_timeout 120s;
    }
}
```

Then issue TLS certificates:
```bash
sudo certbot --nginx -d portal.yourdomain.com
```

---

## 5. PaaS Deployment (Render / Railway / Fly.io)

1. Point the service to the `Dockerfile` (or run `python app.py` with `requirements.txt`).
2. Attach a **persistent disk/volume** and set `DATA_DIR` to that mount path (for example `/data`).
3. Configure environment variables from `.env.example` (`APP_ENV=production`, `SECRET_KEY`, `FORCE_HTTPS=1`, `TRUST_PROXY=1`, `ADMIN_EMAIL`, `ADMIN_PASSWORD`).
4. Set the healthcheck path to `/healthz`.
