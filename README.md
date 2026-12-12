<p align="center">
  <img src="docs/assets/cover-banner.jpg" alt="Angelos Group Pvt. Ltd. — Overseas Recruitment & Talent Placement Platform" width="100%">
</p>

<div align="center">

<img src="static/icons/angelos-app-icon.png" alt="Angelos Group App Icon" width="84">

# ANGELOS GROUP PVT. LTD. — Recruitment Platform

**A multi-role overseas recruitment, candidate pipeline, document vault, and placement tracking platform built with Python, Flask, Waitress, and SQLite.**

[![Version](https://img.shields.io/badge/Version-v1.2.0-7BC5A3?style=for-the-badge)](CHANGELOG.md)
[![Python](https://img.shields.io/badge/Python-3.12%2B-173B59?style=for-the-badge&logo=python&logoColor=white)](https://www.python.org/)
[![Flask](https://img.shields.io/badge/Flask-3.1.0-173B59?style=for-the-badge&logo=flask&logoColor=white)](https://flask.palletsprojects.com/)
[![Waitress](https://img.shields.io/badge/Waitress-3.0.2-7BC5A3?style=for-the-badge)](https://docs.pylonsproject.org/projects/waitress/)
[![SQLite](https://img.shields.io/badge/SQLite-Local%20DB-173B59?style=for-the-badge&logo=sqlite&logoColor=white)](https://www.sqlite.org/)

</div>

---

> [!WARNING]
> **Local Demo / Starter Notice:** This package is configured as a local server (`http://127.0.0.1:8765`) with unencrypted local SQLite storage, local files in `data/private_files/`, and public demo accounts. Do **not** deploy directly to the public internet or upload real sensitive personal records without hardening authentication, TLS/HTTPS, encrypted storage, and malware scanning. See [Security & Production Readiness](#security--production-readiness).

---

## Table of Contents

1. [Platform Overview](#platform-overview)
2. [Core Modules & Icons](#core-modules--icons)
3. [How the Website Works (Flowcharts)](#how-the-website-works-flowcharts)
   - [1. Role-Based Portal Architecture](#1-role-based-portal-architecture)
   - [2. End-to-End Recruitment & Visa Pipeline](#2-end-to-end-recruitment--visa-pipeline)
   - [3. Document Upload, Privacy & Agency Sharing Flow](#3-document-upload-privacy--agency-sharing-flow)
   - [4. Database Entity-Relationship Diagram](#4-database-entity-relationship-diagram)
4. [Quick Start](#quick-start)
5. [Demo Accounts](#demo-accounts)
6. [Routes & Feature Reference](#routes--feature-reference)
7. [Project Structure](#project-structure)
8. [Security & Production Readiness](#security--production-readiness)

---

## Platform Overview

**Angelos Group Pvt. Ltd.** supports overseas recruitment and manpower placement across **Europe and Dubai**. This web application connects three distinct user groups inside a single unified platform:

- **Candidates** — register accounts, maintain structured CVs and profile details, upload categorized documents and introduction videos, choose per-upload agency sharing permissions, generate printable CVs, and message the admin team.
- **Partner Agencies** — request partnership access (verified by an admin), browse and filter assigned candidates, schedule/record interviews, update candidate recruitment statuses, manage agency-specific 4-step document & visa processing stages, and export candidate directories to Excel (`.xlsx`).
- **Administrators** — oversee pipeline KPIs, review and approve candidate profiles and agency registrations, assign candidates to approved agencies, inspect the global document library and public website enquiries, track chronological audit logs, and communicate directly with both candidates and agencies.

---

## Core Modules & Icons

| Icon | Module | Description |
| :---: | :--- | :--- |
| <img src="static/icons/candidate.svg" width="36" alt="Candidate Icon"> | **Candidate Portal** | Self-registration, detailed profile editor, automatic `CAN-00001` ID assignment, printable CV generator (`/candidate/<id>/cv`), and multi-category file uploads. |
| <img src="static/icons/agency.svg" width="36" alt="Agency Icon"> | **Agency Workspace** | Partner directory filterable by search, status, position, nationality, experience, and sorting; dedicated **My Selection** view for shortlisted candidates. |
| <img src="static/icons/admin.svg" width="36" alt="Admin Control Icon"> | **Admin Governance** | Executive dashboard, candidate & agency approval gates, candidate-to-agency assignment controls, and enquiry inbox. |
| <img src="static/icons/documents.svg" width="36" alt="Document Vault Icon"> | **Private Document Vault** | Category-organized uploads (`CV`, `Passport`, `Photograph`, `Certificate`, `Experience letter`, `Education`, `Introduction video`, `Other`) stored locally with UUID filenames and inline video playback. |
| <img src="static/icons/interview.svg" width="36" alt="Interview Icon"> | **Interview Tracking** | Agencies schedule or log completed interviews with date/time, result, and remarks—automatically notifying admins and candidates. |
| <img src="static/icons/visa.svg" width="36" alt="Visa Stage Icon"> | **4-Stage Visa Processing** | Agency-specific progress tracker (`Doc Process` → `Doc Received` → `Visa Issued` → `Candidates Arrived`) for `Selected` candidates. |
| <img src="static/icons/messages.svg" width="36" alt="Messaging Icon"> | **Messaging & Alerts** | Built-in direct messaging between users and the admin team, plus persistent in-app notifications. |
| <img src="static/icons/export.svg" width="36" alt="Excel Export Icon"> | **Excel Export** | One-click `.xlsx` export of candidate records with formula-injection sanitization (`'`). |

---

## How the Website Works (Flowcharts)

### 1. Role-Based Portal Architecture

```mermaid
flowchart TD
    Visitor["Public Visitor"] --> Home["Public Landing Page (/)"]
    Home --> Contact["Submit Enquiry (POST /contact)"]
    Contact --> ContactsDB[("contacts table + Admin Notification")]

    Home --> Auth{"Portal Login / Register"}
    Auth -->|"/register/candidate"| CandReg["Candidate Account + Profile Created (approved=0)"]
    Auth -->|"/register/agency"| AgReg["Agency Account Created (approved=0)"]

    Auth -->|"/login/candidate"| CandPortal["Candidate Portal (/candidate/cid)"]
    Auth -->|"/login/agency"| AgGate{"Agency Approved?"}
    AgGate -- "No" --> AgBlocked["Blocked: Awaiting Admin Approval"]
    AgGate -- "Yes" --> AgPortal["Agency Portal (/candidates)"]
    Auth -->|"/login/admin"| AdminPortal["Admin Dashboard (/dashboard)"]

    AdminPortal --> AdminActions["Approve Profiles & Agencies · Assign Candidates · Enquiries · Documents · Activity"]
    AgPortal --> AgActions["Filter Assigned Candidates · Interviews · Status · 4-Step Visa Stage · Export .xlsx"]
    CandPortal --> CandActions["Edit Profile · Upload Docs/Video · Printable CV · Messages · Notifications"]
```

### 2. End-to-End Recruitment & Visa Pipeline

```mermaid
flowchart TD
    Start(["Candidate Created or Self-Registered"]) --> Review{"Admin Approves Profile?"}
    Review -- "No (approved = 0)" --> Hidden["Hidden from Agencies"]
    Hidden -->|"Admin clicks Approve"| Approved["Profile Visible (approved = 1)"]
    Review -- "Yes" --> Approved

    Approved --> Assign["Admin Assigns Candidate to Approved Agency"]
    Assign --> Avail["Status: Available"]

    Avail --> Interview["Agency Schedules / Completes Interview"]
    Interview --> StatusChange{"Agency or Admin Updates Status"}

    StatusChange -->|"Pending"| Pending["Status: Pending"]
    StatusChange -->|"Hold"| Hold["Status: Hold"]
    StatusChange -->|"Selected"| Selected["Status: Selected (sets agency selected_at)"]

    Pending --> StatusChange
    Hold --> StatusChange

    Selected --> Stage1["Stage 1: Doc Process"]
    Stage1 --> Stage2["Stage 2: Doc Received"]
    Stage2 --> Stage3["Stage 3: Visa Issued"]
    Stage3 --> Stage4["Stage 4: Candidates Arrived"]

    Selected -.->|"If status leaves Selected"| ResetSel["Clears selected_at on assignments (history preserved)"]
    ResetSel --> StatusChange
```

> [!NOTE]
> **Profile Edit Re-Review Rule:** Whenever a candidate edits and saves their own profile (`POST /candidate/<cid>`), `approved` is automatically reset to `0` and admins are notified so changes can be reviewed before agencies see them again.
>
> **Status vs. Stage Isolation:** `status` (`Available`, `Pending`, `Selected`, `Hold`) is a global field on `candidates`, while `selected_at` and `stage` (`Doc Process` → `Doc Received` → `Visa Issued` → `Candidates Arrived`) are tracked per-agency in `assignments`.

### 3. Document Upload, Privacy & Agency Sharing Flow

```mermaid
flowchart LR
    User["Candidate or Admin"] --> Form["Select Category + Files (Max 10 files)"]
    Form --> CheckExt{"Allowed Extension?\npdf, doc, docx, jpg, jpeg,\npng, mp4, mov, webm"}
    CheckExt -- "No" --> RejectAll["Abort Batch — Zero Files Saved"]
    CheckExt -- "Yes" --> Stream["Stream to data/private_files/<uuid>.ext"]
    Stream --> CheckSize{"File <= 50 MB &\nBatch <= 200 MB &\nNon-empty?"}
    CheckSize -- "No" --> Rollback["Rollback SQLite & Unlink Temp Files"]
    CheckSize -- "Yes" --> DB["Insert into documents (agency_access = 0 or 1)"]
    DB --> Notify["Log Activity & Notify Admin (+ Assigned Agencies if Shared)"]

    Agency["Approved Assigned Agency"] --> ViewCheck{"agency_access == 1\nand Assigned?"}
    ViewCheck -- "Yes" --> Serve["Preview / Stream / Download (/file/docid)"]
    ViewCheck -- "No" --> Deny["404 Not Found"]
```

### 4. Database Entity-Relationship Diagram

```mermaid
erDiagram
    users ||--o| agencies : "owns (role=agency)"
    users ||--o| candidates : "owns (role=candidate)"
    users ||--o{ notifications : "receives"
    users ||--o{ messages : "sends / receives"
    users ||--o{ documents : "uploads"

    candidates ||--o{ assignments : "assigned via"
    agencies ||--o{ assignments : "manages"
    candidates ||--o{ documents : "has"
    candidates ||--o{ activities : "audit trail"
    agencies ||--o{ activities : "scoped events"
    candidates ||--o{ interviews : "interviewed in"
    agencies ||--o{ interviews : "conducts"

    users {
        int id PK
        text email UK
        text password
        text role
        text name
        text phone
        int active
    }
    agencies {
        int id PK
        int user_id FK
        text company
        text country
        int approved
    }
    candidates {
        int id PK
        int user_id FK
        text code UK
        text name
        text position
        text nationality
        text status
        int approved
    }
    assignments {
        int id PK
        int candidate_id FK
        int agency_id FK
        text selected_at
        text stage
    }
    documents {
        int id PK
        int candidate_id FK
        int uploader_id FK
        text name
        text stored
        text category
        int agency_access
    }
```

---

## Quick Start

### Option A: Windows (Bundled Runtime — Offline Ready)

1. Extract the project folder to a writable directory.
2. Double-click **`Start recruitment platform.cmd`** (runs `runtime\python.exe app.py`).
3. Open **http://127.0.0.1:8765** in your browser.
4. Keep the terminal window open while using the application; press `Ctrl+C` to stop.

### Option B: macOS / Linux

Create a virtual environment and install dependencies from `requirements.txt`:

```bash
python3 -m venv .venv
.venv/bin/pip install -r requirements.txt
.venv/bin/python app.py
```

Or run directly using the pure-Python packages already bundled in `runtime/Lib/site-packages`:

```bash
PYTHONPATH=runtime/Lib/site-packages python3 app.py
```

Then open **http://127.0.0.1:8765** in your browser. On first launch, `app.py` automatically initializes `data/secret.key`, `data/recruitment.sqlite3`, `data/private_files/`, and demo seed records.

---

## Demo Accounts

| Role | Portal URL | Email | Password |
| :--- | :--- | :--- | :--- |
| **Admin** | `/login/admin` | `admin@demo.local` | `Admin@12345` |
| **Agency 1** *(Summit Overseas)* | `/login/agency` | `agency@demo.local` | `Agency@12345` |
| **Agency 2** *(Harbor Talent)* | `/login/agency` | `agency2@demo.local` | `Agency@12345` |
| **Candidate** *(Amara Silva)* | `/login/candidate` | `candidate@demo.local` | `Candidate@12345` |

---

## Routes & Feature Reference

| Area | Route(s) | Roles Allowed | Purpose |
| :--- | :--- | :--- | :--- |
| **Public Site** | `GET /`, `POST /contact` | Public | Landing page, services, sectors, 3-step guide, local enquiry submission. |
| **Authentication** | `GET/POST /login/<kind>`, `GET/POST /register/<kind>`, `POST /logout` | Public | Separate login/registration flows (`admin`, `agency`, `candidate`) with password hashing & CSRF protection. |
| **Dashboard** | `GET /dashboard` | Admin, Agency, Candidate | Admin KPI overview; redirects Candidates to their profile and Agencies to `/candidates`. |
| **Directory & Export** | `GET /candidates`, `GET /export` | Admin, Agency | Multi-criteria search/filter, agency **My Selection** tab, and sanitized `.xlsx` export. |
| **Candidate Profile** | `GET/POST /candidate/<cid>`, `GET /candidate/new`, `GET /candidate/<cid>/cv` | Admin, Candidate, Agency | View/edit details, duplicate email/phone/passport enforcement, printable CV view. |
| **Pipeline Controls** | `POST /candidate/<cid>/approve`, `assign`, `status`, `stage`, `interview` | Admin / Agency | Approval gate, agency assignment, global status updates, 4-step visa stages, interview logging. |
| **Files & Media** | `POST /candidate/<cid>/upload`, `GET /file/<docid>`, `POST /file/<docid>/delete`, `GET /documents` | Role-scoped | Secure local storage, video preview (`mp4`/`webm`/`mov`), download, deletion, admin library search. |
| **Operations** | `GET /activity`, `GET /agencies`, `POST /agency/<aid>/approve`, `GET /enquiries` | Admin / Agency | Chronological activity & interview log, agency approval management, contact enquiries. |
| **Communications** | `GET/POST /messages`, `GET/POST /notifications`, `GET/POST /password` | Authenticated | Direct messaging with admin, notification inbox, password change (min 10 chars). |

---

## Project Structure

```text
Recruitment-Platform/
├── app.py                          # Main Flask application, SQLite schema, security middleware & Waitress server
├── VERSION                         # Current semantic version (e.g. 1.2.0)
├── CHANGELOG.md                    # Release history and versioned change log
├── AGENTS.md                       # Persistent project workflow rules (including GitHub versioning)
├── Dockerfile                      # Production container image (non-root user + /healthz healthcheck)
├── DEPLOYMENT.md                   # Production deployment & Nginx/HTTPS/Docker hardening guide
├── .env.example                    # Environment configuration template for production deployments
├── requirements.txt                # Python dependencies for macOS/Linux/venv setups
├── Start recruitment platform.cmd  # Windows one-click launcher using bundled runtime/
├── README.md                       # Project documentation, cover banner, icons & Mermaid flowcharts
├── README.txt                      # Original plain-text release & deployment notes
├── docs/
│   └── assets/
│       └── cover-banner.jpg        # Project cover banner for GitHub / README
├── static/
│   ├── angelos-logo.png            # Official Angelos Group logo
│   ├── app.js                      # Delete confirmation & video playback error handling
│   ├── branding.css                # Logo framing, honeypot & testing notice banner styles
│   ├── cv.css                      # Print-friendly CV layout styles
│   ├── style.css                   # Core design system & responsive workspace styles
│   ├── uploads.css                 # Multi-category upload grid & HTML5 video player styles
│   └── icons/                      # App icon, favicon, and custom SVG module icons
│       ├── angelos-app-icon.png
│       ├── favicon-64.png
│       └── *.svg
├── templates/                      # Jinja2 HTML templates (public site, portals, profile, CV, chat)
├── runtime/                        # Bundled 64-bit Windows Python 3.12 runtime & pure-Python packages
└── data/                           # (Gitignored) Runtime SQLite DB, secret.key & private_files/
```

---

## Security & Production Readiness

### Built-in Controls
- **Production Mode (`APP_ENV=production`):** Disables demo seed accounts, hides the local testing banner, enforces a `>= 32`-char `SECRET_KEY` env var, bootstraps admin strictly from `ADMIN_EMAIL` / `ADMIN_PASSWORD`, and prevents stack-trace leaks on errors.
- **CSRF & Same-Origin Protection:** Every `POST` request validates a per-session `_csrf` token via `secrets.compare_digest`, and `back()` verifies exact `urlsplit` host matching.
- **Rate Limiting & Bot Guard:** SQLite-backed sliding-window limits on `/login/<kind>`, `/register/<kind>`, and `/contact` (plus a CSS honeypot field).
- **Security Headers & Cookies:** Sets `X-Content-Type-Options: nosniff`, `X-Frame-Options: DENY`, `Referrer-Policy: same-origin`, `Permissions-Policy`, `Cross-Origin-Opener-Policy`, `Cache-Control: no-store`, strict `Content-Security-Policy`, and `Strict-Transport-Security` + `__Host-` `Secure`/`HttpOnly`/`SameSite=Lax` cookies over HTTPS.
- **Password & Session Hygiene:** PBKDF2/scrypt hashing, complexity policy (10–128 chars with 3 character classes or 14+ char passphrase), and `token_version` session invalidation on password change.
- **Upload & Export Safety:** `secure_filename`, extension + **magic-byte signature** verification (`PDF`, `PNG`, `JPEG`, `DOC`, `DOCX`, `MP4`/`MOV`, `WEBM`), atomic batch rollback, UUID storage outside webroot, forced attachment download for `.doc`/`.docx`, and Excel formula-injection escaping.
- **Reverse Proxy & Healthcheck:** `ProxyFix` support (`TRUST_PROXY=1`) and `GET /healthz` database readiness endpoint.

### Deploying to a Live Website
See **[DEPLOYMENT.md](DEPLOYMENT.md)** and **[.env.example](.env.example)** for Docker, Nginx + Certbot HTTPS, Render/Railway/Fly.io setup, backup procedures, and privacy/antivirus recommendations before storing real personal records.
