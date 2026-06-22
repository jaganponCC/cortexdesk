# Versioning — cc-tickets (CortexCraft Tickets)

## Source of truth

| Artifact | Purpose |
|----------|---------|
| `helpdesk/__init__.py` → `__version__` | **App semver** (Frappe / `bench`, release tags, changelog) |
| `CHANGELOG.md` | Human-readable release notes (keep in sync with every bump) |
| `deploy_asset_version` (site config) | **Cache-bust stamp only** — set by `docker/scripts/full-deploy.sh` at deploy time; not semver |

Do not use `desk/package.json` or `ticket-hub/package.json` `version` fields for product releases (they stay `0.0.0`).

## Semver rules (`MAJOR.MINOR.PATCH`)

Follow [Semantic Versioning 2.0.0](https://semver.org/):

| Bump | When | Examples |
|------|------|----------|
| **MAJOR** | Breaking API, tenancy model, or migration that requires coordinated upgrade | Removed whitelisted API, org-scoping behaviour change |
| **MINOR** | New features, backward-compatible | KB UI, new APIs, E2E suites, Desk/TicketHub parity |
| **PATCH** | Bug fixes, copy/styling, tests-only, docs-only (no new user-facing capability) | Save toast fix, selector fix, typo |

Pre-release tags (optional): `1.23.0-rc1` — rarely used; prefer shipping PATCH on `cc-tickets` branch.

## Release checklist (every version bump)

1. Update `helpdesk/__init__.py` → `__version__`
2. Add section to `CHANGELOG.md` (date, Added/Changed/Fixed)
3. Update affected specs in `docs/` if behaviour changed
4. Commit: `chore(release): vX.Y.Z — short summary`
5. Tag (optional): `git tag vX.Y.Z`
6. Deploy: `git pull` on host → `bash docker/scripts/sync-local-to-production.sh`

## Branching

- **`cc-tickets`** — CortexCraft production line (default for releases)
- **`develop` / upstream** — Frappe Helpdesk merge target; bump version on our branch after porting

## Starting point

Version **1.23.0** (2026-06-17): knowledge base UI, version history APIs, and KB test automation.
