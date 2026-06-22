import LucideBookOpen from "~icons/lucide/book-open";
import LucideContact2 from "~icons/lucide/contact-2";
import LucideTicket from "~icons/lucide/ticket";
import LucideLayoutDashboard from "~icons/lucide/layout-dashboard";
import PhoneIcon from "../icons/PhoneIcon.vue";
import LucideHome from "~icons/lucide/home";
import LucideBuilding2 from "~icons/lucide/building-2";
import LucideFolderKanban from "~icons/lucide/folder-kanban";
import { __ } from "@/translation";

/** Frappe Administrator only — not included in default agent sidebar. */
export const organisationsSidebarItem = {
  label: __("Organisations"),
  icon: LucideBuilding2,
  to: "Organizations",
};

const HIDDEN_AGENT_SIDEBAR_ROUTES = new Set([
  "AgentKnowledgeBase",
  "ContactList",
]);

const agentPortalSidebarOptionsBase = [
  {
    label: __("Home"),
    icon: LucideHome,
    to: "Home",
  },
  {
    label: __("Dashboard"),
    icon: LucideLayoutDashboard,
    to: "Dashboard",
  },
  {
    label: __("Tickets"),
    icon: LucideTicket,
    to: "TicketsAgent",
  },
  {
    label: __("Projects"),
    icon: LucideFolderKanban,
    to: "Projects",
  },
  {
    label: __("Knowledge Base"),
    icon: LucideBookOpen,
    to: "AgentKnowledgeBase",
  },
  {
    label: __("Contacts"),
    icon: LucideContact2,
    to: "ContactList",
  },
  {
    label: __("Call Logs"),
    icon: PhoneIcon,
    to: "CallLogs",
  },
];

/** Agent sidebar links; Organisations only when `includeOrganisations` (Administrator). */
export function getAgentPortalSidebarOptions(includeOrganisations: boolean) {
  let items = agentPortalSidebarOptionsBase.filter(
    (item) => !HIDDEN_AGENT_SIDEBAR_ROUTES.has(item.to)
  );
  if (!includeOrganisations) {
    return [...items];
  }
  items = [...items];
  const ticketsIndex = items.findIndex((i) => i.to === "TicketsAgent");
  items.splice(ticketsIndex + 1, 0, organisationsSidebarItem);
  return items;
}

export const customerPortalSidebarOptions = [
  {
    label: __("Tickets"),
    icon: LucideTicket,
    to: "TicketsCustomer",
  },
  {
    label: __("Knowledge Base"),
    icon: LucideBookOpen,
    to: "CustomerKnowledgeBase",
  },
];
