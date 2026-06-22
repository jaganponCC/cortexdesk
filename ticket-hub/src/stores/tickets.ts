import { defineStore } from "pinia";
import { ref } from "vue";
import { frappeCall, frappeGetList, frappeDownload, frappeUploadFile } from "@/api/frappe";
import { useWorkspaceStore } from "@/stores/workspace";
import { useTicketViewsStore } from "@/stores/ticketViews";
import { useTicketFiltersStore } from "@/stores/ticketFilters";
import { initSocket } from "@/api/socket";
import { useTicketFormFieldsStore } from "@/stores/ticketFormFields";
import { parseAssignees } from "@/utils/assignees";

export interface TicketRow {
  name: string;
  subject: string;
  status: string;
  priority?: string;
  modified: string;
  creation: string;
  owner?: string;
  cc_organization?: string;
  cc_project?: string;
  _assign?: string;
  assignee_labels?: string[];
  creator_label?: string;
  cc_custom_field_values?: string;
  due_date?: string;
  health_status?: string;
  weight?: number;
  [key: string]: unknown;
}

export interface KanbanColumn {
  label: string;
  value: string;
}

export interface KanbanTicket {
  name: string;
  subject?: string;
  status?: string;
  priority?: string;
  cc_organization?: string;
  _assign?: string | string[];
}

interface KanbanListResponse {
  data: KanbanTicket[];
  group_by_field?: {
    options?: KanbanColumn[];
  };
}

function parseKanbanAssignee(raw: KanbanTicket["_assign"]): string {
  if (!raw) return "";
  try {
    const parsed = typeof raw === "string" ? JSON.parse(raw) : raw;
    return Array.isArray(parsed) && parsed[0] ? String(parsed[0]) : "";
  } catch {
    return "";
  }
}

export const useTicketStore = defineStore("tickets", () => {
  const items = ref<TicketRow[]>([]);
  const kanbanItems = ref<KanbanTicket[]>([]);
  const kanbanColumns = ref<KanbanColumn[]>([]);
  const loading = ref(false);
  const kanbanLoading = ref(false);
  const error = ref<string | null>(null);
  const overdueFilter = ref(false);
  const milestoneFilter = ref<string | null>(null);
  let realtimeBound = false;

  async function fetchTickets(options?: { overdueOnly?: boolean }) {
    if (options?.overdueOnly !== undefined) {
      overdueFilter.value = options.overdueOnly;
    }
    loading.value = true;
    error.value = null;
    const customFields = useTicketFormFieldsStore();
    try {
      const org = useWorkspaceStore().context?.active_organization;
      await customFields.fetchSchema(org);
      const filters: unknown[][] = [
        ...useTicketViewsStore().activeFilters,
        ...useTicketFiltersStore().resolvedFilters,
      ];
      if (milestoneFilter.value) {
        filters.push(["milestone", "=", milestoneFilter.value]);
      }
      const rows = await frappeCall<TicketRow[]>(
        "helpdesk.api.ticket_lifecycle.list_tickets_for_hub",
        {
          filters: filters.length ? filters : undefined,
          limit: 100,
          order_by: useTicketViewsStore().activeOrderBy || "modified desc",
          overdue_only: overdueFilter.value ? 1 : 0,
        }
      );

      const assigneeIds = new Set<string>();
      const creatorIds = new Set<string>();
      for (const row of rows) {
        for (const id of parseAssignees(row._assign)) {
          assigneeIds.add(id);
        }
        if (row.owner) creatorIds.add(row.owner);
      }

      const userIds = new Set([...assigneeIds, ...creatorIds]);
      let nameByUser: Record<string, string> = {};
      if (userIds.size) {
        const users = await frappeGetList<{ name: string; full_name?: string }>("User", {
          fields: ["name", "full_name"],
          filters: [["name", "in", Array.from(userIds)]],
          limit: userIds.size,
        });
        nameByUser = Object.fromEntries(
          users.map((user) => [user.name, user.full_name || user.name])
        );
      }

      const listFields = customFields.fieldsForList();
      items.value = rows.map((row) => {
        const customValues = customFields.parseValues(row.cc_custom_field_values);
        const mapped: TicketRow = {
          ...row,
          assignee_labels: parseAssignees(row._assign).map(
            (id) => nameByUser[id] || id
          ),
          creator_label: row.owner ? nameByUser[row.owner] || row.owner : "—",
        };
        for (const field of listFields) {
          mapped[`cf_${field.fieldname}`] = customFields.formatListValue(
            field,
            customValues[field.fieldname]
          );
        }
        return mapped;
      });
    } catch (e) {
      error.value = e instanceof Error ? e.message : "Failed to load tickets";
      items.value = [];
    } finally {
      loading.value = false;
    }
  }

  async function fetchKanban(options?: { silent?: boolean; groupByField?: string }) {
    const kanbanField = options?.groupByField || "status";
    if (!options?.silent) {
      kanbanLoading.value = true;
      kanbanItems.value = [];
      kanbanColumns.value = [];
    }
    error.value = null;
    try {
      const result = await frappeCall<KanbanListResponse>("helpdesk.api.doc.get_list_data", {
        doctype: "HD Ticket",
        rows: ["name", "subject", "status", "priority", "_assign", "cc_organization"],
        view: {
          view_type: "kanban",
          kanban_field: kanbanField,
          group_by_field: kanbanField,
        },
        page_length: 200,
      });
      kanbanItems.value = result.data || [];
      const columnOptions = result.group_by_field?.options || [];
      kanbanColumns.value = columnOptions.map((option) => ({
        label: option.label || option.value,
        value: option.value,
      }));
      for (const row of kanbanItems.value) {
        let key = "";
        if (kanbanField === "assignee") {
          key = parseKanbanAssignee(row._assign);
        } else {
          key = String((row as Record<string, unknown>)[kanbanField] ?? "");
        }
        if (!key && kanbanField !== "assignee") continue;
        if (!kanbanColumns.value.some((col) => col.value === key)) {
          kanbanColumns.value.push({
            label: kanbanField === "assignee" && !key ? "Unassigned" : key,
            value: key,
          });
        }
      }
    } catch (e) {
      error.value = e instanceof Error ? e.message : "Failed to load kanban";
      kanbanItems.value = [];
      kanbanColumns.value = [];
    } finally {
      if (!options?.silent) kanbanLoading.value = false;
    }
  }

  async function updateStatus(name: string, status: string) {
    await updateKanbanField(name, "status", status);
  }

  async function updateKanbanField(name: string, field: string, value: string) {
    error.value = null;
    try {
      await frappeCall("helpdesk.api.doc.update_ticket_kanban_field", {
        doctype: "HD Ticket",
        name,
        field,
        value,
      });
      const row = items.value.find((t) => t.name === name);
      if (row && field in row) {
        (row as Record<string, unknown>)[field] = value;
      }
      const kanbanRow = kanbanItems.value.find((t) => t.name === name);
      if (kanbanRow && field in kanbanRow) {
        (kanbanRow as Record<string, unknown>)[field] = value;
      }
    } catch (e) {
      error.value = e instanceof Error ? e.message : "Failed to update ticket";
      throw e;
    }
  }

  async function bulkUpdate(ticketNames: string[], status?: string, priority?: string) {
    await frappeCall("helpdesk.api.ticket_lifecycle.bulk_update_tickets", {
      ticket_names: ticketNames,
      status,
      priority,
    });
    await fetchTickets();
  }

  function exportCsv(overdueOnly = false) {
    frappeDownload("helpdesk.api.ticket_lifecycle.export_tickets_csv", {
      overdue_only: overdueOnly ? 1 : 0,
    });
  }

  function exportTimeLogs() {
    frappeDownload("helpdesk.api.ticket_lifecycle.export_time_logs_csv", {});
  }

  async function importCsv(file: File) {
    const uploaded = await frappeUploadFile(file, { private: true, folder: "Home" });
    const result = await frappeCall<{ count: number; errors: { row: number; error: string }[] }>(
      "helpdesk.api.ticket_lifecycle.import_tickets_csv",
      { file_url: uploaded.file_url }
    );
    await fetchTickets();
    return result;
  }

  function subscribeRealtime() {
    if (realtimeBound) return;
    realtimeBound = true;
    const socket = initSocket();
    socket.on("helpdesk:new-ticket", () => {
      void fetchTickets();
    });
  }

  return {
    items,
    kanbanItems,
    kanbanColumns,
    loading,
    kanbanLoading,
    error,
    milestoneFilter,
    fetchTickets,
    fetchKanban,
    updateStatus,
    updateKanbanField,
    bulkUpdate,
    exportCsv,
    exportTimeLogs,
    importCsv,
    subscribeRealtime,
  };
});
