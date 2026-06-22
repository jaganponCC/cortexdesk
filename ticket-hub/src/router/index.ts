import { createRouter, createWebHistory } from "vue-router";

import { getBoot } from "@/api/frappe";
import { PRODUCT_NAME } from "@/constants/product";

import HelpdeskEmbed from "@/components/HelpdeskEmbed.vue";

import TicketListView from "@/views/TicketListView.vue";

import TicketDetailView from "@/views/TicketDetailView.vue";

import TicketCreateView from "@/views/TicketCreateView.vue";

import DashboardView from "@/views/DashboardView.vue";

import SearchView from "@/views/SearchView.vue";

import NotificationsView from "@/views/NotificationsView.vue";

import ContactsView from "@/views/ContactsView.vue";

import KnowledgeBaseView from "@/views/KnowledgeBaseView.vue";

import ArticleView from "@/views/ArticleView.vue";

import CallLogsView from "@/views/CallLogsView.vue";

import WorkspaceView from "@/views/WorkspaceView.vue";

import MembersView from "@/views/MembersView.vue";

import ProjectsView from "@/views/ProjectsView.vue";

import ArchiveView from "@/views/ArchiveView.vue";

import SettingsLayout from "@/views/settings/SettingsLayout.vue";

import SettingsProfile from "@/views/settings/SettingsProfile.vue";

import SettingsGeneral from "@/views/settings/SettingsGeneral.vue";

import SettingsTicketStatuses from "@/views/settings/SettingsTicketStatuses.vue";
import SettingsTicketPriorities from "@/views/settings/SettingsTicketPriorities.vue";
import SettingsTicketTypes from "@/views/settings/SettingsTicketTypes.vue";
import SettingsTicketFormFields from "@/views/settings/SettingsTicketFormFields.vue";
import SettingsTicketBuiltinFields from "@/views/settings/SettingsTicketBuiltinFields.vue";

import SettingsAgents from "@/views/settings/SettingsAgents.vue";

import SettingsSavedReplies from "@/views/settings/SettingsSavedReplies.vue";

import SettingsInviteAgents from "@/views/settings/SettingsInviteAgents.vue";

import SettingsSla from "@/views/settings/SettingsSla.vue";

import SettingsSlaEscalation from "@/views/settings/SettingsSlaEscalation.vue";

import SettingsHolidays from "@/views/settings/SettingsHolidays.vue";

import SettingsAssignmentRules from "@/views/settings/SettingsAssignmentRules.vue";
import SettingsTicketWebhooks from "@/views/settings/SettingsTicketWebhooks.vue";
import SettingsTicketAutomations from "@/views/settings/SettingsTicketAutomations.vue";
import SettingsOrganizationProfile from "@/views/settings/SettingsOrganizationProfile.vue";
import SettingsMemberRoles from "@/views/settings/SettingsMemberRoles.vue";
import SettingsMemberProfileFields from "@/views/settings/SettingsMemberProfileFields.vue";

import SettingsFieldDependencies from "@/views/settings/SettingsFieldDependencies.vue";

import SettingsEmailAccounts from "@/views/settings/SettingsEmailAccounts.vue";

import SettingsEmailNotifications from "@/views/settings/SettingsEmailNotifications.vue";

import SettingsTelephony from "@/views/settings/SettingsTelephony.vue";

import SettingsTeams from "@/views/settings/SettingsTeams.vue";

import PortalLayout from "@/views/portal/PortalLayout.vue";
import PortalTicketListView from "@/views/portal/PortalTicketListView.vue";
import PortalTicketDetailView from "@/views/portal/PortalTicketDetailView.vue";
import PortalTicketCreateView from "@/views/portal/PortalTicketCreateView.vue";
import PortalKnowledgeBaseView from "@/views/portal/PortalKnowledgeBaseView.vue";
import PortalKbArticleView from "@/views/portal/PortalKbArticleView.vue";

import { useWorkspaceStore } from "@/stores/workspace";



const LOGIN_PAGE = "/login";



const router = createRouter({

  history: createWebHistory("/ticket_hub/"),

  routes: [

    { path: "/home", redirect: "/" },

    {

      path: "/",

      name: "tickets",

      component: TicketListView,

      meta: { title: "Tickets" },

    },

    {

      path: "/tickets/new",

      name: "ticket-create",

      component: TicketCreateView,

      meta: { title: "New ticket" },

    },

    {

      path: "/tickets/new/:templateId",

      name: "ticket-create-template",

      component: TicketCreateView,

      meta: { title: "New ticket" },

    },

    {

      path: "/tickets/:id",

      name: "ticket-detail",

      component: TicketDetailView,

      meta: { title: "Ticket" },

      props: true,

    },

    {

      path: "/dashboard",

      name: "dashboard",

      component: DashboardView,

      meta: { title: "Dashboard" },

    },

    {

      path: "/search",

      name: "search",

      component: SearchView,

      meta: { title: "Search" },

    },

    {

      path: "/notifications",

      name: "notifications",

      component: NotificationsView,

      meta: { title: "Notifications" },

    },

    {

      path: "/contacts",

      name: "contacts",

      component: ContactsView,

      meta: { title: "Contacts" },

    },

    {

      path: "/kb",

      name: "kb",

      component: KnowledgeBaseView,

      meta: { title: "Knowledge base" },

    },

    {

      path: "/kb/articles/:id",

      name: "kb-article",

      component: ArticleView,

      meta: { title: "Article" },

    },

    {

      path: "/kb/new/:id",

      name: "kb-new-article",

      component: ArticleView,

      meta: { title: "New article" },

    },

    {

      path: "/kb/category/:id",

      name: "kb-category",

      component: KnowledgeBaseView,

      meta: { title: "Category" },

    },

    {

      path: "/call-logs",

      name: "call-logs",

      component: CallLogsView,

      meta: { title: "Call logs" },

    },

    {

      path: "/workspace",

      name: "workspace",

      component: WorkspaceView,

      meta: { title: "Workspace", requiresWorkspaceAccess: true },

    },

    {

      path: "/organisations",

      redirect: "/workspace",

    },

    {

      path: "/members",

      name: "members",

      component: MembersView,

      meta: { title: "Members" },

    },

    {

      path: "/projects",

      name: "projects",

      component: ProjectsView,

      meta: { title: "Projects" },

    },

    {

      path: "/archive",

      name: "archive",

      component: ArchiveView,

      meta: { title: "Archive", requiresArchiveAccess: true },

    },

    {

      path: "/portal",

      component: PortalLayout,

      children: [

        { path: "", redirect: "/portal/tickets" },

        {

          path: "tickets",

          name: "portal-tickets",

          component: PortalTicketListView,

          meta: { title: "My tickets" },

        },

        {

          path: "tickets/new",

          name: "portal-ticket-new",

          component: PortalTicketCreateView,

          meta: { title: "New ticket" },

        },

        {

          path: "tickets/:id",

          name: "portal-ticket-detail",

          component: PortalTicketDetailView,

          meta: { title: "Ticket" },

        },

        {

          path: "kb",

          name: "portal-kb",

          component: PortalKnowledgeBaseView,

          meta: { title: "Knowledge base" },

        },

        {

          path: "kb/category/:id",

          name: "portal-kb-category",

          component: PortalKnowledgeBaseView,

          meta: { title: "Knowledge base" },

        },

        {

          path: "kb/articles/:id",

          name: "portal-kb-article",

          component: PortalKbArticleView,

          meta: { title: "Article" },

        },

      ],

    },

    {

      path: "/settings",

      component: SettingsLayout,

      meta: { title: "Settings" },

      children: [

        { path: "", redirect: "/settings/profile" },

        { path: "profile", name: "settings-profile", component: SettingsProfile },

        { path: "general", name: "settings-general", component: SettingsGeneral },

        { path: "organisation", name: "settings-organisation", component: SettingsOrganizationProfile },

        { path: "member-roles", name: "settings-member-roles", component: SettingsMemberRoles },

        { path: "member-profile-fields", name: "settings-member-profile-fields", component: SettingsMemberProfileFields },

        { path: "statuses", name: "settings-statuses", component: SettingsTicketStatuses },

        { path: "priorities", name: "settings-priorities", component: SettingsTicketPriorities },

        { path: "ticket-types", name: "settings-ticket-types", component: SettingsTicketTypes },

        { path: "ticket-form-fields", name: "settings-ticket-form-fields", component: SettingsTicketFormFields },

        { path: "issue-fields", name: "settings-issue-fields", component: SettingsTicketBuiltinFields },

        { path: "agents", name: "settings-agents", component: SettingsAgents },

        { path: "invite", name: "settings-invite", component: SettingsInviteAgents },

        { path: "saved-replies", name: "settings-saved-replies", component: SettingsSavedReplies },

        { path: "teams", name: "settings-teams", component: SettingsTeams },

        { path: "sla", name: "settings-sla", component: SettingsSla },

        { path: "sla-escalation", name: "settings-sla-escalation", component: SettingsSlaEscalation },

        { path: "holidays", name: "settings-holidays", component: SettingsHolidays },

        { path: "assignment-rules", name: "settings-assignment-rules", component: SettingsAssignmentRules },

        { path: "webhooks", name: "settings-webhooks", component: SettingsTicketWebhooks },

        { path: "automations", name: "settings-automations", component: SettingsTicketAutomations },

        { path: "field-dependencies", name: "settings-field-dependencies", component: SettingsFieldDependencies },

        { path: "email-accounts", name: "settings-email-accounts", component: SettingsEmailAccounts },

        { path: "email-notifications", name: "settings-email-notifications", component: SettingsEmailNotifications },

        { path: "telephony", name: "settings-telephony", component: SettingsTelephony },

      ],

    },

    {

      path: "/:pathMatch(.*)*",

      redirect: "/",

    },

  ],

});



function loginRedirectTarget(path: string) {
  const cleanPath = path.split("#")[0] || "/";
  const suffix =
    !cleanPath || cleanPath === "/"
      ? "/"
      : cleanPath.startsWith("/")
        ? cleanPath
        : `/${cleanPath}`;
  return `${LOGIN_PAGE}?redirect-to=${encodeURIComponent(`/ticket_hub${suffix}`)}`;
}



router.beforeEach(async (to) => {

  const user = getBoot().session_user;

  if (!user || user === "Guest") {

    window.location.assign(loginRedirectTarget(to.fullPath));

    return false;

  }



  if (!to.meta.requiresWorkspaceAccess && !to.meta.requiresArchiveAccess) return true;



  const ws = useWorkspaceStore();

  if (!ws.context) await ws.fetchContext();



  const ctx = ws.context;

  if (!ctx) return true;



  if (to.meta.requiresArchiveAccess) {
    const allowed =
      !!ctx.can_manage_projects ||
      ctx.can_access_organisations_nav ||
      (ctx.is_platform_admin && !ctx.can_access_organisations_nav);
    if (!allowed) return { name: "tickets" };
    return true;
  }



  const allowed =

    ctx.can_access_organisations_nav ||

    (ctx.is_platform_admin && !ctx.can_access_organisations_nav);



  if (!allowed) return { name: "tickets" };

  return true;

});



router.afterEach((to) => {
  const page = to.meta.title as string | undefined;
  document.title = page ? `${page} · ${PRODUCT_NAME}` : PRODUCT_NAME;
});



export default router;

