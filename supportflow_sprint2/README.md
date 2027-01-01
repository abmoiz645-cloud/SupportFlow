# SupportFlow — Sprint 2: Core Features

A customer support ticket management application. Sprint 2 connects the actual
HTML/CSS/JavaScript interface to a Python HTTP backend and a relational SQLite
database. The system is intentionally local/classroom-only. AI classification,
sentiment prediction and generated replies are reserved for Sprint 3; the legacy
AI sources are retained but not called or served by Sprint 2.

[Figma design](https://www.figma.com/design/thLFI1OPiOtkv3zXY2UZqn/SupportFlow)

## Run the app

### Windows (recommended)
1. Install Python 3.10 or newer. Check **Add Python to PATH** during installation.
2. Extract the ZIP or open the `supportflow_sprint2` folder of the repository.
3. Double-click `START_WINDOWS.bat`. Keep the terminal window open.
4. Open **http://127.0.0.1:8000** in Chrome or Edge. The first launch takes a few
   seconds to create the database and hash demo passwords.

Alternatively, run this inside the folder:

```sh
python server.py
```

On macOS/Linux, use `python3 server.py`. No pip packages, paid API, Node.js,
Supabase account or internet connection are needed to run the application.
The browser must open the local server URL, not the HTML file directly.

### Demo accounts

All accounts below use the fictional password **Support123!**. The login
screen also has three one-click demo role buttons.

| Role | Email |
|---|---|
| Administrator | admin@supportflow.demo |
| Agent (Sara) | agent@supportflow.demo |
| Agent (Omar) | omar@supportflow.demo |
| Customer (Jamie) | customer@supportflow.demo |
| Customer (Riley) | riley@supportflow.demo |

**For demonstration only.** The server binds to localhost. Do not expose it
publicly or use real customer data with shared demo credentials.

## Database and relationships

SQLite creates `supportflow_sprint2.db` on the first launch. This is a new
database so Sprint 1's existing `supportflow.db`, if present, is not overwritten.
The demo dataset is seeded only on an empty database; normal restarts preserve
changes. Older Sprint 1 records are not automatically migrated.

| Table | Initial rows | Relationship |
|---|---:|---|
| users | 15 | Users own tickets, write messages, receive/create assignments |
| categories | 10 | Each ticket belongs to one category |
| tickets | 20 | Foreign keys to users and categories |
| messages | 38 | Foreign keys to tickets and authors |
| assignments | 16 | One assignment per ticket, references agent and administrator |
| sessions | 0 until login | References users; contains only hashed tokens and expiry |

```mermaid
erDiagram
  USERS ||--o{ TICKETS : owns
  CATEGORIES ||--o{ TICKETS : classifies
  USERS ||--o{ MESSAGES : authors
  TICKETS ||--o{ MESSAGES : contains
  TICKETS ||--o| ASSIGNMENTS : has
  USERS ||--o{ ASSIGNMENTS : receives
  USERS ||--o{ ASSIGNMENTS : creates
  USERS ||--o{ SESSIONS : authenticates
```

Deleting a ticket cascades to its replies and assignment, preventing orphan records.
Sessions expire after 24 hours and logout deletes the session from the database.
Passwords use individually salted PBKDF2-HMAC-SHA256 (600,000 iterations).
The seed records are fictional support requests, not hardcoded dashboard values.

## Three core CRUD features

| Feature | Create | Read | Update | Delete |
|---|---|---|---|---|
| Ticket management | Customer/admin | Own / assigned / all | Customer own details; agent assigned status/priority; admin all | Customer own or admin |
| Ticket replies | Ticket participants | On accessible tickets; internal notes hidden from customer | Author only | Author or admin |
| Ticket assignments | Admin | Admin all; agent own | Admin reassigns/edits notes | Admin unassigns |

The backend independently enforces access for every private endpoint and object.
Customers cannot use another customer's ticket ID to read, modify or delete it.
Agents cannot access unassigned tickets or tickets assigned to another agent.
An administrator assigns jobs; a former agent loses API access on reassignment.
Role cannot be changed by a customer during registration/profile editing.

Other Sprint 2 functionality:
- View/edit profile (name and email), registration, sign in and sign out;
  session survives page refresh and server restarts until expiration or logout.
- Search by ticket reference, title, description, customer name or category;
  four filters (status, priority, category, assignment) may be combined.
- Dashboard totals, status distribution, categories, high-priority count and
  performance metrics derive from the role-filtered database records.
- Required fields and data type/length validation on backend and frontend.
- Nonblocking loading states, success/error feedback, and explicit confirmation
  for deleting tickets, replies, or assignments.
- Existing OS race-condition demonstration uses two real threads; DB writes are
  mutex-protected and the administrator can view recent threaded mutations.

## Project structure

```text
supportflow_sprint2/
  server.py             HTTP routing, static assets and OS monitor
  db.py                 SQLite schema, foreign keys, demo seed
  auth.py               Login, sessions, profiles and roles
  common.py             Validation and data access scoping
  tickets.py            Feature 1: ticket CRUD, filters and dashboard
  replies.py            Feature 2: reply CRUD and privacy
  assignments.py        Feature 3: assignment CRUD
  web/
    index.html          App shell
    style.css           Responsive interface
    app.js              Frontend UI, CRUD and API client
  tests/
    smoke_test.py       Real HTTP/SQLite integration tests
    frontend_contract.cjs JavaScript/HTTP integration with minimal DOM harness
    browser_test.py     Optional full Chromium UI test
  ai.py                 Dormant Sprint 3 source
  web/model.json        Dormant Sprint 3 model data
```

## Testing

```sh
python tests/smoke_test.py
```

This test suite starts a separate server and temporary database and checks
relational integrity, auth and role restrictions, all CRUD operations,
validation, filters, dashboard consistency, persistence, and concurrency.

Optional JavaScript contract test (Node.js 18+):

```sh
node tests/frontend_contract.cjs
```

Optional browser UI test (requires Playwright and a working Chromium executable):
```sh
python -m pip install playwright
python -m playwright install chromium
python tests/browser_test.py
```
Set `CHROMIUM_PATH` to a working Chromium/Chrome executable if needed.
The test uses a temporary database, not the user's data.

## GitHub feature ownership and pull requests

Repository: https://github.com/abmoiz645-cloud/SupportFlow

| Branch | Feature | Owner |
|---|---|---|
| feature/ticket-management | Ticket CRUD, search, dashboard | Hasan Ali |
| feature/ticket-replies | Reply CRUD, internal note privacy | Abdul Moiz |
| feature/ticket-assignment | Assignment CRUD and access control | Ayesha |

Feature ownership is assigned as above by the team. The implementation and proposed feature changes were prepared with assistant help. The listed members must independently review, test, and record their own genuine contributions. The initial feature branches and pull requests are prepared with assistant help on behalf of the repository owner. The owners listed above are assigned responsibilities, not claims of individual authorship. Each member should contribute and document their own changes and review under their own GitHub account.

## Demonstration for Sprint 2

1. Log in as Customer. Edit profile; refresh and show the session persisted.
2. Make a new ticket, search and filter it, edit it, add and edit a reply.
3. Log in as Admin. Verify total tickets changed; assign the ticket to Sara.
4. Log in as Sara (Agent) and update status/reply. Verify unrelated tickets
   are not shown. Log in as Admin and reassign to Omar.
5. Verify Sara can no longer access that ticket and Omar can.
6. Delete the assignment, then the ticket after confirmation. Show real dashboard
   number changes. Sign out and refresh to show private pages stay protected.
7. Run the integration tests and show actual merged feature PRs and contributors.

## Development limitations

The demo is not a production deployment: it has shared fixture passwords,
HTTP localhost only, and lacks production rate limiting, email verification
and password recovery. API/SQLite checks and a JavaScript-to-HTTP contract
test were executed successfully. A full Chromium UI suite is provided but
requires a working browser binary; the test environment's Chromium launcher
did not have its browser executable installed.
