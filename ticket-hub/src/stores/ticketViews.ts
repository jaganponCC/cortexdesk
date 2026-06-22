import { defineStore } from "pinia";
import { computed, ref } from "vue";
import { frappeCall } from "@/api/frappe";

export interface TicketViewRow {
  name: string;
  label: string;
  icon?: string;
  type?: string;
  public?: number;
  pinned?: number;
  is_standard?: number;
  order_by?: string;
  filters?: Record<string, unknown>;
}

export const useTicketViewsStore = defineStore("ticketViews", () => {
  const views = ref<TicketViewRow[]>([]);
  const activeView = ref<string | null>(null);
  const activeFilters = ref<unknown[][]>([]);
  const activeOrderBy = ref("modified desc");
  const loading = ref(false);
  const error = ref<string | null>(null);

  const activeViewLabel = computed(() => {
    if (!activeView.value) return "All tickets";
    return views.value.find((v) => v.name === activeView.value)?.label || activeView.value;
  });

  async function fetchViews() {
    loading.value = true;
    error.value = null;
    try {
      views.value = await frappeCall<TicketViewRow[]>(
        "helpdesk.api.ticket_views.list_ticket_views"
      );
    } catch (e) {
      error.value = e instanceof Error ? e.message : "Failed to load views";
      views.value = [];
    } finally {
      loading.value = false;
    }
  }

  async function selectView(viewName: string | null) {
    activeView.value = viewName;
    if (!viewName) {
      activeFilters.value = [];
      activeOrderBy.value = "modified desc";
      return;
    }
    const resolved = await frappeCall<{
      filters: unknown[][];
      order_by: string;
    }>("helpdesk.api.ticket_views.get_view_list_filters", { view_name: viewName });
    activeFilters.value = resolved.filters || [];
    activeOrderBy.value = resolved.order_by || "modified desc";
  }

  async function saveView(
    label: string,
    filters: Record<string, unknown>,
    orderBy?: string
  ) {
    const created = await frappeCall<{ name: string }>(
      "helpdesk.api.ticket_views.save_ticket_view",
      {
        label,
        filters,
        order_by: orderBy || activeOrderBy.value,
      }
    );
    await fetchViews();
    await selectView(created.name);
    return created.name;
  }

  async function deleteView(viewName: string) {
    await frappeCall("helpdesk.api.ticket_views.delete_ticket_view", {
      view_name: viewName,
    });
    if (activeView.value === viewName) {
      activeView.value = null;
      activeFilters.value = [];
    }
    await fetchViews();
  }

  function clearView() {
    activeView.value = null;
    activeFilters.value = [];
    activeOrderBy.value = "modified desc";
  }

  return {
    views,
    activeView,
    activeFilters,
    activeOrderBy,
    activeViewLabel,
    loading,
    error,
    fetchViews,
    selectView,
    saveView,
    deleteView,
    clearView,
  };
});
