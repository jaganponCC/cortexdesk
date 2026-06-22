# Changelog

All notable changes to **CortexCraft Tickets** (cc-tickets fork) are documented here.

Format follows [Keep a Changelog](https://keepachangelog.com/en/1.1.0/) and [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [Unreleased]

### Added

### Changed

### Fixed

## [1.23.0] — 2026-06-17

### Added

- TicketHub knowledge base: sidebar category rail, search, breadcrumbs, article TOC, version history panel
- KB APIs: `get_recent_articles`, `get_article_versions`, `get_article_version`, `rebuild_kb_search_index` (developer_mode)
- Related articles on ticket create; suggested articles styling on ticket detail
- Desk customer KB shell (`KbCustomerShell`) and agent link to TicketHub KB
- Backend tests: `helpdesk.api.test_knowledge_base_api`
- E2E: TicketHub KB suite (`kb-gitlab-complete`, POM, `test:kb`); Desk customer KB spec
- Docs: `docs/ticket-hub-kb-testing.md`, `docs/VERSIONING.md`

### Changed

- KB category panel moved to the **right** of content; full-width layout on `/kb` routes
- KB action buttons: consistent toolbar sizing and spacing
- Removed marketing / GitLab-style placeholder copy from KB hero and Desk banners
- Local deploy: `sync-local-deploy.sh` sets `developer_mode 1` for search reindex in E2E

### Fixed

- Article save success toast visible after reload
- Playwright: Vuetify input selectors, search index reindex helper, Desk auth login flow

## [1.22.2] — prior

Baseline before KB release line; see git history on `cc-tickets` branch.
