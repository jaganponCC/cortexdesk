import type { APIRequestContext } from "@playwright/test";
import { callMethod } from "./frappe-api";
import { ensureWorkspace } from "./workspace";

export interface CreationContext {
  projects: { name: string; project_name: string; cc_organization: string }[];
  can_create_ticket: boolean;
  organization_options?: { value: string; label: string }[];
}

export async function getTicketCreationContext(
  request: APIRequestContext,
  origin: string
): Promise<CreationContext> {
  await ensureWorkspace(request, origin);
  return callMethod(request, origin, "helpdesk.api.tenant.get_ticket_creation_context");
}

export async function createTicket(
  request: APIRequestContext,
  origin: string,
  input: {
    subject: string;
    description: string;
    priority?: string;
    ticket_type?: string;
    cc_project?: string;
    cc_organization?: string;
  }
): Promise<string> {
  const ctx = await getTicketCreationContext(request, origin);
  if (!ctx.can_create_ticket || !ctx.projects?.length) {
    throw new Error("Cannot create ticket — no projects or permission denied");
  }
  const project = input.cc_project || ctx.projects[0].name;
  const org =
    input.cc_organization ||
    ctx.projects.find((p) => p.name === project)?.cc_organization ||
    ctx.organization_options?.[0]?.value;

  let ticketType = input.ticket_type;
  if (!ticketType) {
    const types = await callMethod<{ name: string }[]>(
      request,
      origin,
      "frappe.client.get_list",
      {
        doctype: "HD Ticket Type",
        fields: ["name"],
        filters: { disabled: 0 },
        limit_page_length: 1,
        order_by: "name asc",
      }
    );
    ticketType = types?.[0]?.name;
  }

  const doc = await callMethod(
    request,
    origin,
    "helpdesk.helpdesk.doctype.hd_ticket.api.new",
    {
      doc: {
        subject: input.subject,
        description: input.description,
        priority: input.priority || "Medium",
        ticket_type: ticketType,
        cc_project: project,
        cc_organization: org,
      },
    }
  );
  return String(doc.name || doc);
}

export async function getTicket(
  request: APIRequestContext,
  origin: string,
  ticketId: string
) {
  return callMethod(request, origin, "helpdesk.helpdesk.doctype.hd_ticket.api.get_one", {
    name: ticketId,
  });
}

export async function deleteTicket(
  request: APIRequestContext,
  origin: string,
  ticketId: string
) {
  return callMethod(request, origin, "frappe.client.delete", {
    doctype: "HD Ticket",
    name: ticketId,
  });
}

export async function getAssignableAgents(
  request: APIRequestContext,
  origin: string,
  ticketId: string
): Promise<{ name: string; agent_name?: string }[]> {
  return callMethod(request, origin, "helpdesk.api.tenant.get_assignable_agents", {
    ticket_id: ticketId,
  });
}

export async function assignTicket(
  request: APIRequestContext,
  origin: string,
  ticketId: string,
  assignTo: string
) {
  return callMethod(request, origin, "frappe.desk.form.assign_to.add", {
    doctype: "HD Ticket",
    name: ticketId,
    assign_to: [assignTo],
    description: "",
  });
}

export async function unassignTicket(
  request: APIRequestContext,
  origin: string,
  ticketId: string,
  assignees: string[]
) {
  return callMethod(request, origin, "helpdesk.api.doc.remove_assignments", {
    doctype: "HD Ticket",
    name: ticketId,
    assignees,
  });
}

export async function createMemberUser(
  request: APIRequestContext,
  origin: string,
  input: {
    organization: string;
    email: string;
    first_name: string;
    member_role?: string;
    password?: string;
    project?: string;
    phone_country_code?: string;
    phone_number?: string;
    phone_extension?: string;
  }
) {
  return callMethod(request, origin, "helpdesk.api.tenant.create_member_user", {
    organization: input.organization,
    email: input.email,
    first_name: input.first_name,
    member_role: input.member_role || "Customer",
    password: input.password || "admin",
    project: input.project,
    phone_country_code: input.phone_country_code,
    phone_number: input.phone_number,
    phone_extension: input.phone_extension,
  });
}

export async function removeMember(
  request: APIRequestContext,
  origin: string,
  organization: string,
  user: string
) {
  return callMethod(request, origin, "helpdesk.api.tenant.remove_member", {
    organization,
    user,
  });
}

export async function updateOrganizationMember(
  request: APIRequestContext,
  origin: string,
  input: {
    organization: string;
    user: string;
    member_role?: string;
    active?: boolean;
  }
) {
  return callMethod(request, origin, "helpdesk.api.tenant.update_organization_member", {
    organization: input.organization,
    user: input.user,
    member_role: input.member_role,
    active: input.active,
  });
}

export interface LifecycleContext {
  due_date?: string | null;
  weight?: number;
  health_status?: string;
  is_confidential?: number;
  time_estimate?: number;
  tags: string[];
  links: { name: string; target_ticket: string; link_type: string }[];
  time_logs: { name: string; hours: number; note?: string }[];
  time_summary: { time_estimate: number; time_logged: number; time_remaining: number };
}

export async function getLifecycleContext(
  request: APIRequestContext,
  origin: string,
  ticketId: string
): Promise<LifecycleContext> {
  return callMethod(request, origin, "helpdesk.api.ticket_lifecycle.get_lifecycle_context", {
    ticket: ticketId,
  });
}

export async function updateLifecycleFields(
  request: APIRequestContext,
  origin: string,
  ticketId: string,
  fields: Record<string, unknown>
): Promise<LifecycleContext> {
  return callMethod(request, origin, "helpdesk.api.ticket_lifecycle.update_lifecycle_fields", {
    ticket: ticketId,
    fields,
  });
}

export async function addTicketTag(
  request: APIRequestContext,
  origin: string,
  ticketId: string,
  tag: string
) {
  return callMethod(request, origin, "helpdesk.api.ticket_lifecycle.add_ticket_tag", {
    ticket: ticketId,
    tag,
  });
}

export async function logTicketTime(
  request: APIRequestContext,
  origin: string,
  ticketId: string,
  hours: number,
  note?: string
) {
  return callMethod(request, origin, "helpdesk.api.ticket_lifecycle.log_time", {
    ticket: ticketId,
    hours,
    note,
  });
}

export async function bulkUpdateTickets(
  request: APIRequestContext,
  origin: string,
  ticketNames: string[],
  input: { status?: string; priority?: string }
) {
  return callMethod(request, origin, "helpdesk.api.ticket_lifecycle.bulk_update_tickets", {
    ticket_names: ticketNames,
    status: input.status,
    priority: input.priority,
  });
}
