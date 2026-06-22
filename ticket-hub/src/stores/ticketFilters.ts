import { defineStore } from "pinia";
import { ref } from "vue";
import { frappeCall } from "@/api/frappe";

export interface FilterRow {
  field: string;
  operator: string;
  value: string;
}

export const useTicketFiltersStore = defineStore("ticketFilters", () => {
  const rows = ref<FilterRow[]>([]);
  const resolvedFilters = ref<unknown[][]>([]);
  const loading = ref(false);

  async function applyRows(nextRows: FilterRow[]) {
    rows.value = nextRows.filter((row) => row.field && row.operator);
    if (!rows.value.length) {
      resolvedFilters.value = [];
      return;
    }
    loading.value = true;
    try {
      const payload = rows.value.map((row) => {
        if (row.operator === "is set" || row.operator === "is not set") {
          return [row.field, row.operator];
        }
        if (row.operator === "in") {
          const parts = row.value
            .split(",")
            .map((v) => v.trim())
            .filter(Boolean);
          return [row.field, "in", parts];
        }
        return [row.field, row.operator, row.value];
      });
      resolvedFilters.value = await frappeCall<unknown[][]>(
        "helpdesk.api.ticket_views.resolve_ticket_filters",
        { filters: payload }
      );
    } finally {
      loading.value = false;
    }
  }

  function clear() {
    rows.value = [];
    resolvedFilters.value = [];
  }

  return {
    rows,
    resolvedFilters,
    loading,
    applyRows,
    clear,
  };
});
