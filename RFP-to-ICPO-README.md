# RFP-to-ICPO — Integrated into OpenWebUI

This is a fork of [OpenWebUI](https://github.com/open-webui/open-webui) with the **ICPO (Intercompany Purchase Order)** application integrated as a new sidebar tab.

## What is ICPO?

A Salas O'Brien internal tool for multi-discipline proposal collaboration and ICPO management. Features:

- **Proposal Dashboard** — Track proposals across all statuses (draft, sent, awarded, lost)
- **Discipline Management** — Invite offices to contribute, manage scope paragraphs, fees, exclusions
- **ICPO Workflow** — Generate, review, sign/reject ICPOs for sub-office disciplines
- **Notifications** — In-app notifications for status changes, ICPO issuance, signatures
- **Admin** — Manage offices, clients, and the scope paragraph library
- **DOCX Export** — Generate formatted proposals from templates

## Architecture

```
┌─────────────────────────────────────────┐
│          OpenWebUI Frontend             │
│        (SvelteKit + Tailwind)           │
│                                         │
│  ┌─────────┐  ┌──────────────────────┐  │
│  │  Chat   │  │   RFP-to-ICPO Tab    │  │
│  │  Notes  │  │   (14 Svelte         │  │
│  │  etc.   │  │    components)        │  │
│  └────┬────┘  └──────────┬───────────┘  │
│       │                  │              │
└───────┼──────────────────┼──────────────┘
        │                  │
        ▼                  ▼
  OpenWebUI API      ICPO FastAPI Backend
  (port 8080)        (port 8099)
```

## Quick Start

### Prerequisites
- Node.js 22+
- Python 3.10+
- npm 10+

### 1. ICPO Backend

```bash
cd icpo-backend
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
uvicorn app.main:app --host 0.0.0.0 --port 8099 --reload
```

### 2. OpenWebUI Frontend (Dev)

```bash
npm install
npm run dev
```

The frontend runs on port 5173 with a vite proxy that forwards `/icpo-api/*` to `http://localhost:8099`.

### 3. Access

- OpenWebUI: http://localhost:5173
- Click "RFP-to-ICPO" in the sidebar
- Login with your ICPO credentials

## Project Structure

### Frontend (Svelte components)

```
src/lib/
├── apis/icpo/index.ts          # API client for ICPO backend
├── components/icpo/
│   ├── IcpoApp.svelte          # Main app shell with internal navigation
│   ├── IcpoLogin.svelte        # Login form
│   ├── IcpoDashboard.svelte    # Dashboard with stats
│   ├── IcpoProposalList.svelte # Proposal table with filters
│   ├── IcpoProposalNew.svelte  # Create proposal form
│   ├── IcpoProposalDetail.svelte # Proposal detail with tabs
│   ├── IcpoDisciplineEdit.svelte # Discipline section editor
│   ├── IcpoIcpoList.svelte     # ICPO list for a proposal
│   ├── IcpoIcpoReview.svelte   # ICPO review/sign/reject
│   ├── IcpoNotifications.svelte # Notifications list
│   ├── IcpoAdminOffices.svelte  # Admin: office management
│   ├── IcpoAdminClients.svelte  # Admin: client management
│   └── IcpoAdminScopeLibrary.svelte # Admin: scope paragraphs
└── routes/(app)/icpo/+page.svelte  # SvelteKit route
```

### Backend (FastAPI)

```
icpo-backend/app/
├── main.py              # FastAPI app setup
├── config.py            # Settings
├── database.py          # SQLAlchemy engine
├── models/              # SQLAlchemy models
│   ├── user.py          # User with roles
│   ├── office.py        # Office/business unit
│   ├── proposal.py      # Proposal
│   ├── discipline.py    # DisciplineSection + scope join
│   ├── scope.py         # ScopeParagraph library
│   ├── icpo.py          # ICPO
│   ├── notification.py  # Notification
│   ├── audit.py         # AuditLog
│   ├── client.py        # Client
│   └── proposal_scope.py # ProposalScopeLine
├── routers/
│   ├── api.py           # JSON API (used by Svelte frontend)
│   ├── auth.py          # HTML auth routes
│   ├── proposals.py     # HTML proposal routes
│   ├── disciplines.py   # HTML discipline routes
│   ├── icpo.py          # HTML ICPO routes
│   ├── notifications.py # HTML notification routes
│   ├── admin.py         # HTML admin routes
│   └── scope_library.py # HTML scope library routes
├── services/
│   ├── auth.py          # Password hashing/verification
│   ├── notifications.py # Notification CRUD
│   └── docx_export.py   # DOCX generation
└── templates/           # Jinja2 templates (legacy HTML frontend)
```

### Sidebar Integration

The OpenWebUI sidebar (`src/lib/components/layout/Sidebar.svelte`) has been modified to include:
- A document icon in compact mode (icon-only sidebar)
- "RFP-to-ICPO" text link in expanded mode
- Both link to `/icpo`

### Vite Proxy

`vite.config.ts` includes a proxy rule:
```
/icpo-api/* → http://localhost:8099/*
```

## Data Model

- **Proposal** → has many DisciplineSections, ICPOs, AuditLogs, Notifications
- **DisciplineSection** → belongs to Proposal + Office, has ScopeParagraphs, fee data, exclusions
- **ScopeParagraph** → library of reusable scope text by discipline
- **ICPO** → generated from submitted discipline sections for sub-offices
- **User** → roles: lead_pm, contributor, marketing, accounting, admin
- **Office** → business units with contact info

## Build

```bash
export NODE_OPTIONS="--max-old-space-size=4096"
npm run build
```

Build output goes to `build/` directory.

## Notes

- ICPO auth is separate from OpenWebUI auth (different user databases)
- The ICPO app uses its own session cookies
- CORS is configured on the ICPO backend to allow cross-origin requests
- SQLite database at `icpo-backend/data/icpo.db`
