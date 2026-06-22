# CC-Tickets user manual

End-user guide for the CC-Tickets helpdesk (Frappe Helpdesk + CC Organization tenancy). This document explains **what to click**, **who can do what**, and **how the pieces fit together**.

For technical architecture see [architecture.md](./architecture.md). For org/permission rules see [cc-organization-tenancy.md](./cc-organization-tenancy.md).

---

## 1. Is it deployed locally?

**Yes — if you started Docker from this repo**, the app is available at:

| Item | Value |
|------|--------|
| **URL** | [http://helpdesk.localhost:8000/helpdesk](http://helpdesk.localhost:8000/helpdesk) |
| **Default admin** | `Administrator` / `admin` |
| **Docker command** | From `docker/`: `docker compose up -d` (first run can take 10–15 minutes) |

After code changes, sync source and rebuild inside the container:

```bash
# From repo root — sync code into docker-frappe-1
docker exec docker-frappe-1 bash -c "
  cd /mnt/cc-tickets-src &&
  tar --exclude=.git --exclude=node_modules --exclude=desk/node_modules -cf - . |
  (cd /home/frappe/frappe-bench/apps/helpdesk && tar xf -)
"

# Migrate + build + clear cache
docker exec docker-frappe-1 bash -c "
  cd /home/frappe/frappe-bench &&
  ./env/bin/pip install -q -e apps/helpdesk &&
  bench --site helpdesk.localhost migrate &&
  cd apps/helpdesk/desk && yarn build &&
  cd /home/frappe/frappe-bench &&
  bench build --app helpdesk &&
  bench --site helpdesk.localhost clear-cache
"
```

Hard-refresh the browser (`Ctrl+Shift+R`) after rebuild.

**Verify deploy** (optional):

```bash
docker exec docker-frappe-1 bash -c "
  cd /home/frappe/frappe-bench &&
  bench --site helpdesk.localhost execute helpdesk.setup.verify_local_deploy.execute
"
```

Add `127.0.0.1 helpdesk.localhost` to your hosts file if the URL does not resolve.

**Optional demo data** (Fire Control services limited organisation + sample users):

```bash
docker exec docker-frappe-1 bash -c "cd /home/frappe/frappe-bench && bench --site helpdesk.localhost migrate && bench --site helpdesk.localhost execute helpdesk.setup.seed_firecontrol_demo.execute"
```

---

## 2. Concepts you must understand first

CC-Tickets is **not** a simple “one company, one inbox” helpdesk. Access is based on **organisations**, **projects**, and **membership**.

| Term | What it means |
|------|----------------|
| **Organisation (CC Organization)** | A tenant workspace — e.g. Fire Control services limited, CortexCraft. Tickets and contacts belong to an organisation. |
| **Project (CC Project)** | A sub-scope inside an organisation — e.g. `FireControl-General`. Users must be on a **project** to **create tickets**. |
| **Member** | A user linked to an organisation/project with role **Agent**, **Customer**, or **Developer / Technician**. |
| **Agent desk** | Internal UI at `/helpdesk` — for support staff. |
| **Customer portal** | External UI at `/helpdesk/my-tickets` — for customers who raise their own tickets. |
| **Team (HD Team)** | Classic Helpdesk “agent group” for assignment and optional ticket restrictions — **not** the same as CC Project. |

**Important:** Adding someone to an organisation roster alone is **not enough**. They must be an **active CC Project Member** to create tickets.

---

## 3. User roles — who sees what

| Role | How you log in | Typical use |
|------|----------------|-------------|
| **Frappe Administrator** | `Administrator` | Full system access. Sidebar **Organisations**, can create orgs, enter any workspace, configure all settings. Ticket **lists** for Administrator are scoped to the **CortexCraft** admin org unless you switch workspace for member management. |
| **HD Platform Admin** | e.g. `platform@firecontrol.com` | Manages a tenant org. Must **Enter workspace** on an organisation before tickets/notifications appear for that org. No global **Organisations** sidebar (unless also Administrator). |
| **Agent** | e.g. `agent@firecontrol.com` | Works tickets for organisations/projects they belong to. No org admin UI. |
| **Agent Manager** | Agent + **Agent Manager** role | Same as agent plus manager settings (invite agents, SLA, statuses, email notifications, etc.). |
| **Customer** | e.g. `customer@firecontrol.com` | Portal only: **My Tickets**, create tickets for their parent organisation. |
| **Developer / Technician** | e.g. `dev@firecontrol.com` | Same as Customer — portal tickets and knowledge base only; no agent desk. |

Demo passwords (after seed script): **`admin`** for all demo users.

---

## 4. First login checklist (Administrator)

Do these once on a fresh site:

1. Open [http://helpdesk.localhost:8000/helpdesk](http://helpdesk.localhost:8000/helpdesk) and log in as **Administrator**.
2. Sidebar → **Organisations** → **Enter workspace** on your tenant (e.g. Fire Control services limited or CortexCraft).  
   Without a workspace, ticket lists and notifications may look empty.
3. Banner at top → **Members** → create at least one **Agent** on a **Project** (see §6).
4. **Configure outbound email** — one shared support mailbox (see §9.3). Required before customers or agents receive ticket emails.
5. Open **Settings** (`Ctrl+,` or profile menu) → **Email Notifications** → enable templates (§9.2).
6. Open **Settings** → review **General** (ensure **Skip email workflow** is **off**), **SLA Policies**, **Ticket statuses**.
7. Sidebar → **Tickets** → **Create** → raise a test ticket (see §7).
8. Open the ticket → assign an agent → reply (see §8). Confirm in-app bell + email (if SMTP configured).

---

## 5. Navigation — agent desk

### Sidebar (left)

| Menu | Purpose |
|------|---------|
| **Home** | Dashboard with charts and pending tickets. |
| **Dashboard** | Analytics widgets (org-scoped). |
| **Tickets** | All ticket views — list, kanban, filters. **Create** button top-right. |
| **Organisations** | **Administrator only** — switch workspace or create orgs. |
| **Knowledge Base** | Internal articles for agents. |
| **Contacts** | People in the **active organisation**. |
| **Call Logs** | Telephony history (if telephony configured). |

### Top / profile area

| Control | Purpose |
|---------|---------|
| **Bell icon** | In-app notifications (new tickets, assignments, mentions). |
| **Search / command palette** | Quick navigation (`Ctrl+K` style). |
| **Profile menu → Settings** | All configuration (§10). |
| **Organisation banner** | **Administrator / platform admin** — shows active workspace; links to **Organisations** and **Members**. |

### Customer portal sidebar

| Menu | Purpose |
|------|---------|
| **Tickets** | Customer’s own tickets. |
| **Knowledge Base** | Public articles. |

---

## 6. Organisations and members

### 6.1 Create an organisation (Administrator)

1. Sidebar → **Organisations**.
2. **New organisation** → enter **Name** and **Slug** → **Create**.
3. Click **Enter workspace** on the new card.

Each new org typically needs at least one **CC Project** (created during migration/patches or via backend). Demo seed creates **Fire Control services limited** with project **FireControl-General**.

### 6.2 Add a member (Customer or Agent)

**Who can add members:** Administrator, Agent Manager, Platform Admin (when in a workspace).

**Where to go (two equivalent paths):**

1. Organisation banner → **Members**, or  
2. **Settings → Organisation members** (`Ctrl+,` → App Settings)

Do **not** use **Settings → Invite Agents** for customers — that screen only sends email invites for Helpdesk **Agent / Manager / Admin** roles.

1. Ensure you are **in the correct organisation workspace** (banner shows organisation name).  
   Frappe Administrator: sidebar → **Organisations** → **Enter workspace** first.
2. Open **Members** (banner) or **Settings → Organisation members**.
3. Fill in:
   - **Email** (required)
   - **First name**
   - **Role:** `Customer`, `Developer / Technician` (portal), or `Agent` (desk user)
   - **Project** (required for ticket creation — pick the project they should use)
   - **Password** (demo default: `admin`)
4. Click **Create user**.

The system creates:

- A **User** account (`Website User` for Customer and Developer, `System User` for Agent)
- **CC Organization Member** row
- **CC Project Member** row (when project selected)
- A **Contact** for that organisation

**Agents** land on the agent desk after login. **Customers** and **Developers / Technicians** land on `/helpdesk/my-tickets`.

### 6.3 Invite agents (email invite — Helpdesk roles only)

**Settings → Invite Agents** sends invitation emails for Helpdesk roles (**Agent**, **Agent Manager**, **System Manager**). This does **not** create portal customers.

| Method | Roles | Best for |
|--------|-------|----------|
| **Organisation members** / **Members** banner | Customer, Developer / Technician, Agent | CC org/project users with password; portal users on my-tickets |
| **Invite Agents** | Agent, Manager, Admin | Email invite for Helpdesk desk roles |

For CC tenancy, invited agents still need **project membership** (via **Members** or **Organisation members**) so they can **create tickets** in the correct org.

---

## 7. How to raise (create) a ticket

### 7.1 As an agent

**Prerequisite:** You must be an active member of at least one **project**.

1. Sidebar → **Tickets**.
2. Click **Create** (top-right).
3. Fill in:
   - **Subject** (required)
   - **Priority** (required — default is usually Medium)
   - **Project** (required — only projects you belong to appear)
   - **Organization** — only shown for **Administrator** / **Platform Admin** when multiple orgs are available
   - **Description** **or** at least one **attachment** (required)
   - Any extra fields from the ticket template (if configured)
4. Click **Submit**.

You are taken to the new ticket page. Other agents in the same **project** receive an in-app **New Ticket** notification.

**If Create is disabled or you see “cannot create ticket”:** you are not on any project — ask an admin to add you via **Members**.

### 7.2 As a customer (portal)

1. Log in at `/helpdesk/my-tickets`.
2. **Create** new ticket.
3. **Organization** is read-only (your parent org).
4. Choose **Project** from allowed list, then subject, priority, description.

### 7.3 What happens on create

- Status defaults to **Open** (configurable in Settings → General).
- SLA deadlines (`response_by`, etc.) are set if an **SLA Policy** matches.
- Notifications go to project agents and assignees (§9) — in-app bell immediately; email when SMTP is configured (§9.3).

---

## 8. How to address (work on) a ticket

Open a ticket from **Tickets** list or a notification click.

### 8.1 Ticket layout

| Area | Purpose |
|------|---------|
| **Header** | Subject, status, quick actions. |
| **Center — Activity** | Tabs: All / Emails / Comments / Calls / Feedback. Reply box at bottom. |
| **Right sidebar** | Assignees, contact, type, priority, team, custom fields, similar tickets. |

### 8.2 Assign the ticket

1. Right sidebar → **Assign** (or assignment control).
2. Pick an agent in the ticket’s organisation.  
   Platform/global admins may also see **CortexCraft** administration agents.
3. Assignee gets an **Assignment** notification.

**Assignment rules** (Settings → Assignment Rules) can auto-assign on create.

### 8.3 Reply to the customer (first response = “addressed”)

1. Scroll to **Communication area** at the bottom.
2. Choose **Reply** (email) or **Comment** (internal note — not emailed to customer).
3. Write message → send.

**First agent email reply** sets `first_responded_on` — this counts as **addressed** for SLA and stops SLA escalation warnings.

Optional: **Settings → General → Auto update status** can change status automatically when an agent replies (e.g. to “Replied”).

### 8.4 Change status

- Header status dropdown, or  
- Right sidebar **Status**, or  
- **Kanban** board — drag ticket column.

Status categories matter for SLA:

| Category | SLA behaviour |
|----------|----------------|
| **Open** | SLA clock running |
| **Paused** | SLA paused |
| **Resolved** | SLA stopped; ticket effectively closed |

Configure statuses in **Settings → Ticket statuses** (§11.2).

### 8.5 Resolve / close

1. Set status to a **Resolved** category status (e.g. **Resolved**, **Closed**).
2. Customer may receive **Share feedback** email (if enabled in email notification settings).

### 8.6 Route to Administration (admins only)

Platform / global admins can move a ticket to the **CortexCraft** administration organisation via **Route to Administration** on the ticket (for internal escalation between tenant and operator).

The ticket **stays in your organisation’s ticket list** so you can track status, assignees, and progress while Administration works on it. Use **Return to {organisation}** when you want the ticket back in your org to re-assign to your own agents or developers.

---

## 9. Notifications

### 9.1 In-app notifications (bell icon)

Shows **HD Notification** records for the logged-in user, filtered by **active organisation**.

| Type | When |
|------|------|
| **New Ticket** | Ticket created in your project/org scope |
| **Assignment** | You were assigned (manual or rule) |
| **Mention / comment** | Activity on tickets you follow |

Click a notification to open the ticket. Unread count appears on the bell.

**Tip:** If notifications are empty, confirm you **entered the correct organisation workspace** (Administrator / platform admin).

Agents can also receive **email** for new tickets and assignments (see §9.2). Email uses each agent’s **User** email address; no per-agent mailbox setup is required.

### 9.2 Email notifications (templates)

**Settings → Email Notifications** (Agent Manager / Administrator).

| Template | Sent when | Default |
|----------|-----------|---------|
| **Acknowledgement** | Customer creates a ticket (portal or email channel) | Off — turn on after SMTP is configured |
| **New ticket** | New ticket created — to **project agents** (assignees get **Assignment** instead) | On |
| **Assignment** | Agent is assigned to a ticket (manual or assignment rule) | On |
| **Ticket update** | Status, priority, organisation, or project changes — to everyone following the ticket | Off — enable after SMTP |
| **Reply from contact** | Customer or portal user replies — to everyone following the ticket | On |
| **Reply from agent** | Agent replies — to **ticket recipients** (customer) | On |
| **Share feedback** | After ticket closed/resolved — asks customer for feedback | Off |

Each template can be edited (HTML body, enable/disable). Template variables include `{{ doc.name }}`, `{{ doc.subject }}`, `{{ doc.raised_by }}`, `{{ ticket_url }}`, etc.

**Who receives agent emails:** Each agent’s **User → Email** field (e.g. `jagan.pon@cortexcraft.ai`). Agents do **not** need their own Email Account or Gmail linked — only the shared outgoing mailbox (§9.3).

**Who does not need a valid email:** The Frappe **Administrator** user may have a placeholder address (`admin@example.com`). That user is skipped for agent notifications when they create tickets; other project agents still receive email.

**Prerequisites (all must be true):**

| Setting | Where | Required value |
|---------|--------|----------------|
| **Skip email workflow** | Settings → General | **Off** (unchecked) |
| **Default outgoing Email Account** | Settings → Email Accounts | Configured with valid SMTP (§9.3) |
| **mute_emails** | Site config (server) | `0` (emails not muted) |

**Note:** In-app notifications (bell) and email notifications are separate. Enabling email templates does not disable in-app alerts.

**Enable all ticket email templates quickly** (after SMTP works):

```bash
bench --site <site-name> execute helpdesk.setup.enable_email_notifications.execute
```

This turns on Acknowledgement, New ticket, Assignment, and Ticket update templates and disables skip email workflow.

### 9.3 Outbound email — architecture and setup

CC-Tickets uses **one shared outgoing mailbox** for the whole site (e.g. `support@cortexcraft.ai` or `jagan.pon@cortexcraft.ai`). Individual agents and customers are **recipients only** — they never connect personal Gmail in the desk UI.

```
┌─────────────────────┐     SMTP (one Email Account)     ┌──────────────────┐
│  Support mailbox    │ ───────────────────────────────► │  Recipients      │
│  (default outgoing) │                                  │  • Customer      │
└─────────────────────┘                                  │  • Agent User    │
                                                         │    email fields  │
                                                         └──────────────────┘
```

#### Step 1 — Create the Email Account

**Settings → Email Accounts → Add** (Agent Manager / Administrator).

| Field | Gmail / Google Workspace |
|-------|--------------------------|
| **Service** | Gmail (not Custom unless you know IMAP/SMTP hostnames) |
| **Email ID** | e.g. `support@cortexcraft.ai` |
| **Enable outgoing** | Yes |
| **Default outgoing** | Yes |
| **Use IMAP** | Yes (required — do not use POP3 against `imap.gmail.com`) |
| **Password** | **Google App Password** (16 characters) — not your normal Gmail password |

**Option A — set password now:** Paste the App Password and save.

**Option B — set password later:** Enable **Set app password later** (`awaiting_password`). Save the account, then return and add the App Password when ready. **No outbound mail sends while `awaiting_password` is on.**

For Google Workspace / Gmail App Passwords: Google Account → Security → 2-Step Verification → App passwords.

#### Step 2 — Email Domain (if prompted)

If Desk asks for an **Email Domain**, either use the **Gmail** preset (recommended) or create an Email Domain with **Use IMAP** enabled. A common error (`Gimap ready` / POP3 against IMAP host) means POP3 was selected instead of IMAP.

#### Step 3 — General settings

**Settings → General:**

- **Skip email workflow** — must be **unchecked**.
- **Instantly send email** — optional; when off, emails may queue briefly.

#### Step 4 — Notification templates

**Settings → Email Notifications** — enable and customize templates (§9.2).

#### Step 5 — Test

1. Create a ticket in a project where at least one agent has a **valid User email**.
2. Confirm:
   - Customer receives **Acknowledgement** (if enabled and `raised_by` is a valid address).
   - Project agents receive **New ticket** email (except the creator and assignees).
3. Assign an agent → **Assignment** email.
4. Customer reply → **Reply from contact** to assignees.
5. Agent reply → **Reply from agent** to customer.

**Debug on server:**

```bash
bench --site <site-name> execute helpdesk.setup.debug_email_agents.execute
```

Check `default outgoing` shows `awaiting_password: 0` and project agents list includes expected users.

### 9.4 SLA escalation emails

**Settings → App Settings → SLA Escalation** (Administrator / Agent Manager / Platform Admin).

- Sends warning emails to **authority recipients** before first-response SLA deadline.
- Requires **SLA Policies** to be configured so tickets get `response_by`.
- See [sla-escalation.md](./sla-escalation.md).

---

## 10. Settings reference

Open: profile menu → **Settings**, or press **`Ctrl+,`** / **`Cmd+,`**.

### My settings

| Tab | Purpose |
|-----|---------|
| **Profile** | Your name, photo, language, time zone. |

### Email Settings (Admin / Manager)

| Tab | Purpose |
|-----|---------|
| **Email Accounts** | Connect the **one shared** support inbox (IMAP incoming + SMTP outgoing). Used for email-to-ticket and all outbound notifications. See §9.3. |
| **Email Notifications** | Customize notification templates (§9.2). |

**Email Accounts — key fields**

| Field | Purpose |
|-------|---------|
| **Default outgoing** | SMTP account used for Acknowledgement, agent alerts, agent replies, feedback |
| **Default incoming** | IMAP account that creates tickets from inbound mail (optional) |
| **Awaiting password** | When on, SMTP is disabled until App Password is saved |
| **Append to HD Ticket** | IMAP folder linked to ticket creation (INBOX) |

**Alternative: Frappe Desk** — [http://helpdesk.localhost:8000/app/email-account](http://helpdesk.localhost:8000/app/email-account) (same login) for advanced Email Account / Email Domain editing.

### App Settings

| Tab | Who | Purpose |
|-----|-----|---------|
| **General** | Administrator | Branding, ticket defaults, auto-close, working-hours banner, team restrictions. |
| **Agents** | Admin / Manager | List Helpdesk agents. |
| **Invite Agents** | Admin / Manager | Email invites for Agent, Manager, Admin (not customers). |
| **Organisation members** | Admin / Manager / Platform Admin | Create Customer or Agent with org + project membership. |
| **Teams** | Admin / Manager | HD Teams (agent groups) for assignment. |
| **SLA Policies** | Admin / Manager / Platform Admin | Response/resolution time rules. Link: **Configure escalation**. |
| **SLA Escalation** | Admin / Manager / Platform Admin | Authority email before SLA breach. |
| **Ticket statuses** | Admin / Manager | Add/edit/disable statuses and SLA categories. |
| **Business Holidays** | Admin / Manager | Holidays excluded from SLA calculations. |
| **Assignment Rules** | Admin / Manager | Auto-assign by conditions. |
| **Field Dependencies** | Admin / Manager | Show/hide fields based on other field values. |
| **Saved Replies** | All agents | Canned responses. |

### Integrations

| Tab | Purpose |
|-----|---------|
| **Telephony** | Twilio / Exotel etc. for call logging. |

---

## 11. Categories, priorities, and statuses

### 11.1 Ticket type (“category”)

Ticket **type** uses the **HD Ticket Type** master (e.g. *Question*, *Bug*, *Incident*).

**Set default type for new tickets**

1. **Settings → General → Ticket Settings → Default ticket type**.

**Add or edit types**

Types are managed in **Frappe Desk** (back office), not in the Vue settings UI:

1. Open [http://helpdesk.localhost:8000/app](http://helpdesk.localhost:8000/app) (same login).
2. Search **HD Ticket Type** → **New**.
3. Enter name → Save.

New tickets inherit the default; agents can change **Ticket type** on the ticket sidebar.

### 11.2 Ticket priority

Priorities use **HD Ticket Priority** (e.g. Low, Medium, High, Urgent).

Manage in Frappe Desk → **HD Ticket Priority**.  
On create, **Priority** is required in the form.

### 11.3 Ticket status

Managed in the helpdesk UI:

1. **Settings → Ticket statuses**.
2. **New** → set:
   - **Label (agent)** — name agents see
   - **Category** — Open / Paused / Resolved (controls SLA)
   - **Order** — sort order in dropdowns and kanban
   - **Color**
   - Optional **Label (customer view)** if customers should see different text
3. **Save**.

Also in **Settings → General**:

- **Default ticket status** — on create (usually Open)
- **Ticket reopen status** — when customer replies on closed ticket
- **Auto update status** — status after agent reply
- **Auto-close stale tickets** — close after N days in a given status

---

## 12. SLA policies (response times)

1. **Settings → SLA Policies** → create policy.
2. Define conditions (priority, type, etc.) and **response/resolution** targets.
3. Enable policy.

Matching tickets get SLA deadlines on create. **Business Holidays** and working hours affect calculations.

**Escalation:** **Settings → SLA Escalation** — email authorities before `response_by` if no first reply.

---

## 13. Teams and assignment rules

| Feature | Purpose |
|---------|---------|
| **Teams** (Settings → Teams) | Group agents (`HD Team`). Used as **Agent group** on tickets. |
| **Restrict tickets by team** (General) | Agents only see tickets for their team. |
| **Assignment Rules** | Auto-set assignee or team when ticket matches filters. |

**CC Project** controls **who can create tickets** and **org scope**. **HD Team** controls **routing and optional visibility** inside Helpdesk.

---

## 14. Contacts and knowledge base

### Contacts

- Sidebar → **Contacts** — people in the **active organisation**.
- Created automatically when you add **Members**.
- Link contacts on tickets for customer identity (customer field hidden in desk UI; use Contact).

### Knowledge base

- **Agent KB:** sidebar → **Knowledge Base** — write internal/public articles.
- **Customer KB:** `/helpdesk/kb-public` — customers browse articles.

---

## 15. Ticket views (list, kanban, filters)

**Tickets** page supports multiple **views** (saved filters):

- Switch view from the breadcrumb dropdown.
- **Kanban** — columns by status; drag cards to change status.
- Create custom views with filters (assignee, priority, status, etc.).

Export available from list views where enabled.

---

## 16. Common problems

| Problem | Likely cause | Fix |
|---------|--------------|-----|
| Cannot create ticket | Not a **project member** | **Members** → add user to a project |
| Empty ticket list | Wrong or no **workspace** | **Organisations** → **Enter workspace** |
| No SLA Escalation in Settings | Frontend not rebuilt | `yarn build` + `bench build` + hard refresh |
| Priority error on create | Old frontend bug | Pull latest code, rebuild assets |
| Permission error on `cc_organization` | Migration not run | `bench migrate` (see [production-deployment-recovery.md](./production-deployment-recovery.md)) |
| Customer sees agent desk | User has **Agent** role | Use Customer role + Website User for portal-only |
| Invited agent cannot create tickets | Invite ≠ project member | Add them on **Members** / **Organisation members** with a project |
| Only Agent/Manager in Settings | Using **Invite Agents** not **Organisation members** | Settings → **Organisation members** for Customer/Agent; enter workspace first |
| No email to agents on new ticket | Outgoing account `awaiting_password=1` | **Settings → Email Accounts** → open default outgoing account → paste **Google App Password** → save until **Awaiting password** is off |
| Email error for Administrator only | Placeholder `admin@example.com` on Administrator user | Expected — other agents with valid User emails still receive mail |
| All emails fail / AUTHENTICATIONFAILED | Normal Gmail password used | Use **Google App Password**; enable 2FA on the Google account |
| `Gimap ready` / IMAP error on save | POP3 selected against Gmail IMAP host | Use **Gmail** preset with **Use IMAP** + SSL |
| Customer got error, agents got nothing | Acknowledgement failed before fix; or SMTP not ready | Configure SMTP (§9.3); pull latest code (acknowledgement is post-commit) |
| Emails work in UI but never arrive | `mute_emails=1` on site | `bench --site <site> set-config mute_emails 0` |
| New ticket / Assignment templates missing | Old frontend bundle | Rebuild desk (`yarn build` + `bench build`) + hard refresh |

---

## 17. Quick role-based workflows

### Administrator — day one

1. Enter organisation workspace → **Members** → create agents (valid **User email** on each agent).  
2. **Settings → Email Accounts** → configure default outgoing mailbox (§9.3).  
3. **Settings → Email Notifications** → enable Acknowledgement, New ticket, Assignment.  
4. **Settings → General** → defaults; confirm **Skip email workflow** is off.  
5. **Settings → Ticket statuses** → confirm Open / Resolved.  
6. **Settings → SLA Policies** + **SLA Escalation**.  
7. Create test ticket → assign agent → reply; verify bell + email.

### Agent — daily

1. Log in → **Tickets** (or **Home** for pending).  
2. Open assigned / new tickets from bell notifications.  
3. Reply, update status, use **Saved Replies**.  
4. Set **Resolved** when done.

### Customer

1. Log in → **My Tickets**.  
2. **Create** → describe issue.  
3. Wait for agent reply; respond in ticket thread.  
4. Optionally leave feedback when closed.

---

## 18. URLs cheat sheet

| URL | Audience |
|-----|----------|
| `/helpdesk` | Agent desk home |
| `/helpdesk/tickets` | Ticket list |
| `/helpdesk/tickets/new` | New ticket (agent) |
| `/helpdesk/my-tickets` | Customer portal |
| `/helpdesk/organisations` | Organisations (Administrator) |
| `/helpdesk/organisations/members` | Members |
| `/helpdesk/notifications` | Full notifications page |
| `/app/email-account` | Frappe Desk — Email Accounts (advanced) |
| `/app/email-domain` | Frappe Desk — Email Domains (IMAP/POP) |
| `/app/hd-settings` | Frappe Desk — HD Settings (incl. SLA Escalation tab) |
| `/app/hd-ticket-type` | Frappe Desk — ticket types |
| `/app/hd-ticket-priority` | Frappe Desk — priorities |

---

## 19. Production deployment

Production URL: **https://tickets.cortexcraft.com** (adjust site name below if different).

| Guide | Use when |
|-------|----------|
| **[production-deployment.md](./production-deployment.md)** | **Authoritative production guide** — Apache + Docker host, `full-deploy.sh`, WebSocket |
| [local-docker.md](./local-docker.md) | Setting up or debugging **local Docker** |
| [production-setup-guide.md](./production-setup-guide.md) | **Local works, production does not** — parity checklist |
| [production-deployment-recovery.md](./production-deployment-recovery.md) | Production is **broken** (CSS 404, migrate gaps, dashboard 500, WebSocket) |

**Deploy every release on the Docker host:** `bash docker/scripts/full-deploy.sh`  
Full troubleshooting: [production-deployment-recovery.md](./production-deployment-recovery.md).

### 19.1 Architecture (Docker Compose)

Production uses `docker/docker-compose.production.yml`:

| Service | Role |
|---------|------|
| **backend** | Gunicorn / Frappe web |
| **frontend** | Nginx (serves static assets + proxies to backend) |
| **websocket** | Socket.IO real-time |
| **worker-default / short / long** | Background jobs (includes email queue) |
| **scheduler** | Cron / scheduled tasks |
| **mariadb** | Database |
| **redis-*** | Cache, queue, socketio |
| **configurator** | One-shot bench global config |
| **asset-sync** | Copies app public assets into sites volume for Nginx |

Production uses **two servers**: public Apache (`59.92.225.218`) terminates SSL and proxies to the Docker host (`100.117.204.91`) on **`:8881`** (nginx) and **`:9000`** (Socket.IO WebSocket). See [production-deployment.md](./production-deployment.md).

### 19.2 Environment file

Copy `docker/.env.production.template` to `docker/.env.production` on the server:

| Variable | Purpose |
|----------|---------|
| `IMAGE` | Docker image tag (default `cortexcraft/tickets:latest`) |
| `HTTP_PORT` | Host port Nginx frontend binds (default `8881`) |
| `SOCKETIO_PORT` | Socket.IO exposed on Docker host for Apache WS proxy (default `9000`) |
| `MARIADB_ROOT_PASSWORD` | MariaDB root password |
| `SITE_NAME` | Frappe site name — must match domain (`tickets.cortexcraft.com`) |
| `ADMIN_PASSWORD` | Administrator password (first site create only) |

### 19.3 Build the production image

From the **repository root** on a machine with Docker:

```bash
docker build -f docker/Containerfile -t cortexcraft/tickets:latest .
docker push cortexcraft/tickets:latest   # requires docker login to your registry
```

The image bakes in local helpdesk source, runs `yarn build` for desk, and `bench build --app helpdesk`.

### 19.4 First-time production install

On the server (with Docker Compose and `.env.production`):

```bash
cd /path/to/cc-tickets

# Start stack (MariaDB, Redis, configurator, asset-sync, app services)
docker compose -f docker/docker-compose.production.yml \
  --env-file docker/.env.production up -d

# One-time: create site + install apps (inside backend container)
docker compose -f docker/docker-compose.production.yml \
  --env-file docker/.env.production exec backend \
  bash docker/scripts/create-site.sh
```

Then seed org data if needed:

```bash
docker compose -f docker/docker-compose.production.yml \
  --env-file docker/.env.production exec -T backend \
  bench --site tickets.cortexcraft.com execute helpdesk.patches.ensure_cortexcraft_admin_org.execute
```

### 19.5 Deploying updates (every release)

**Recommended** (on Docker host, from repo root):

```bash
bash docker/scripts/full-deploy.sh
```

This builds the image, migrates, syncs assets, clears cache, restarts services, and runs `verify_local_deploy`.  
Migrate-only (no rebuild): `SKIP_BUILD=1 bash docker/scripts/full-deploy.sh`  
Pre-built image from registry: `bash docker/scripts/deploy-production.sh`

**Critical order:** code on Docker host → **build** → **migrate** → **asset-sync** → clear cache → restart.

**Manual steps** (equivalent):

```bash
cd /path/to/cc-tickets

# 1. Pull new image (or rebuild on server)
docker compose -f docker/docker-compose.production.yml \
  --env-file docker/.env.production pull

# 2. Recreate app containers
docker compose -f docker/docker-compose.production.yml \
  --env-file docker/.env.production up -d --force-recreate \
  backend websocket worker-default worker-short worker-long scheduler

# 3. Database migrations — ALWAYS after code update
docker compose -f docker/docker-compose.production.yml \
  --env-file docker/.env.production exec -T backend \
  bench --site tickets.cortexcraft.com migrate

# 4. Sync assets for Nginx
docker compose -f docker/docker-compose.production.yml \
  --env-file docker/.env.production run --rm asset-sync

# 5. Clear cache + restart
docker compose -f docker/docker-compose.production.yml \
  --env-file docker/.env.production exec -T backend \
  bench --site tickets.cortexcraft.com clear-cache

docker compose -f docker/docker-compose.production.yml \
  --env-file docker/.env.production restart \
  backend websocket worker-default worker-short worker-long scheduler frontend
```

**Never deploy code-only** without `bench migrate` on the target site.

### 19.6 Post-deploy checklist

| Check | How |
|-------|-----|
| Login CSS loads | `curl -I https://tickets.cortexcraft.com/assets/frappe/dist/css/login.bundle.*.css` → **200** |
| Desk loads | Open `/helpdesk` logged in — no 500 on workspace API |
| Migrations applied | `bench --site tickets.cortexcraft.com mariadb -e "SHOW COLUMNS FROM tabHD Ticket LIKE 'cc_organization';"` |
| Tickets list | Administrator → **Organisations** → enter **CortexCraft** workspace → **Tickets** |
| New ticket | Priority Medium/High submits without false “Priority required” |
| Email templates | **Settings → Email Notifications** shows Acknowledgement, New ticket, Assignment |
| Outbound mail | Email Account has App Password; `awaiting_password=0` |

**Enable email notification flags** (after SMTP configured):

```bash
docker compose -f docker/docker-compose.production.yml \
  --env-file docker/.env.production exec -T backend \
  bench --site tickets.cortexcraft.com set-config mute_emails 0

docker compose -f docker/docker-compose.production.yml \
  --env-file docker/.env.production exec -T backend \
  bench --site tickets.cortexcraft.com execute helpdesk.setup.enable_email_notifications.execute
```

**Automated verify** (local or production site name):

```bash
bench --site tickets.cortexcraft.com execute helpdesk.setup.verify_local_deploy.execute
```

### 19.7 Bare-metal bench (non-Docker)

If production runs a traditional Frappe bench instead of Docker:

```bash
cd /path/to/frappe-bench
git -C apps/helpdesk pull   # or copy updated source
bench --site tickets.cortexcraft.com migrate
cd apps/helpdesk/desk && yarn build && cd ../../..
bench build
bench --site tickets.cortexcraft.com clear-cache
bench restart
bench --site tickets.cortexcraft.com execute helpdesk.setup.enable_email_notifications.execute
```

---

## 20. Related documentation

| Document | Content |
|----------|---------|
| [cc-organization-tenancy.md](./cc-organization-tenancy.md) | Tenancy rules and APIs |
| [architecture.md](./architecture.md) | System diagrams |
| [sla-escalation.md](./sla-escalation.md) | SLA escalation feature |
| [production-deployment-recovery.md](./production-deployment-recovery.md) | Deploy/migrate/build checklist and recovery |
| `docker/scripts/deploy-production.sh` | Production Docker deploy script |
| `docker/.env.production.template` | Production environment variables |
| `helpdesk/setup/enable_email_notifications.py` | One-shot enable email templates |
| `helpdesk/setup/debug_email_agents.py` | Diagnose agent recipients and SMTP state |
| [Frappe Helpdesk docs](https://docs.frappe.io/helpdesk) | Upstream product documentation |

---

*Last updated for CC-Tickets with CC Organization tenancy, SLA escalation, ticket email notifications (Acknowledgement / New ticket / Assignment), and Docker production deployment.*
