# Changelog

All notable changes to the **Angelos Group Pvt. Ltd. Recruitment Platform** are documented in this file.

The format follows [Semantic Versioning](https://semver.org/):
- **MAJOR** (`X.0.0`) — breaking schema, API, or architecture changes
- **MINOR** (`0.X.0`) — new features, security hardening, or significant docs/deployment additions
- **PATCH** (`0.0.X`) — bug fixes, UI tweaks, and minor adjustments

---

## [1.2.0] — 2026-12-12

### Added
- `VERSION` file (`1.2.0`) and `CHANGELOG.md` for semantic release tracking.
- `AGENTS.md` project rule requiring every project modification to bump `VERSION`, update `CHANGELOG.md`, commit to `main`, create an annotated `v<VERSION>` Git tag, and push to `https://github.com/UzalDevkota/ANGELOS-GROUP`.
- Annotated Git tags (`v1.0.0`, `v1.1.0`, `v1.2.0`) and GitHub Releases.

---

## [1.1.0] — 2026-12-12

### Added
- Production deployment configuration: `Dockerfile`, `.dockerignore`, `.env.example`, and `DEPLOYMENT.md`.
- `GET /healthz` database readiness endpoint.
- SQLite-backed sliding-window rate limiting (`rate_limits` table) on `/login/<kind>`, `/register/<kind>`, and `/contact`.
- Honeypot bot guard (`.hp-field`) on the public contact form.
- `ProxyFix` support (`TRUST_PROXY`) and configurable `APP_ENV`, `SECRET_KEY`, `DATA_DIR`, `HOST`, `PORT`, `THREADS`, `FORCE_HTTPS`, `ADMIN_EMAIL`, and `ADMIN_PASSWORD`.

### Security
- Enforced fail-closed `SECRET_KEY` check and disabled demo seed accounts when `APP_ENV=production`.
- Added magic-byte file signature checks (`PDF`, `PNG`, `JPEG`, `DOC`, `DOCX` archive verification, `MP4`/`MOV`, `WEBM`) on uploads and forced `as_attachment=True` for `.doc`/`.docx`.
- Strengthened password policy and added `token_version` session invalidation on password change.
- Enabled `__Host-angelos_session` (`Secure`, `HttpOnly`, `SameSite=Lax`), HSTS, `Permissions-Policy`, `Cross-Origin-Opener-Policy`, generic production error handlers, and strict `urlsplit` host validation in `back()`.

---

## [1.0.0] — 2026-12-12

### Added
- Initial repository setup for the **Angelos Group Pvt. Ltd.** Recruitment Platform (`app.py`, `templates/`, `static/`, `runtime/`, `Start recruitment platform.cmd`).
- Generated project cover banner (`docs/assets/cover-banner.jpg`), app icon (`static/icons/angelos-app-icon.png`), browser favicon (`static/icons/favicon-64.png`), and 8 custom SVG module icons.
- Added comprehensive `README.md` with Mermaid architecture, pipeline, upload, and database ER flowcharts, plus `.gitignore` and `requirements.txt`.
