# TicketFlow testing checklist

Use after every settings fix or TicketFlow feature. Excludes desk (`/helpdesk`).

## Automated

- [ ] `bench --site <site> execute helpdesk.setup.verify_local_deploy.execute`
- [ ] `bench --site <site> run-tests --module helpdesk.api.settings.test_email_notifications`
- [ ] `cd ticket-hub && npm run test:unit`
- [ ] `cd ticket-hub && npm run test:smoke`
- [ ] `cd ticket-hub && npm run test:e2e`

## Login

- [ ] `/login` renders email + password fields
- [ ] Valid credentials redirect to `/ticket_hub/`
- [ ] Invalid credentials show error
- [ ] Logout returns to login

## Navigation (shell)

- [ ] Sidebar: Dashboard, Tickets, Projects, Contacts, KB, Search, Settings
- [ ] Navbar: notifications bell, refresh, user menu
- [ ] Organisation banner / workspace switch (role-dependent)

## Tickets

- [ ] List loads without API error
- [ ] Kanban/list columns render
- [ ] Open ticket detail
- [ ] Create ticket: subject, project, priority, status, submit
- [ ] Assign agent
- [ ] Change status
- [ ] Reply / comment composer
- [ ] Attachments upload

## Dashboard

- [ ] Charts/cards load for Admin
- [ ] Scoped data for Technician / Customer (no foreign org tickets)

## Settings — every tab

- [ ] Profile — load, save name/language
- [ ] General — branding upload, ticket defaults, workflow, signup, save
- [ ] Admins — list agents, toggle active
- [ ] Invite — send invitation form
- [ ] Ticket statuses — list, add, edit, delete (if permitted)
- [ ] Broadcast — saved replies CRUD
- [ ] SLA policies — list CRUD
- [ ] SLA escalation — enable, lead hours, add/remove recipients, save
- [ ] Holidays — list `HD Service Holiday List`
- [ ] Assignment rules — list CRUD
- [ ] Field dependencies — list, create/edit JSON mapping, toggle enabled
- [ ] Teams — list, create, edit members, delete
- [ ] **Email accounts** — list, new dialog, create (or awaiting password)
- [ ] **Email notifications** — all 7 panels load, save, share-feedback status select
- [ ] Telephony — Twilio/Exotel panels, default medium, save

## Members (`/members`)

- [ ] List members, roles, invite/remove (admin)

## Regression guards

- [ ] No `Field not permitted: cc_organization` on any page after migrate
- [ ] Notifications load on settings pages (app shell)
- [ ] Fixing one settings tab does not break another (run full `test:e2e`)

## Production smoke (after deploy)

```bash
bash docker/scripts/ticketflow-deploy.sh
# or SKIP_BUILD=1 for migrate-only
```

- [ ] `curl -I https://<site>/ticket_hub/` → 200
- [ ] `curl -I https://<site>/login` → 200
- [ ] Login CSS bundle 200 (not 404)
