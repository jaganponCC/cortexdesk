import { defineStore } from "pinia";
import { computed, ref } from "vue";
import {
  frappeGetDoc,
  frappeRunDocMethod,
  frappeCall,
  frappeGetList,
} from "@/api/frappe";
import {
  useTicketFormFieldsStore,
  type CustomFieldValues,
} from "@/stores/ticketFormFields";
import { buildTimeline, type TimelineItem } from "@/utils/activities";

export interface TicketDoc {
  name: string;
  subject: string;
  status: string;
  priority?: string;
  ticket_type?: string;
  description?: string;
  raised_by?: string;
  contact?: string;
  cc_organization?: string;
  cc_project?: string;
  modified: string;
  creation: string;
  owner?: string;
  _assign?: string;
  cc_custom_field_values?: string;
}

export interface TicketContact {
  name?: string;
  email_id?: string;
  phone?: string;
  mobile_no?: string;
  image?: string;
}

export const useTicketDetailStore = defineStore("ticketDetail", () => {
  const ticketId = ref<string | null>(null);
  const doc = ref<TicketDoc | null>(null);
  const contact = ref<TicketContact | null>(null);
  const timeline = ref<TimelineItem[]>([]);
  const assignees = ref<string[]>([]);
  const ticketFiles = ref<{ name?: string; file_name: string; file_url: string }[]>([]);
  const canClose = ref(false);
  const closedStatuses = ref<string[]>(["Closed"]);
  const formScripts = ref<string[]>([]);
  const creatorLabel = ref("");
  const loading = ref(false);
  const saving = ref(false);
  const error = ref<string | null>(null);

  const subject = computed(() => doc.value?.subject || "");

  async function load(id: string) {
    ticketId.value = id;
    loading.value = true;
    error.value = null;
    try {
      const [ticket, activities, contactData, assigneeRaw, detailContext, files] =
        await Promise.all([
        frappeGetDoc<TicketDoc>("HD Ticket", id),
        frappeCall<Record<string, unknown>>(
          "helpdesk.helpdesk.doctype.hd_ticket.api.get_ticket_activities",
          { ticket: id }
        ),
        frappeCall<TicketContact | null>(
          "helpdesk.helpdesk.doctype.hd_ticket.api.get_ticket_contact",
          { ticket: id }
        ),
        frappeCall<string>(
          "helpdesk.helpdesk.doctype.hd_ticket.api.get_ticket_assignees",
          { ticket: id }
        ),
        frappeCall<{
          can_close: boolean;
          closed_statuses: string[];
          creator_label?: string;
          form_scripts?: string[];
          cc_custom_field_values?: string;
        }>("helpdesk.api.doc.get_ticket_detail_context", { ticket_id: id }),
        frappeGetList<{ name: string; file_name: string; file_url: string }>("File", {
          fields: ["name", "file_name", "file_url"],
          filters: { attached_to_doctype: "HD Ticket", attached_to_name: id },
          order_by: "creation desc",
        }),
      ]);

      if (detailContext.cc_custom_field_values != null) {
        ticket.cc_custom_field_values = detailContext.cc_custom_field_values;
      }
      doc.value = ticket;
      await useTicketFormFieldsStore().fetchSchema(undefined, id);
      canClose.value = !!detailContext.can_close;
      closedStatuses.value = detailContext.closed_statuses?.length
        ? detailContext.closed_statuses
        : ["Closed"];
      formScripts.value = detailContext.form_scripts || [];
      creatorLabel.value =
        detailContext.creator_label || ticket.owner || ticket.raised_by || "—";
      ticketFiles.value = files || [];
      contact.value = contactData;
      timeline.value = buildTimeline(activities as never, {
        description: ticket.description,
        raised_by: ticket.raised_by,
        creation: ticket.creation,
        subject: ticket.subject,
      });
      try {
        const parsed =
          typeof assigneeRaw === "string" ? JSON.parse(assigneeRaw) : assigneeRaw;
        assignees.value = Array.isArray(parsed) ? parsed : [];
      } catch {
        assignees.value = [];
      }
    } catch (e) {
      error.value = e instanceof Error ? e.message : "Failed to load ticket";
      doc.value = null;
      timeline.value = [];
    } finally {
      loading.value = false;
    }
  }

  async function applyFieldChanges(status: string, priority: string, project?: string) {
    if (!doc.value) return;
    saving.value = true;
    error.value = null;
    try {
      if (status !== doc.value.status) {
        await frappeCall("helpdesk.api.doc.update_ticket_kanban_field", {
          doctype: "HD Ticket",
          name: doc.value.name,
          field: "status",
          value: status,
        });
        doc.value.status = status;
      }
      if (priority !== (doc.value.priority || "")) {
        await frappeCall("helpdesk.api.doc.update_ticket_kanban_field", {
          doctype: "HD Ticket",
          name: doc.value.name,
          field: "priority",
          value: priority,
        });
        doc.value.priority = priority;
      }
      if (project && project !== (doc.value.cc_project || "")) {
        await frappeCall("helpdesk.api.doc.update_ticket_kanban_field", {
          doctype: "HD Ticket",
          name: doc.value.name,
          field: "cc_project",
          value: project,
        });
        doc.value.cc_project = project;
      }
    } catch (e) {
      error.value = e instanceof Error ? e.message : "Could not save changes";
      throw e;
    } finally {
      saving.value = false;
    }
  }

  async function addComment(
    content: string,
    attachments: { file_url: string; file_name?: string }[] = []
  ) {
    if (!doc.value || !content.trim()) return;
    saving.value = true;
    error.value = null;
    try {
      await frappeRunDocMethod("HD Ticket", doc.value.name, "new_comment", {
        content,
        attachments,
      });
      await load(doc.value.name);
    } catch (e) {
      error.value = e instanceof Error ? e.message : "Could not save internal note";
      throw e;
    } finally {
      saving.value = false;
    }
  }

  async function replyViaAgent(
    message: string,
    attachments: { file_url: string; file_name?: string; name?: string }[] = []
  ) {
    if (!doc.value || !message.trim()) return;
    saving.value = true;
    error.value = null;
    try {
      const fileIds = attachments.map((a) => a.name).filter(Boolean);
      await frappeRunDocMethod("HD Ticket", doc.value.name, "reply_via_agent", {
        message,
        attachments: fileIds,
      });
      await load(doc.value.name);
    } catch (e) {
      error.value = e instanceof Error ? e.message : "Could not send comment";
      throw e;
    } finally {
      saving.value = false;
    }
  }

  async function reloadAssignees() {
    if (!doc.value) return;
    const assigneeRaw = await frappeCall<string>(
      "helpdesk.helpdesk.doctype.hd_ticket.api.get_ticket_assignees",
      { ticket: doc.value.name }
    );
    try {
      const parsed =
        typeof assigneeRaw === "string" ? JSON.parse(assigneeRaw) : assigneeRaw;
      assignees.value = Array.isArray(parsed) ? parsed : [];
    } catch {
      assignees.value = [];
    }
  }

  async function saveCustomFields(values: CustomFieldValues) {
    if (!doc.value) return false;
    saving.value = true;
    error.value = null;
    try {
      const result = await frappeCall<{ cc_custom_field_values: string }>(
        "helpdesk.api.ticket_form_fields.update_ticket_custom_field_values",
        {
          ticket_id: doc.value.name,
          values,
        }
      );
      doc.value.cc_custom_field_values = result.cc_custom_field_values;
      return true;
    } catch (e) {
      error.value = e instanceof Error ? e.message : "Could not save custom fields";
      throw e;
    } finally {
      saving.value = false;
    }
  }

  async function closeTicket() {
    if (!doc.value) return false;
    if (!canClose.value) {
      error.value = "Only an administrator or the ticket creator may close this ticket.";
      return false;
    }
    saving.value = true;
    error.value = null;
    try {
      await frappeCall("helpdesk.api.doc.update_ticket_kanban_field", {
        doctype: "HD Ticket",
        name: doc.value.name,
        field: "status",
        value: "Closed",
      });
      doc.value.status = "Closed";
      return true;
    } catch (e) {
      error.value = e instanceof Error ? e.message : "Could not close ticket";
      return false;
    } finally {
      saving.value = false;
    }
  }

  function reset() {
    ticketId.value = null;
    doc.value = null;
    contact.value = null;
    timeline.value = [];
    assignees.value = [];
    ticketFiles.value = [];
    canClose.value = false;
    closedStatuses.value = ["Closed"];
    formScripts.value = [];
    creatorLabel.value = "";
    error.value = null;
  }

  return {
    ticketId,
    doc,
    contact,
    timeline,
    assignees,
    ticketFiles,
    canClose,
    closedStatuses,
    formScripts,
    creatorLabel,
    loading,
    saving,
    error,
    subject,
    load,
    applyFieldChanges,
    saveCustomFields,
    addComment,
    replyViaAgent,
    reloadAssignees,
    closeTicket,
    reset,
  };
});
