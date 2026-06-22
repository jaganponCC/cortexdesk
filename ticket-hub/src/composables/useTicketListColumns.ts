import { computed, ref, watch } from "vue";
import { getBoot } from "@/api/frappe";
import type { TicketFormFieldSchema } from "@/stores/ticketFormFields";

export interface TicketListColumn {
  title: string;
  key: string;
  width?: string;
  sortable?: boolean;
  custom?: boolean;
}

const BASE_COLUMNS: TicketListColumn[] = [
  { title: "ID", key: "name", width: "110px" },
  { title: "Subject", key: "subject" },
  { title: "Status", key: "status", width: "140px", sortable: false },
  { title: "Priority", key: "priority", width: "120px" },
  { title: "Due date", key: "due_date", width: "120px" },
  { title: "Health", key: "health_status", width: "140px", sortable: false },
  { title: "Assigned to", key: "assignee_labels", width: "180px", sortable: false },
  { title: "Created by", key: "creator_label", width: "160px", sortable: false },
  { title: "Created (UTC)", key: "creation", width: "180px" },
  { title: "Project", key: "cc_project", width: "160px" },
  { title: "Modified (UTC)", key: "modified", width: "180px" },
];

function storageKey() {
  const user = getBoot().session_user || "guest";
  return `ticket-hub:ticket-list-columns:${user}`;
}

function readStoredVisibility(): Record<string, boolean> | null {
  try {
    const raw = localStorage.getItem(storageKey());
    return raw ? (JSON.parse(raw) as Record<string, boolean>) : null;
  } catch {
    return null;
  }
}

function writeStoredVisibility(value: Record<string, boolean>) {
  localStorage.setItem(storageKey(), JSON.stringify(value));
}

export function useTicketListColumns(customFields: () => TicketFormFieldSchema[]) {
  const visibility = ref<Record<string, boolean>>({});

  const allColumns = computed(() => {
    const custom = customFields().map((field) => ({
      title: field.label,
      key: `cf_${field.fieldname}`,
      width: "160px",
      sortable: false,
      custom: true,
    }));
    return [...BASE_COLUMNS, ...custom];
  });

  function defaultVisibility(keys: string[]) {
    const visibleCustomKeys = new Set(
      customFields()
        .filter((field) => field.show_in_list)
        .map((field) => `cf_${field.fieldname}`)
    );
    const defaults: Record<string, boolean> = {};
    for (const key of keys) {
      if (visibleCustomKeys.has(key)) {
        defaults[key] = true;
      } else {
        defaults[key] = !key.startsWith("cf_");
      }
    }
    return defaults;
  }

  function syncVisibility() {
    const keys = allColumns.value.map((c) => c.key);
    const stored = readStoredVisibility();
    const next = defaultVisibility(keys);
    if (stored) {
      for (const key of keys) {
        if (stored[key] !== undefined) next[key] = stored[key];
      }
    }
    visibility.value = next;
  }

  watch(allColumns, syncVisibility, { immediate: true });

  const visibleColumns = computed(() =>
    allColumns.value.filter((column) => visibility.value[column.key] !== false)
  );

  function toggleColumn(key: string, visible: boolean) {
    visibility.value = { ...visibility.value, [key]: visible };
    writeStoredVisibility(visibility.value);
  }

  return {
    allColumns,
    visibleColumns,
    visibility,
    toggleColumn,
  };
}
