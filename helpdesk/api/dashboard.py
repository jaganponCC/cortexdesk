import operator
from functools import reduce

import frappe
from frappe import _
from frappe.query_builder import DocType
from frappe.query_builder.functions import Avg, Count, Function, Sum
from frappe.utils import flt
from pypika import Case

from helpdesk.tenant.db_schema import physical_column_exists
from helpdesk.tenant.dashboard_scope import (
    can_access_dashboard,
    get_user_dashboard_ticket_qb_condition,
    user_views_org_wide_dashboard,
)
from helpdesk.tenant.list_filters import get_dashboard_organization
from helpdesk.tenant.session import ensure_agent_workspace, sync_session_organization_from_user
from helpdesk.utils import is_frappe_version

HD_TICKET = "HD Ticket"

COUNT_NAME = (
    {"COUNT": "name", "as": "count"}
    if is_frappe_version("16", above=True)
    else "count(name) as count"
)

COUNT_DESC = "count desc"


@frappe.whitelist()
def get_dashboard_data(
    dashboard_type: str, filters: dict[str, any] = None
) -> list[dict[str, any]] | None:
    """
    Get dashboard data based on the type and date range.
    """
    user = frappe.session.user
    if isinstance(filters, str):
        filters = frappe.parse_json(filters)
    filters = filters or {}
    sync_session_organization_from_user(user)
    ensure_agent_workspace(user)

    if not can_access_dashboard(user):
        frappe.throw(
            _("You are not permitted to access this resource."),
            frappe.PermissionError,
        )

    active_org = get_dashboard_organization(user)
    org_wide = user_views_org_wide_dashboard(user, active_org)

    if not org_wide and filters.get("team"):
        frappe.throw(
            _("You are not allowed to view this dashboard data."),
            frappe.PermissionError,
        )

    from_date = filters.get("from_date") if filters else None
    to_date = filters.get("to_date") if filters else None
    team = filters.get("team") if filters else None
    agent = filters.get("agent") if filters else None

    if agent == "@me":
        agent = frappe.session.user

    if not org_wide:
        if agent and agent not in (user, None):
            frappe.throw(
                _("You are not allowed to view this dashboard data."),
                frappe.PermissionError,
            )
        agent = None
        team = None

    if not from_date:
        from_date = frappe.utils.add_days(frappe.utils.nowdate(), -30)
    if not to_date:
        to_date = frappe.utils.nowdate()

    _filters = frappe._dict(
        from_date=from_date,
        to_date=to_date,
        team=team,
        agent=agent,
        scope_to_user=not org_wide,
        user=user,
    )

    dashboard = HelpdeskDashboard(_filters)

    if dashboard_type == "number_card":
        return dashboard.get_number_card_data()
    elif dashboard_type == "master":
        return get_master_dashboard_data(dashboard)
    elif dashboard_type == "trend":
        return dashboard.get_trend_data()


@frappe.whitelist()
def get_dashboard_overview(filters: dict[str, any] | str | None = None) -> dict[str, any]:
    """Freshdesk-style snapshot KPIs and unresolved ticket charts."""
    user = frappe.session.user
    if isinstance(filters, str):
        filters = frappe.parse_json(filters)
    filters = filters or {}
    sync_session_organization_from_user(user)
    ensure_agent_workspace(user)

    if not can_access_dashboard(user):
        frappe.throw(
            _("You are not permitted to access this resource."),
            frappe.PermissionError,
        )

    active_org = get_dashboard_organization(user)
    org_wide = user_views_org_wide_dashboard(user, active_org)

    agent = filters.get("agent")
    if agent == "@me":
        agent = user

    if not org_wide:
        if agent and agent not in (user, None):
            frappe.throw(
                _("You are not allowed to view this dashboard data."),
                frappe.PermissionError,
            )
        agent = None

    _filters = frappe._dict(
        from_date=filters.get("from_date") or frappe.utils.today(),
        to_date=filters.get("to_date") or frappe.utils.today(),
        team=None,
        agent=agent,
        scope_to_user=not org_wide,
        user=user,
    )
    dashboard = HelpdeskDashboard(_filters)
    return dashboard.get_overview_data()


@frappe.whitelist()
def get_csat_analytics(filters: dict[str, any] | str | None = None) -> dict[str, any]:
    """CSAT breakdown by team/type, response rate, and low-score tickets."""
    user = frappe.session.user
    if isinstance(filters, str):
        filters = frappe.parse_json(filters)
    filters = filters or {}
    sync_session_organization_from_user(user)
    ensure_agent_workspace(user)

    if not can_access_dashboard(user):
        frappe.throw(
            _("You are not permitted to access this resource."),
            frappe.PermissionError,
        )

    active_org = get_dashboard_organization(user)
    org_wide = user_views_org_wide_dashboard(user, active_org)

    agent = filters.get("agent")
    if agent == "@me":
        agent = user

    if not org_wide:
        if agent and agent not in (user, None):
            frappe.throw(
                _("You are not allowed to view this dashboard data."),
                frappe.PermissionError,
            )
        agent = None

    from_date = filters.get("from_date") or frappe.utils.add_days(
        frappe.utils.nowdate(), -30
    )
    to_date = filters.get("to_date") or frappe.utils.nowdate()

    _filters = frappe._dict(
        from_date=from_date,
        to_date=to_date,
        team=filters.get("team"),
        agent=agent,
        scope_to_user=not org_wide,
        user=user,
    )
    dashboard = HelpdeskDashboard(_filters)
    return dashboard.get_csat_analytics_data()


@frappe.whitelist()
def get_platform_dashboard_overview(filters: dict[str, any] | str | None = None) -> dict[str, any]:
    """Cross-tenant dashboard for Frappe Administrator only."""
    from helpdesk.tenant.session import is_global_administrator

    user = frappe.session.user
    if not is_global_administrator(user):
        frappe.throw(
            _("Only the Frappe Administrator may view the platform dashboard."),
            frappe.PermissionError,
        )

    if isinstance(filters, str):
        filters = frappe.parse_json(filters)
    filters = filters or {}

    if not can_access_dashboard(user):
        frappe.throw(
            _("You are not permitted to access this resource."),
            frappe.PermissionError,
        )

    orgs = frappe.get_all("CC Organization", filters={"active": 1}, pluck="name")
    from_date = filters.get("from_date") or frappe.utils.add_days(
        frappe.utils.nowdate(), -30
    )
    to_date = filters.get("to_date") or frappe.utils.nowdate()

    _filters = frappe._dict(
        from_date=from_date,
        to_date=to_date,
        platform_scope=True,
        organizations=orgs,
        scope_to_user=False,
        user=user,
    )
    dashboard = HelpdeskDashboard(_filters)
    overview = dashboard.get_overview_data()
    overview["org_breakdown"] = dashboard.get_platform_org_breakdown()
    overview["organization_count"] = len(orgs)
    overview["scope"] = "platform"
    return overview


class HelpdeskDashboard:
    def __init__(self, filters):
        self.filters = filters
        self.from_date = filters.get("from_date")
        self.to_date = filters.get("to_date")
        self.team = filters.get("team")
        self.agent = filters.get("agent")
        self.scope_to_user = bool(filters.get("scope_to_user"))
        self.user = filters.get("user") or frappe.session.user

        self.ticket = DocType("HD Ticket")
        self.qb_conds = self._get_conditions()
        self.combined_cond = (
            reduce(operator.and_, self.qb_conds) if self.qb_conds else None
        )

        self.diff = frappe.utils.date_diff(self.to_date, self.from_date)
        if self.diff == 0:
            self.diff = 1
        self.prev_from_date = frappe.utils.add_days(self.from_date, -self.diff)
        self.to_date_next = frappe.utils.add_days(self.to_date, 1)

        self.open_statuses = self._status_names_for_category("Open")
        self.resolved_statuses = self._status_names_for_category("Resolved")

    def _status_names_for_category(self, category: str) -> list[str]:
        filters: dict = {"category": category, "enabled": 1}
        or_filters = None
        if physical_column_exists("HD Ticket Status", "cc_organization"):
            org = get_dashboard_organization()
            if org:
                or_filters = [
                    ["cc_organization", "is", "not set"],
                    ["cc_organization", "=", org],
                ]
        names = frappe.get_all(
            "HD Ticket Status",
            filters=filters,
            or_filters=or_filters,
            pluck="name",
        )
        if names:
            return names
        fallbacks = {
            "Open": ["Open", "In Progress"],
            "Resolved": ["Resolved", "Closed"],
        }
        return [
            name
            for name in fallbacks.get(category, [])
            if frappe.db.exists("HD Ticket Status", name)
        ]

    def _ticket_status_in(self, statuses: list[str]):
        if statuses:
            return self.ticket.status.isin(statuses)
        return self.ticket.name.isnull()

    def _get_conditions(self):
        conds = []
        has_org_column = physical_column_exists("HD Ticket", "cc_organization")
        if has_org_column:
            if self.filters.get("platform_scope") and self.filters.get("organizations"):
                orgs = self.filters.get("organizations") or []
                if orgs:
                    conds.append(self.ticket.cc_organization.isin(orgs))
                else:
                    conds.append(self.ticket.name.isnull())
            else:
                org = get_dashboard_organization()
                if org:
                    conds.append(self.ticket.cc_organization == org)
                else:
                    conds.append(self.ticket.name.isnull())
        elif not self.filters.get("platform_scope"):
            conds.append(self.ticket.name.isnull())
        if self.team:
            conds.append(self.ticket.agent_group == self.team)
        if self.agent:
            conds.append(
                Function(
                    "JSON_SEARCH", self.ticket._assign, "one", self.agent
                ).isnotnull()
            )
        elif self.scope_to_user and not self.filters.get("platform_scope"):
            org = get_dashboard_organization()
            if org:
                conds.append(
                    get_user_dashboard_ticket_qb_condition(self.ticket, self.user, org)
                )
        return conds

    def _get_case(self, start, end, value, func, extra_cond=None):
        cond = (self.ticket.creation >= start) & (self.ticket.creation < end)
        if extra_cond:
            cond = cond & extra_cond
        if self.combined_cond:
            cond = cond & self.combined_cond

        return func(Case().when(cond, value).else_(None))

    def get_metric_data(self, value, func, extra_cond=None):
        current_expr = self._get_case(
            self.from_date, self.to_date_next, value, func, extra_cond
        )
        prev_expr = self._get_case(
            self.prev_from_date, self.from_date, value, func, extra_cond
        )

        query = frappe.qb.from_(self.ticket).select(
            current_expr.as_("current"), prev_expr.as_("prev")
        )
        result = query.run(as_dict=True)
        return result[0].current or 0, result[0].prev or 0

    def get_number_card_data(self):
        return [
            self.get_ticket_count(),
            self.get_sla_fulfilled_count(),
            self.get_high_priority_ticket_count(),
            self.get_close_to_deadline_count(),
            self.get_sla_breached_count(),
            self.get_overdue_tickets_count(),
            self.get_time_logged_hours(),
            self.get_avg_feedback_score(),
            self.get_feedback_response_count(),
        ]

    def _count_snapshot(self, extra_cond=None) -> int:
        cond = self.combined_cond
        if extra_cond is not None:
            cond = cond & extra_cond if cond is not None else extra_cond
        query = frappe.qb.from_(self.ticket).select(Count(self.ticket.name))
        if cond is not None:
            query = query.where(cond)
        result = query.run()
        return int(result[0][0] or 0)

    def _unresolved_cond(self):
        return self.ticket.status_category != "Resolved"

    def _unassigned_cond(self):
        return (
            self.ticket._assign.isnull()
            | (self.ticket._assign == "")
            | (self.ticket._assign == "[]")
        )

    def _watching_cond(self):
        if not physical_column_exists("HD Ticket", "notification_watchers"):
            return self.ticket.name.isnull()
        return Function(
            "JSON_SEARCH", self.ticket.notification_watchers, "one", self.user
        ).isnotnull()

    def get_overview_data(self) -> dict[str, any]:
        today = frappe.utils.today()
        has_due_date = physical_column_exists("HD Ticket", "due_date")
        has_watchers = physical_column_exists("HD Ticket", "notification_watchers")

        due_today_cond = None
        if has_due_date:
            due_today_cond = (self.ticket.due_date == today) & self._unresolved_cond()

        kpis = [
            {
                "key": "due_today",
                "title": _("Tickets due today"),
                "value": self._count_snapshot(due_today_cond) if due_today_cond else 0,
            },
            {
                "key": "open",
                "title": _("Open tickets"),
                "value": self._count_snapshot(self.ticket.status_category == "Open"),
            },
            {
                "key": "on_hold",
                "title": _("On hold"),
                "value": self._count_snapshot(self.ticket.status_category == "Paused"),
            },
            {
                "key": "unassigned",
                "title": _("Unassigned"),
                "value": self._count_snapshot(
                    self._unresolved_cond() & self._unassigned_cond()
                ),
            },
            {
                "key": "watching",
                "title": _("Tickets I'm watching"),
                "value": self._count_snapshot(self._watching_cond())
                if has_watchers
                else 0,
            },
        ]

        base = self._overview_chart_base_cond()
        status_rows = self._group_count_rows("status", "status", base)
        type_rows = self._group_count_rows("ticket_type", "category", base)
        priority_rows = self._group_count_rows("priority", "priority", base)

        for row in type_rows:
            if not row.get("category"):
                row["category"] = _("Uncategorized")

        charts = [
            get_donut_chart_config(
                status_rows,
                _("Unresolved by status"),
                _("Open and on-hold tickets grouped by status"),
                "status",
                "count",
            ),
            get_horizontal_bar_chart_config(
                type_rows,
                _("Tickets by category"),
                _("Unresolved tickets grouped by type"),
                "category",
                "count",
            ),
            get_donut_chart_config(
                priority_rows,
                _("Unresolved by priority"),
                _("Open and on-hold tickets grouped by priority"),
                "priority",
                "count",
            ),
        ]

        return {"kpis": kpis, "charts": charts}

    def get_platform_org_breakdown(self) -> list[dict]:
        """Ticket counts per organisation for platform dashboard."""
        orgs = self.filters.get("organizations") or []
        if not orgs:
            return []

        org_labels = {
            row.name: row.organization_name or row.name
            for row in frappe.get_all(
                "CC Organization",
                filters={"name": ["in", orgs]},
                fields=["name", "organization_name"],
            )
        }

        query = (
            frappe.qb.from_(self.ticket)
            .select(
                self.ticket.cc_organization,
                Count(self.ticket.name).as_("total"),
            )
            .where(self.combined_cond)
            .groupby(self.ticket.cc_organization)
            .orderby(self.ticket.cc_organization)
        )
        grouped = {row[0]: int(row[1] or 0) for row in query.run()}

        open_query = (
            frappe.qb.from_(self.ticket)
            .select(
                self.ticket.cc_organization,
                Count(self.ticket.name).as_("open_count"),
            )
            .where(self.combined_cond & (self.ticket.status_category == "Open"))
            .groupby(self.ticket.cc_organization)
        )
        open_grouped = {row[0]: int(row[1] or 0) for row in open_query.run()}

        rows = []
        for org in sorted(orgs):
            rows.append(
                {
                    "organization": org,
                    "organization_name": org_labels.get(org, org),
                    "total": grouped.get(org, 0),
                    "open": open_grouped.get(org, 0),
                }
            )
        return rows

    def _overview_chart_base_cond(self):
        cond = self._unresolved_cond()
        if self.combined_cond is not None:
            cond = cond & self.combined_cond
        return cond

    def _group_count_rows(
        self, fieldname: str, label_key: str, base_cond
    ) -> list[dict[str, any]]:
        field = getattr(self.ticket, fieldname)
        query = (
            frappe.qb.from_(self.ticket)
            .select(field.as_(label_key), Count(self.ticket.name).as_("count"))
            .where(base_cond)
            .groupby(field)
            .orderby(Count(self.ticket.name), order=frappe.qb.desc)
        )
        return query.run(as_dict=True)

    def get_ticket_count(self):
        current, prev = self.get_metric_data(self.ticket.name, Count)
        delta = ((current - prev) / prev * 100) if prev else 0

        return {
            "title": _("Tickets"),
            "value": current,
            "delta": delta,
            "deltaSuffix": "%",
            "negativeIsBetter": True,
            "tooltip": _("Total number of tickets created"),
        }

    def get_sla_fulfilled_count(self):
        extra_cond = self.ticket.agreement_status == "Fulfilled"
        current_fulfilled, prev_fulfilled = self.get_metric_data(
            self.ticket.name, Count, extra_cond
        )

        status_cond = (
            self.ticket.status.isin(self.resolved_statuses)
            if self.resolved_statuses
            else None
        )
        current_total, prev_total = self.get_metric_data(
            self.ticket.name, Count, status_cond
        )

        current_pct = (current_fulfilled / current_total * 100) if current_total else 0
        prev_pct = (prev_fulfilled / prev_total * 100) if prev_total else 0

        return {
            "title": _("% SLA Fulfilled"),
            "value": current_pct,
            "suffix": "%",
            "delta": current_pct - prev_pct,
            "deltaSuffix": "%",
            "tooltip": _("% of tickets created that were resolved within SLA"),
        }

    def get_high_priority_ticket_count(self):
        high_priorities = frappe.get_all(
            "HD Ticket Priority",
            filters={"name": ["in", ["High", "Urgent"]]},
            pluck="name",
        ) or ["High", "Urgent"]
        open_cond = (
            self.ticket.status.isin(self.open_statuses)
            if self.open_statuses
            else None
        )
        priority_cond = self.ticket.priority.isin(high_priorities)
        extra_cond = priority_cond
        if open_cond is not None:
            extra_cond = extra_cond & open_cond
        current, prev = self.get_metric_data(self.ticket.name, Count, extra_cond)

        return {
            "title": _("High Priority Tickets"),
            "value": current,
            "delta": current - prev,
            "deltaSuffix": "",
            "negativeIsBetter": True,
            "tooltip": _("Open tickets marked High or Urgent priority"),
        }

    def get_close_to_deadline_count(self):
        """Open tickets with SLA response or resolution due within 24 hours."""
        now = frappe.utils.now_datetime()
        soon = frappe.utils.add_to_date(now, hours=24)
        open_cond = (
            self.ticket.status.isin(self.open_statuses)
            if self.open_statuses
            else None
        )
        deadline_cond = (
            (
                (self.ticket.response_by.isnotnull())
                & (self.ticket.response_by >= now)
                & (self.ticket.response_by <= soon)
            )
            | (
                (self.ticket.resolution_by.isnotnull())
                & (self.ticket.resolution_by >= now)
                & (self.ticket.resolution_by <= soon)
            )
        ) & (self.ticket.agreement_status != "Fulfilled")
        extra_cond = deadline_cond
        if open_cond is not None:
            extra_cond = extra_cond & open_cond
        current, prev = self.get_metric_data(self.ticket.name, Count, extra_cond)

        return {
            "title": _("Close to Deadline"),
            "value": current,
            "delta": current - prev,
            "deltaSuffix": "",
            "negativeIsBetter": True,
            "tooltip": _("Open tickets approaching SLA response or resolution deadline"),
        }

    def get_sla_breached_count(self):
        """Open tickets where SLA agreement failed or deadlines have passed."""
        now = frappe.utils.now_datetime()
        open_cond = (
            self.ticket.status.isin(self.open_statuses)
            if self.open_statuses
            else None
        )
        breach_cond = (self.ticket.agreement_status == "Failed") | (
            (self.ticket.resolution_by.isnotnull()) & (self.ticket.resolution_by < now)
        )
        extra_cond = breach_cond
        if open_cond is not None:
            extra_cond = extra_cond & open_cond
        current, prev = self.get_metric_data(self.ticket.name, Count, extra_cond)

        return {
            "title": _("SLA Breached"),
            "value": current,
            "delta": current - prev,
            "deltaSuffix": "",
            "negativeIsBetter": True,
            "tooltip": _("Open tickets with failed SLA or past resolution deadline"),
        }

    def get_overdue_tickets_count(self):
        """Open tickets past due_date."""
        if not physical_column_exists("HD Ticket", "due_date"):
            return {
                "title": _("Overdue Tickets"),
                "value": 0,
                "delta": 0,
                "deltaSuffix": "",
                "negativeIsBetter": True,
                "tooltip": _("Open tickets past their due date"),
            }

        today = frappe.utils.today()
        open_cond = (
            self.ticket.status.isin(self.open_statuses)
            if self.open_statuses
            else None
        )
        overdue_cond = (self.ticket.due_date.isnotnull()) & (self.ticket.due_date < today)
        extra_cond = overdue_cond
        if open_cond is not None:
            extra_cond = extra_cond & open_cond
        current, prev = self.get_metric_data(self.ticket.name, Count, extra_cond)

        return {
            "title": _("Overdue Tickets"),
            "value": current,
            "delta": current - prev,
            "deltaSuffix": "",
            "negativeIsBetter": True,
            "tooltip": _("Open tickets past their due date"),
        }

    def get_time_logged_hours(self):
        """Total hours logged on tickets in the selected period."""
        if not physical_column_exists("HD Ticket Time Log", "hours"):
            return {
                "title": _("Time Logged"),
                "value": 0,
                "suffix": " h",
                "delta": 0,
                "deltaSuffix": " h",
                "negativeIsBetter": False,
                "tooltip": _("Total hours logged on tickets in this period"),
            }

        TimeLog = DocType("HD Ticket Time Log")

        def _sum_hours(date_from, date_to, end_exclusive=False):
            cond = TimeLog.logged_on >= date_from
            if end_exclusive:
                cond = cond & (TimeLog.logged_on < date_to)
            else:
                cond = cond & (TimeLog.logged_on <= date_to)
            if self.combined_cond is not None:
                ticket_subquery = (
                    frappe.qb.from_(self.ticket)
                    .select(self.ticket.name)
                    .where(self.combined_cond)
                )
                cond = cond & TimeLog.ticket.isin(ticket_subquery)
            result = (
                frappe.qb.from_(TimeLog)
                .select(Sum(TimeLog.hours))
                .where(cond)
                .run()
            )
            return flt(result[0][0]) if result and result[0][0] is not None else 0

        current = _sum_hours(self.from_date, self.to_date)
        prev = _sum_hours(self.prev_from_date, self.from_date, end_exclusive=True)

        return {
            "title": _("Time Logged"),
            "value": round(current, 1),
            "suffix": " h",
            "delta": round(current - prev, 1),
            "deltaSuffix": " h",
            "negativeIsBetter": False,
            "tooltip": _("Total hours logged on tickets in this period"),
        }

    def get_avg_resolution_time(self):
        extra_cond = (
            self.ticket.status.isin(self.resolved_statuses)
            if self.resolved_statuses
            else None
        )
        value_expr = Function("CEIL", self.ticket.resolution_time / 86400)
        current, prev = self.get_metric_data(value_expr, Avg, extra_cond)

        return {
            "title": _("Avg. Resolution"),
            "value": current,
            "suffix": " " + _("days"),
            "delta": current - prev,
            "deltaSuffix": " " + _("days"),
            "negativeIsBetter": True,
            "tooltip": _("Avg. time taken to resolve a ticket"),
        }

    def get_avg_feedback_score(self):
        extra_cond = self.ticket.feedback_rating > 0
        current, prev = self.get_metric_data(
            self.ticket.feedback_rating, Avg, extra_cond
        )

        return {
            "title": _("Avg. Feedback Rating"),
            "value": current * 5,
            "suffix": "/5",
            "delta": (current - prev) * 5,
            "deltaSuffix": " " + _("stars"),
            "tooltip": _("Avg. feedback rating for the tickets resolved"),
        }

    def get_feedback_response_count(self):
        extra_cond = self.ticket.feedback_rating > 0
        current, prev = self.get_metric_data(self.ticket.name, Count, extra_cond)
        return {
            "title": _("CSAT Responses"),
            "value": current,
            "delta": current - prev,
            "deltaSuffix": "",
            "negativeIsBetter": False,
            "tooltip": _("Tickets with customer feedback in this period"),
        }

    def get_csat_distribution_chart(self):
        base_cond = (
            (self.ticket.creation >= self.from_date)
            & (self.ticket.creation < self.to_date_next)
            & (self.ticket.feedback_rating > 0)
        )
        if self.combined_cond:
            base_cond = base_cond & self.combined_cond

        result = (
            frappe.qb.from_(self.ticket)
            .select(
                Function("ROUND", self.ticket.feedback_rating * 5).as_("stars"),
                Count(self.ticket.name).as_("count"),
            )
            .where(base_cond)
            .groupby(Function("ROUND", self.ticket.feedback_rating * 5))
            .orderby(Function("ROUND", self.ticket.feedback_rating * 5))
            .run(as_dict=True)
        )
        for row in result:
            row["stars"] = f"{int(row['stars'])} stars"

        return get_bar_chart_config(
            result,
            _("CSAT Distribution"),
            _("Customer satisfaction ratings in the selected period"),
            {"key": "stars", "type": "category", "title": _("Rating")},
            _("Tickets"),
            [{"name": "count", "type": "bar"}],
        )

    def _csat_rated_period_cond(self, start, end):
        cond = (
            (self.ticket.creation >= start)
            & (self.ticket.creation < end)
            & (self.ticket.feedback_rating > 0)
        )
        if self.combined_cond:
            cond = cond & self.combined_cond
        return cond

    def _csat_resolved_period_cond(self, start, end):
        cond = (self.ticket.creation >= start) & (self.ticket.creation < end)
        if self.resolved_statuses:
            cond = cond & self._ticket_status_in(self.resolved_statuses)
        if self.combined_cond:
            cond = cond & self.combined_cond
        return cond

    def _csat_period_stats(self, start, end) -> dict[str, float | int]:
        rated_cond = self._csat_rated_period_cond(start, end)
        resolved_cond = self._csat_resolved_period_cond(start, end)

        rated = (
            frappe.qb.from_(self.ticket)
            .select(
                (Avg(self.ticket.feedback_rating) * 5).as_("avg_rating"),
                Count(self.ticket.name).as_("rated_count"),
            )
            .where(rated_cond)
            .run(as_dict=True)
        )
        resolved = (
            frappe.qb.from_(self.ticket)
            .select(Count(self.ticket.name).as_("resolved_count"))
            .where(resolved_cond)
            .run(as_dict=True)
        )

        avg_rating = flt(rated[0].avg_rating) if rated else 0
        rated_count = int(rated[0].rated_count or 0) if rated else 0
        resolved_count = int(resolved[0].resolved_count or 0) if resolved else 0
        response_rate = (
            round(rated_count / resolved_count * 100, 1) if resolved_count else 0
        )

        return {
            "avg_rating": round(avg_rating, 1),
            "rated_count": rated_count,
            "resolved_count": resolved_count,
            "response_rate": response_rate,
        }

    def _csat_group_breakdown(
        self, fieldname: str, label_key: str
    ) -> list[dict[str, any]]:
        field = getattr(self.ticket, fieldname)
        base = self._csat_rated_period_cond(self.from_date, self.to_date_next)
        rows = (
            frappe.qb.from_(self.ticket)
            .select(
                field.as_(label_key),
                (Avg(self.ticket.feedback_rating) * 5).as_("avg_rating"),
                Count(self.ticket.name).as_("count"),
            )
            .where(base)
            .groupby(field)
            .orderby(Avg(self.ticket.feedback_rating), order=frappe.qb.desc)
            .limit(12)
            .run(as_dict=True)
        )
        empty_label = _("No team") if fieldname == "agent_group" else _("Uncategorized")
        for row in rows:
            row["avg_rating"] = round(flt(row.get("avg_rating")), 1)
            if not row.get(label_key):
                row[label_key] = empty_label
        return rows

    def _csat_low_score_tickets(self) -> list[dict[str, any]]:
        base = self._csat_rated_period_cond(self.from_date, self.to_date_next) & (
            self.ticket.feedback_rating <= 0.4
        )
        rows = (
            frappe.qb.from_(self.ticket)
            .select(
                self.ticket.name,
                self.ticket.subject,
                (self.ticket.feedback_rating * 5).as_("stars"),
                self.ticket.modified,
            )
            .where(base)
            .orderby(self.ticket.feedback_rating)
            .limit(10)
            .run(as_dict=True)
        )
        for row in rows:
            row["stars"] = round(flt(row.get("stars")), 1)
        return rows

    def get_csat_analytics_data(self) -> dict[str, any]:
        current = self._csat_period_stats(self.from_date, self.to_date_next)
        prior = self._csat_period_stats(self.prev_from_date, self.from_date)

        by_team = self._csat_group_breakdown("agent_group", "team")
        by_type = self._csat_group_breakdown("ticket_type", "category")

        return {
            "summary": {
                "avg_rating": current["avg_rating"],
                "avg_rating_delta": round(
                    flt(current["avg_rating"]) - flt(prior["avg_rating"]), 1
                ),
                "rated_count": current["rated_count"],
                "rated_count_delta": current["rated_count"] - prior["rated_count"],
                "response_rate": current["response_rate"],
                "response_rate_delta": round(
                    flt(current["response_rate"]) - flt(prior["response_rate"]), 1
                ),
                "resolved_count": current["resolved_count"],
            },
            "by_team": by_team,
            "by_type": by_type,
            "low_scores": self._csat_low_score_tickets(),
        }

    def get_trend_data(self):
        return [
            self.get_ticket_trend_data(),
            self.get_feedback_trend_data(),
        ]

    def get_ticket_trend_data(self):
        open_status = "Open"
        closed_status = "Closed"
        sla_fulfilled_status = "SLA Fulfilled"

        base_cond = (self.ticket.creation > self.from_date) & (
            self.ticket.creation < self.to_date_next
        )
        if self.combined_cond:
            base_cond = base_cond & self.combined_cond

        query = (
            frappe.qb.from_(self.ticket)
            .select(
                Function("DATE", self.ticket.creation).as_("date"),
                Count(
                    Case()
                    .when(self._ticket_status_in(self.open_statuses), self.ticket.name)
                    .else_(None)
                ).as_(open_status),
                Count(
                    Case()
                    .when(
                        self._ticket_status_in(self.resolved_statuses),
                        self.ticket.name,
                    )
                    .else_(None)
                ).as_(closed_status),
                Count(
                    Case()
                    .when(self.ticket.agreement_status == "Fulfilled", self.ticket.name)
                    .else_(None)
                ).as_(sla_fulfilled_status),
            )
            .where(base_cond)
            .groupby(Function("DATE", self.ticket.creation))
            .orderby(Function("DATE", self.ticket.creation))
        )

        result = query.run(as_dict=True)
        avg_tickets = self.get_avg_tickets_per_day()
        subtitle = _("Average tickets per day is around {0}").format(
            "{:.0f}".format(avg_tickets)
        )

        return get_bar_chart_config(
            result,
            _("Ticket Trend"),
            subtitle,
            {"key": "date", "type": "time", "title": "Date", "timeGrain": "day"},
            _("Tickets"),
            [
                {"name": closed_status, "type": "bar"},
                {"name": open_status, "type": "bar"},
                {
                    "name": sla_fulfilled_status,
                    "type": "line",
                    "showDataPoints": True,
                    "axis": "y2",
                },
            ],
            stacked=True,
            y2Axis={"title": "% SLA", "yMin": 0, "yMax": 100},
        )

    def get_feedback_trend_data(self):
        rating = "Rating"
        rated_tickets = "Rated Tickets"

        base_cond = (self.ticket.creation > self.from_date) & (
            self.ticket.creation < self.to_date_next
        )
        if self.combined_cond:
            base_cond = base_cond & self.combined_cond

        query = (
            frappe.qb.from_(self.ticket)
            .select(
                Function("DATE", self.ticket.creation).as_("date"),
                (
                    Avg(
                        Case()
                        .when(
                            self.ticket.feedback_rating > 0, self.ticket.feedback_rating
                        )
                        .else_(None)
                    )
                    * 5
                ).as_(rating),
                Count(
                    Case()
                    .when(self.ticket.feedback_rating > 0, self.ticket.name)
                    .else_(None)
                ).as_(rated_tickets),
            )
            .where(base_cond)
            .groupby(Function("DATE", self.ticket.creation))
            .orderby(Function("DATE", self.ticket.creation))
        )

        result = query.run(as_dict=True)

        # Avg rating query
        avg_query = (
            frappe.qb.from_(self.ticket)
            .select((Avg(self.ticket.feedback_rating) * 5).as_("avg_rating"))
            .where(
                (self.ticket.creation.between(self.from_date, self.to_date_next))
                & (self.ticket.feedback_rating > 0)
            )
        )
        if self.combined_cond:
            avg_query = avg_query.where(self.combined_cond)

        avg_rating_result = avg_query.run(pluck=True)
        avg_rating = (
            avg_rating_result[0] if avg_rating_result and avg_rating_result[0] else 0
        )

        subtitle = _("Average feedback rating per day is around {0} stars").format(
            "{:.1f}".format(avg_rating)
        )

        return get_bar_chart_config(
            result,
            _("Feedback Trend"),
            subtitle,
            {"key": "date", "type": "time", "title": "Date", "timeGrain": "day"},
            _("Rated Tickets"),
            [
                {"name": rated_tickets, "type": "bar"},
                {
                    "name": rating,
                    "type": "line",
                    "showDataPoints": True,
                    "axis": "y2",
                    "color": "#48BB74",
                },
            ],
            y2Axis={"title": _("Rating"), "yMin": 0, "yMax": 5},
        )

    def get_avg_tickets_per_day(self):
        base_cond = (self.ticket.creation > self.from_date) & (
            self.ticket.creation < self.to_date_next
        )
        if self.combined_cond:
            base_cond = base_cond & self.combined_cond

        query = (
            frappe.qb.from_(self.ticket)
            .select(
                Count(self.ticket.name).as_("total_tickets"),
                Function("DATEDIFF", self.to_date_next, self.from_date).as_("days"),
            )
            .where(base_cond)
        )

        result = query.run(as_dict=True)
        total_tickets = result[0].total_tickets or 0
        days = result[0].days or 1
        return total_tickets / days


def get_master_dashboard_data(
    dashboard: HelpdeskDashboard,
) -> list[dict[str, any]]:
    team_data = get_team_chart_data(dashboard)
    ticket_type_data = get_ticket_type_chart_data(dashboard)
    ticket_priority_data = get_ticket_priority_chart_data(dashboard)
    csat_data = dashboard.get_csat_distribution_chart()
    return [team_data, ticket_type_data, ticket_priority_data, csat_data]


def _master_chart_base_condition(dashboard: HelpdeskDashboard):
    cond = (dashboard.ticket.creation >= dashboard.from_date) & (
        dashboard.ticket.creation < dashboard.to_date_next
    )
    if dashboard.combined_cond:
        cond = cond & dashboard.combined_cond
    return cond


def get_team_chart_data(
    dashboard: HelpdeskDashboard,
) -> dict[str, any]:
    """
    Get team chart data for the dashboard.
    """
    ticket = dashboard.ticket
    query = (
        frappe.qb.from_(ticket)
        .select(ticket.agent_group.as_("team"), Count(ticket.name).as_("count"))
        .where(_master_chart_base_condition(dashboard))
        .groupby(ticket.agent_group)
        .orderby(Count(ticket.name), order=frappe.qb.desc)
    )
    result = query.run(as_dict=True)
    for r in result:
        if not r.team:
            r.team = _("No Team")

    if len(result) < 7:
        return get_pie_chart_config(
            result,
            _("Tickets by Team"),
            _("Percentage of total tickets by team"),
            "team",
            "count",
        )
    else:
        return get_bar_chart_config(
            result,
            _("Tickets by Team"),
            _("Total tickets by team"),
            {"key": "team", "type": "category", "title": "Team", "timeGrain": "day"},
            "Tickets",
            [{"name": "count", "type": "bar"}],
        )


def get_ticket_type_chart_data(
    dashboard: HelpdeskDashboard,
) -> dict[str, any]:
    """
    Get ticket type chart data for the dashboard.
    """
    ticket = dashboard.ticket
    query = (
        frappe.qb.from_(ticket)
        .select(ticket.ticket_type.as_("type"), Count(ticket.name).as_("count"))
        .where(_master_chart_base_condition(dashboard))
        .groupby(ticket.ticket_type)
        .orderby(Count(ticket.name), order=frappe.qb.desc)
    )
    result = query.run(as_dict=True)
    # based on length show different chart, if len greater than 5 then show pie chart else bar chart
    if len(result) < 7:
        return get_pie_chart_config(
            result,
            _("Tickets by Type"),
            _("Percentage of total tickets by type"),
            "type",
            "count",
        )
    else:
        return get_bar_chart_config(
            result,
            _("Tickets by Type"),
            _("Total tickets by type"),
            {"key": "type", "type": "category", "title": "Type", "timeGrain": "day"},
            "Tickets",
            [{"name": "count", "type": "bar"}],
        )


def get_ticket_priority_chart_data(
    dashboard: HelpdeskDashboard,
) -> dict[str, any]:
    """
    Get ticket priority chart data for the dashboard.
    """
    ticket = dashboard.ticket
    query = (
        frappe.qb.from_(ticket)
        .select(ticket.priority.as_("priority"), Count(ticket.name).as_("count"))
        .where(_master_chart_base_condition(dashboard))
        .groupby(ticket.priority)
        .orderby(Count(ticket.name), order=frappe.qb.desc)
    )
    result = query.run(as_dict=True)
    # based on length show different chart, if len greater than 5 then show pie chart else bar chart
    if len(result) < 7:
        return get_pie_chart_config(
            result,
            _("Tickets by Priority"),
            _("Percentage of total tickets by priority"),
            "priority",
            "count",
        )
    else:
        return get_bar_chart_config(
            result,
            _("Tickets by Priority"),
            _("Total tickets by priority"),
            {
                "key": "priority",
                "type": "category",
                "title": "Priority",
                "timeGrain": "day",
            },
            "Tickets",
            [{"name": "count", "type": "bar"}],
        )


def get_ticket_channel_chart_data(
    from_date: str, to_date: str, filters: dict[str, any] = None
) -> dict[str, any]:
    """
    Get ticket channel chart data for the dashboard.
    """
    result = frappe.get_all(
        HD_TICKET,
        fields=["via_customer_portal as channel ", COUNT_NAME],
        filters=filters,
        group_by="via_customer_portal",
        order_by="via_customer_portal desc",
    )

    for row in result:
        row.channel = "Portal" if row.channel == 1 else "Email"

    return get_pie_chart_config(
        result,
        _("Tickets by Channel"),
        _("Percentage of total tickets by channel"),
        "channel",
        "count",
    )


OVERVIEW_CHART_COLORS = [
    "#7B61FF",
    "#FF9F43",
    "#36CB00",
    "#FF6B9D",
    "#60A5FA",
    "#94A3B8",
]


def get_pie_chart_config(
    data: list[dict[str, any]],
    title: str,
    subtitle: str,
    category_column: str,
    value_column: str,
) -> dict[str, any]:
    return {
        "type": "pie",
        "data": data,
        "title": title,
        "subtitle": subtitle,
        "categoryColumn": category_column,
        "valueColumn": value_column,
    }


def get_donut_chart_config(
    data: list[dict[str, any]],
    title: str,
    subtitle: str,
    category_column: str,
    value_column: str,
) -> dict[str, any]:
    config = get_pie_chart_config(
        data, title, subtitle, category_column, value_column
    )
    config["type"] = "donut"
    config["colors"] = OVERVIEW_CHART_COLORS
    return config


def get_horizontal_bar_chart_config(
    data: list[dict[str, any]],
    title: str,
    subtitle: str,
    category_column: str,
    value_column: str,
) -> dict[str, any]:
    return {
        "type": "horizontal_bar",
        "data": data,
        "title": title,
        "subtitle": subtitle,
        "categoryColumn": category_column,
        "valueColumn": value_column,
        "colors": OVERVIEW_CHART_COLORS,
    }


def get_bar_chart_config(
    data: list[dict[str, any]],
    title: str,
    subtitle: str,
    x_axis_config: dict[str, any],
    y_axis_title: str,
    series: list,
    **kwargs: dict[str, any],
) -> dict[str, any]:
    return {
        "type": "axis",
        "data": data,
        "title": title,
        "subtitle": subtitle,
        "xAxis": x_axis_config,
        "yAxis": {"title": y_axis_title},
        "series": series,
        **kwargs,
    }
