    # CortexCraft Helpdesk — Architecture & Flows

    This document describes how **CC-Tickets** (CortexCraft Helpdesk) is structured, where data lives, and how requests flow from the browser to MariaDB and back.

    For tenancy rules and role behaviour, see [cc-organization-tenancy.md](./cc-organization-tenancy.md).  
    For GitLab feature parity analysis, see [gitlab-vs-tickethub-comparison.md](./gitlab-vs-tickethub-comparison.md).  
    For production deploy steps, see [production-deployment.md](./production-deployment.md). For incidents, see [production-deployment-recovery.md](./production-deployment-recovery.md).

    ---

    ## 1. System overview

    CC-Tickets is a **multi-tenant helpdesk** on a **single Frappe site**. One MariaDB database holds all organisations; access is enforced by **project membership** and **organisation workspace** session state—not by separate databases per tenant.

    ```mermaid
    flowchart TB
        subgraph Client["Browser"]
            SPA["Vue 3 SPA<br/>desk/src"]
            PWA["Built assets<br/>helpdesk/public/desk"]
        end

        subgraph Frappe["Frappe Bench"]
            NGINX["Nginx / Werkzeug"]
            API["Whitelisted APIs<br/>helpdesk/api/"]
            CTRL["DocType controllers<br/>helpdesk/helpdesk/doctype/"]
            HOOKS["Hooks<br/>permissions, doc_events"]
            WORKER["Background workers<br/>Redis queue"]
            SOCKET["Socket.IO<br/>realtime"]
        end

        subgraph Data["Persistence"]
            MARIA[(MariaDB<br/>tab* tables)]
            REDIS[(Redis<br/>cache, queue, sessions)]
            FILES["File storage<br/>attachments"]
        end

        SPA -->|HTTPS REST + CSRF| NGINX
        PWA --> NGINX
        NGINX --> API
        NGINX --> CTRL
        API --> HOOKS
        CTRL --> HOOKS
        HOOKS --> MARIA
        API --> MARIA
        CTRL --> MARIA
        WORKER --> MARIA
        SOCKET --> REDIS
        SPA -->|WebSocket| SOCKET
        CTRL --> FILES
    ```

    | Layer | Location | Role |
    |--------|----------|------|
    | **Frontend** | `desk/src/` | Vue 3 SPA, Pinia stores, Vue Router |
    | **Built UI** | `helpdesk/public/desk/` | Vite output served as `/assets/helpdesk/desk/` |
    | **Website entry** | `helpdesk/www/helpdesk/` | Serves `index.html` + boot context for `/helpdesk` |
    | **APIs** | `helpdesk/api/` | Whitelisted RPC endpoints (`@frappe.whitelist()`) |
    | **Tenancy logic** | `helpdesk/tenant/` | Org scope, membership, permissions, session |
    | **DocTypes** | `helpdesk/helpdesk/doctype/` | Models, validation, lifecycle hooks |
    | **Hooks** | `helpdesk/hooks.py` | Permissions, doc events, routes, scheduler |
    | **Database** | MariaDB | One table per DocType (`tabHD Ticket`, `tabCC Organization`, …) |

    ---

    ## 2. Core entities & relationships

    Tenancy centres on **CC Organization → CC Project → CC Project Member**. Tickets and contacts are scoped to org + project.

    ```mermaid
    erDiagram
        User ||--o| HD_Agent : "may be"
        User ||--o{ CC_Project_Member : "membership"
        User ||--o| cc_default_organization : "persisted workspace"

        CC_Organization ||--o{ CC_Project : "contains"
        CC_Organization ||--o{ CC_Organization_Member : "roster"
        CC_Project ||--o{ CC_Project_Member : "members child table"

        CC_Project ||--o{ HD_Ticket : "cc_project"
        CC_Organization ||--o{ HD_Ticket : "cc_organization"
        CC_Organization ||--o{ Contact : "cc_organization"

        HD_Ticket ||--o{ HD_Ticket_Comment : "comments"
        HD_Ticket ||--o{ HD_Ticket_Activity : "activity log"
        HD_Ticket ||--o{ Communication : "email thread"
        HD_Ticket ||--o{ ToDo : "assignments"
        HD_Ticket ||--o{ HD_Notification : "reference_ticket"

        HD_Agent ||--o{ ToDo : "allocated_to"
        User ||--o{ HD_Notification : "user_to"

        CC_Organization {
            string name PK
            string organization_name
            string slug
            bool active
        }

        CC_Project {
            string name PK "org-project_name"
            string project_name
            link cc_organization
            bool active
        }

        CC_Project_Member {
            link user
            string member_role "Agent|Customer|..."
            bool active
        }

        HD_Ticket {
            string name PK
            string subject
            link status
            link priority
            link cc_organization
            link cc_project
            json _assign
        }

        HD_Notification {
            link user_from
            link user_to
            string notification_type
            link cc_organization
            link reference_ticket
        }
    ```

    ### Entity creation summary

    | Entity | Created by | Saved to (MariaDB) | Key fields set |
    |--------|------------|--------------------|----------------|
    | **CC Organization** | Admin / patch / API | `tabCC Organization` | `organization_name`, `slug`, `active` |
    | **CC Project** | `create_project` API, patches | `tabCC Project` | `cc_organization`, `project_name`, `members` |
    | **User** | Frappe signup, `create_member_user` | `tabUser` | email, roles, `cc_default_organization` |
    | **HD Agent** | Agent onboarding / invite | `tabHD Agent` | links to `User` |
    | **Contact** | Members UI, email ingest | `tabContact` | `cc_organization`, email |
    | **HD Ticket** | Portal/agent create API | `tabHD Ticket` | `cc_organization`, `cc_project`, scope from membership |
    | **ToDo** | Assign picker / assignment rules | `tabToDo` | `reference_type=HD Ticket`, `allocated_to` |
    | **HD Notification** | Ticket hooks, comments, ToDo | `tabHD Notification` | `user_to`, `cc_organization`, type |
    | **Communication** | Ticket reply / email | `tabCommunication` | linked to ticket |

    ---

    ## 3. Where data is stored

    ```mermaid
    flowchart LR
        subgraph MariaDB["MariaDB (site database)"]
            T1["tabCC Organization"]
            T2["tabCC Project"]
            T3["tabCC Project Member<br/>(child of Project)"]
            T4["tabHD Ticket"]
            T5["tabUser<br/>+ cc_default_organization"]
            T6["tabHD Notification"]
            T7["tabToDo"]
            T8["tabContact"]
            T9["tabCommunication"]
        end

        subgraph Session["Frappe session (Redis-backed)"]
            S1["cc_active_organization<br/>(workspace key)"]
            S2["user id, roles, CSRF"]
        end

        subgraph Assets["File system"]
            A1["sites/&lt;site&gt;/public/files"]
            A2["sites/assets/… bundled JS/CSS"]
        end

        API["API / Controller"] --> T1 & T2 & T3 & T4 & T5 & T6 & T7 & T8 & T9
        API --> S1
        Upload["Attachment upload"] --> A1
        Build["yarn build + bench build"] --> A2
    ```

    **Workspace state** is stored in two places:

    1. **Session** — `cc_active_organization` (in-memory for the login session)
    2. **User** — `cc_default_organization` (persisted; restored on next login)

    See `helpdesk/tenant/session.py`.

    ---

    ## 4. Application boot & routing

    ```mermaid
    sequenceDiagram
        participant B as Browser
        participant N as Frappe /helpdesk
        participant V as Vue SPA
        participant A as APIs

        B->>N: GET /helpdesk
        N->>B: index.html + boot (CSRF, site, user)
        B->>V: Load /assets/helpdesk/desk/assets/index-*.js
        V->>A: helpdesk.api.auth.get_user
        V->>A: helpdesk.api.tenant.get_workspace_context
        A->>B: user roles, active org, projects
        V->>V: Pinia stores (auth, organization, notification)
        V->>B: Render router view (Tickets, Dashboard, …)
    ```

    | Route pattern | Handler |
    |---------------|---------|
    | `/helpdesk` | `helpdesk/www/helpdesk/index.py` → Vue SPA |
    | `/helpdesk/*` | `website_route_rules` in `hooks.py` → same SPA (client-side router) |
    | `/api/method/<dotted.path>` | Frappe RPC → whitelisted Python function |
    | `/api/resource/<doctype>` | Frappe CRUD (list/get/save) with permission hooks |

    **Frontend router:** `desk/src/router/index.ts`  
    **Dev server:** `cd desk && yarn dev` (port 8080) proxies to Frappe on 8000.

    ---

    ## 5. Authentication & role routing

    ```mermaid
    flowchart TD
        LOGIN["User logs in<br/>frappe.auth /login"]
        LOGIN --> HOOK["on_login hook<br/>demo_login.on_login"]
        HOOK --> ROLE{Role?}

        ROLE -->|Agent / Manager| DESK["/helpdesk/tickets"]
        ROLE -->|Customer / Website User| PORTAL["/helpdesk/my-tickets"]
        ROLE -->|Administrator| DESK

        DESK --> AUTH["get_user API"]
        AUTH --> DESK_ACCESS{has_desk_access?}
        DESK_ACCESS -->|yes| WORKSPACE["get_workspace_context"]
        DESK_ACCESS -->|no| DENY["Blocked from agent UI"]

        WORKSPACE --> WS{In workspace?}
        WS -->|no| BANNER["Organization banner<br/>Enter workspace"]
        WS -->|yes| TICKETS["Scoped ticket list"]
    ```

    | Role | Source | Desk access | Ticket scope |
    |------|--------|-------------|--------------|
    | **Frappe Administrator** | `userId === "Administrator"` | Full desk; Organisations nav | **CortexCraft org only** (ticket lists) |
    | **HD Platform Admin** | role `HD Platform Admin` | Full desk; org picker on create | Active workspace org |
    | **Agent** | `HD Agent` + project membership | Agent desk | Current org or assignment |
    | **Customer** | `Website User` / Customer role | Portal only | Parent org projects |

    ---

    ## 6. Organisation workspace flow

    Platform admins and multi-org agents must **enter a workspace** before listing or creating tenant tickets.

    ```mermaid
    sequenceDiagram
        participant U as User
        participant UI as Organisations page / banner
        participant API as switch_organization
        participant S as session.py
        participant DB as tabUser

        U->>UI: Enter organisation workspace
        UI->>API: helpdesk.api.tenant.switch_organization
        API->>S: set_active_organization(org_id)
        S->>S: session cc_active_organization = org
        S->>DB: User.cc_default_organization = org
        UI->>UI: Reload workspace context
        Note over UI: ticketListFilter,<br/>notificationListFilter<br/>use active org
    ```

    **List filtering:** `helpdesk/tenant/list_filters.py` → `merge_ticket_list_filters()` applied in `helpdesk/api/doc.py` so clients cannot remove org scope.

    ---

    ## 7. Member & project onboarding flow

    ```mermaid
    flowchart TD
        START["Admin: Organisation Members UI"]
        START --> API["create_member_user API"]
        API --> U{User exists?}
        U -->|no| NEWU["Insert tabUser<br/>roles: Agent or Customer"]
        U -->|yes| EXIST["Reuse User"]
        NEWU --> ORG
        EXIST --> ORG
        ORG["Append CC Organization Member"]
        ORG --> PROJ["add_project_member<br/>tabCC Project Member"]
        PROJ --> CONTACT["ensure_org_contact<br/>tabContact + cc_organization"]
        PROJ --> DEFAULT["User.cc_default_organization"]
    ```

    **Rule:** A user needs an **active CC Project Member** row to **create tickets**. Org roster alone is not enough.

    ---

    ## 8. Ticket creation flow (end-to-end)

    ```mermaid
    sequenceDiagram
        participant UI as TicketNew.vue
        participant CTX as get_ticket_creation_context
        participant NEW as hd_ticket.api.new
        participant DOC as HDTicket controller
        participant MEM as resolve_scope_for_new_ticket
        participant DB as MariaDB
        participant N as Notifications

        UI->>CTX: Load projects / org picker
        CTX-->>UI: allowed projects, can_create_ticket
        UI->>UI: User fills subject, priority, project
        UI->>NEW: POST doc + attachments
        NEW->>DOC: frappe.get_doc(doc).insert()
        DOC->>MEM: set_cc_scope() in before_validate
        MEM-->>DOC: cc_organization, cc_project validated
        DOC->>DB: INSERT tabHD Ticket
        DOC->>DOC: after_insert (communication, ack email)
        DOC->>N: after_commit → notify_ticket_created
        N->>DB: HD Notification (New Ticket, Assignment)
        NEW-->>UI: ticket name
        UI->>UI: Navigate to /helpdesk/tickets/:id
    ```

    ### Scope resolution (`helpdesk/tenant/membership.py`)

    ```mermaid
    flowchart TD
        A["resolve_scope_for_new_ticket(user, explicit_org, explicit_project)"]
        A --> B{Portal customer?}
        B -->|yes| C["Force parent org from memberships"]
        B -->|no| D["get_projects_for_ticket_creation"]
        D --> E{Project in allowed list?}
        E -->|no| ERR1["PermissionError"]
        E -->|yes| F["Set cc_organization from project row"]
        F --> G["user_belongs_to_organization check"]
        G --> H["Return org, project"]
    ```

    **Frontend files:** `desk/src/pages/ticket/TicketNew.vue`  
    **Backend files:** `helpdesk/helpdesk/doctype/hd_ticket/api.py`, `hd_ticket.py`, `helpdesk/tenant/membership.py`

    ---

    ## 9. Ticket list, Kanban & permissions

    ```mermaid
    flowchart TD
        REQ["List/Kanban request<br/>get_list_data"]
        REQ --> MERGE["merge_ticket_list_filters(user)"]
        MERGE --> PQ["permission_query on HD Ticket"]
        PQ --> SQL["SQL with cc_organization clause"]
        SQL --> DB[(tabHD Ticket)]

        subgraph Rules["Scope rules"]
            R1["Administrator → CortexCraft only"]
            R2["Agent → current org OR assigned"]
            R3["Platform admin → workspace org"]
        end

        PQ --> Rules
    ```

    | Hook | File | Purpose |
    |------|------|---------|
    | `permission_query` | `hd_ticket.py` | SQL filter on list queries |
    | `has_permission` | `hd_ticket.py` + `tenant/permissions.py` | Read/write single document |
    | `merge_ticket_list_filters` | `tenant/list_filters.py` | Force org filter on API lists |
    | Kanban update | `api/doc.py` → `update_ticket_kanban_field` | Drag-drop status change |

    ---

    ## 10. Assignment & notification flow

    ```mermaid
    sequenceDiagram
        participant UI as AssignTo.vue
        participant F as frappe.desk.form.assign_to.add
        participant T as tabToDo
        participant H as extends/todo.py
        participant N as HD Notification
        participant S as Socket.IO
        participant P as notification store

        UI->>F: assign_to users
        F->>T: INSERT ToDo (HD Ticket ref)
        T->>H: on_todo_after_insert
        H->>N: notify_agent (Assignment)
        N->>S: helpdesk:notification-update
        S->>P: resource.reload()

        Note over UI,N: On ticket create (after_commit):<br/>notify_ticket_created →<br/>New Ticket for project agents
    ```

    | Notification type | Trigger | Recipient |
    |-------------------|---------|-----------|
    | **New Ticket** | Ticket `after_insert` (after commit) | Agents in ticket's **project** (except creator/assignees) |
    | **Assignment** | ToDo `after_insert` on HD Ticket | Assigned agent |
    | **Mention** | Comment @mention | Mentioned user |
    | **Reaction** | Comment reaction / ticket reopen | Ticket assignees |

    Notifications stored in `tabHD Notification` with `cc_organization` copied from the ticket.  
    UI filter: `desk/src/stores/notification.ts` + `organization.notificationListFilter`.

    ---

    ## 11. Dashboard & analytics flow

    ```mermaid
    flowchart LR
        D["Dashboard.vue"] --> API["get_dashboard_data"]
        API --> ORG["get_dashboard_organization()"]
        ORG --> Q["Query Builder on tabHD Ticket"]
        Q --> FILTER["WHERE cc_organization = active org"]
        FILTER --> CHARTS["Charts / number cards"]
    ```

    Administrator dashboard uses **session workspace** org; agents use `get_active_organization()`.

    ---

    ## 12. Real-time updates

    ```mermaid
    flowchart LR
        subgraph Events["Backend publish_event / publish_realtime"]
            E1["helpdesk:new-ticket"]
            E2["helpdesk:ticket-update"]
            E3["helpdesk:notification-update"]
            E4["helpdesk:comment-reaction-update"]
        end

        SOCKET["Socket.IO room"] --> SPA["Vue stores / pages"]
        E1 --> SOCKET
        E2 --> SOCKET
        E3 --> SOCKET
        E4 --> SOCKET
    ```

    **Utility:** `helpdesk/utils.py` → `publish_event()`  
    **Client:** `desk/src/socket.ts`, listeners in `Tickets.vue`, `notification.ts`.

    ---

    ## 13. Email & communication flow (simplified)

    ```mermaid
    flowchart TD
        EMAIL["Inbound email / portal reply"]
        EMAIL --> COMM["tabCommunication"]
        COMM --> TICKET["HD Ticket update / activity"]
        TICKET --> SLA["SLA timers<br/>hourly scheduler"]
        OUT["Agent reply"] --> COMM
        OUT --> NOTIFY["Email templates<br/>HD Settings"]
    ```

    Scheduled jobs in `hooks.py`: SLA status updates, auto-close stale tickets, search index rebuild.

    ---

    ## 14. Deployment architecture

    ```mermaid
    flowchart TB
        subgraph Dev["Local development"]
            BENCH["bench start :8000"]
            VITE["yarn dev :8080"]
            DOCKER["docker-compose<br/>mariadb + redis + frappe"]
        end

        subgraph Prod["Production"]
            NG["Nginx TLS"]
            FB["Frappe gunicorn/workers"]
            M[(MariaDB)]
            R[(Redis)]
        end

        SRC["cc-tickets repo"] -->|tar/rsync overlay| APP["apps/helpdesk"]
        APP --> MIG["bench migrate"]
        MIG --> BUILD["yarn build + bench build"]
        BUILD --> NG

        VITE -.->|dev proxy| BENCH
        DOCKER --> BENCH
        NG --> FB --> M & R
    ```

    **Critical deploy order:** sync code → **`bench migrate`** → build assets → clear-cache → restart.  
    See [production-deployment.md](./production-deployment.md) and [production-setup-guide.md](./production-setup-guide.md).

    ---

    ## 15. Key directory map

    ```
    cc-tickets/
    ├── desk/src/                    # Vue 3 SPA source
    │   ├── pages/ticket/            # Tickets, TicketNew, TicketAgent
    │   ├── stores/                  # auth, organization, notification
    │   └── router/                  # Client routes
    ├── helpdesk/
    │   ├── api/                     # Whitelisted REST/RPC endpoints
    │   ├── tenant/                  # Tenancy: membership, session, permissions
    │   ├── helpdesk/doctype/        # DocType JSON + Python controllers
    │   ├── www/helpdesk/            # SPA shell (index.py)
    │   ├── public/desk/             # Built frontend assets
    │   ├── hooks.py                 # App hooks (permissions, events, routes)
    │   ├── extends/                 # ToDo assignment → notification
    │   └── patches/                 # DB migrations / custom fields
    ├── docker/                      # Local Docker bench
    └── docs/                        # Specs (this file, tenancy, deploy)
    ```

    ---

    ## 16. API quick reference

    | API | Used for |
    |-----|----------|
    | `helpdesk.api.auth.get_user` | Login session, roles, desk access |
    | `helpdesk.api.tenant.get_workspace_context` | Org switcher, workspace banner |
    | `helpdesk.api.tenant.get_ticket_creation_context` | New ticket project/org picker |
    | `helpdesk.api.tenant.create_member_user` | Add agent/customer to org + project |
    | `helpdesk.api.tenant.switch_organization` | Enter workspace |
    | `helpdesk.helpdesk.doctype.hd_ticket.api.new` | Create ticket |
    | `helpdesk.api.doc.get_list_data` | Ticket list / Kanban |
    | `helpdesk.api.dashboard.get_dashboard_data` | Dashboard metrics |
    | `helpdesk.api.tenant.get_assignable_agents` | Assignee picker |
    | `helpdesk.api.tenant.route_ticket_to_cortexcraft` | Route ticket to admin org |

    ---

## 18. Related documentation

- [Production deployment](./production-deployment.md) — two-server architecture, `full-deploy.sh`, Apache/WebSocket
- [Local Docker](./local-docker.md) — local dev stack (exact config, users, verify commands)
- [Local → production parity](./production-setup-guide.md) — align production with working local
- [CC Organization tenancy](./cc-organization-tenancy.md) — roles, access rules, patches
- [SLA escalation](./sla-escalation.md) — authority email automation before SLA breach
- [Production deployment recovery](./production-deployment-recovery.md) — incident runbook
- [AGENTS.md](../AGENTS.md) — developer conventions for this repo
