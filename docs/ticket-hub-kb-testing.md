# Knowledge base — test automation

GitLab-style KB in **TicketHub** (`/ticket_hub/kb`) and customer KB in **Desk** (`/helpdesk/kb-public`).

## Backend (Frappe)

```bash
bench --site <site> run-tests helpdesk.api.test_knowledge_base_api
bench --site <site> run-tests helpdesk.test_knowledge_base_permissions
```

Covers:

- Category create (reserved name `General`)
- Article save validation (title, status)
- Guest vs agent read access
- Delete article / category (General protection, move to General on category trash)
- Recent articles API
- Version history APIs after save (`save(ignore_version=False)` — Frappe skips versions in tests by default)

**Search E2E:** calls `rebuild_kb_search_index` (requires `developer_mode 1` on site — set by `sync-local-deploy.sh`).

## TicketHub E2E (Playwright)

From `ticket-hub/`:

```bash
cp e2e/.env.example e2e/.env   # set E2E_BASE_URL, credentials
yarn test:kb
```

Or full role-access project (platform admin):

```bash
npx playwright test e2e/tests/kb-gitlab-complete.spec.ts --project=role-access
```

Suite files:

| File | Scope |
|------|--------|
| `kb.spec.ts` | Create category, open category |
| `kb-publish.spec.ts` | Publish / unpublish |
| `kb-delete.spec.ts` | Delete article + category |
| `kb-gitlab-complete.spec.ts` | Layout, search, versions, portal, ticket create links, validation |

Page object: `e2e/pages/KnowledgeBasePage.ts`

Stable selectors: `data-testid` on `kb-home`, `kb-search`, `kb-add-category`, `kb-article-save`, etc.

## Desk E2E

From `desk/` (agent auth setup required):

```bash
npx playwright test e2e/tests/knowledge-base-customer.spec.ts
```

Verifies customer KB shell, search, TicketHub link.

## Manual regression (pre-deploy)

1. **TicketHub** — `/ticket_hub/kb`: search, category sidebar, create/edit/publish, version history, delete.
2. **Portal** — `/ticket_hub/portal/kb`: read-only browse + article TOC.
3. **Desk** — `/helpdesk/kb-public`: search + category sidebar; agent list links to TicketHub.
4. **Ticket create** — type title → Related articles panel; ticket detail → Suggested articles.

## Deploy note

Rebuild TicketHub assets after KB UI changes (`yarn build` in `ticket-hub/` or production sync script). Run `bench migrate` only if backend API changed (version endpoints are additive).
