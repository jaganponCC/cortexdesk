<script setup lang="ts">
import { computed, onMounted, ref, watch } from "vue";
import { useRouter } from "vue-router";
import TicketKanbanView from "@/components/TicketKanbanView.vue";
import TicketStatusChip from "@/components/TicketStatusChip.vue";
import { useTicketListColumns } from "@/composables/useTicketListColumns";
import { useTicketStore, type TicketRow } from "@/stores/tickets";
import { useTicketStatusesStore } from "@/stores/ticketStatuses";
import { useTicketPrioritiesStore } from "@/stores/ticketPriorities";
import TicketFilterBuilder from "@/components/TicketFilterBuilder.vue";
import IssueListFilterBar from "@/components/IssueListFilterBar.vue";
import { useTicketFiltersStore } from "@/stores/ticketFilters";
import { useTicketViewsStore } from "@/stores/ticketViews";
import { useTicketFormFieldsStore } from "@/stores/ticketFormFields";
import { useWorkspaceStore } from "@/stores/workspace";
import { formatDateTimeUtc } from "@/utils/datetime";
import { frappeCall } from "@/api/frappe";
import { useToastStore } from "@/stores/toast";

const router = useRouter();
const tickets = useTicketStore();
const ws = useWorkspaceStore();
const statuses = useTicketStatusesStore();
const priorities = useTicketPrioritiesStore();
const ticketViews = useTicketViewsStore();
const ticketFilters = useTicketFiltersStore();
const formFields = useTicketFormFieldsStore();
const toast = useToastStore();

const viewMode = ref<"list" | "kanban">(
  (localStorage.getItem("ticket-hub:ticket-view-mode") as "list" | "kanban") || "list"
);
const columnMenu = ref(false);
const overdueOnly = ref(false);
const selected = ref<string[]>([]);
const bulkStatus = ref("");
const bulkPriority = ref("");
const bulkSaving = ref(false);
const saveViewDialog = ref(false);
const saveViewLabel = ref("");
const filterDialog = ref(false);
const importInput = ref<HTMLInputElement | null>(null);
const importing = ref(false);
const importResult = ref<string | null>(null);
const listGroupBy = ref<"none" | "assignee">(
  (localStorage.getItem("ticket-hub:list-group-by") as "none" | "assignee") || "none"
);
const kanbanField = ref(
  localStorage.getItem("ticket-hub:kanban-field") || "status"
);
const kanbanFieldOptions = [
  { title: "Status", value: "status" },
  { title: "Priority", value: "priority" },
  { title: "Assignee", value: "assignee" },
];

const selectedMilestone = ref<string | null>(null);

const canDeleteActiveView = computed(() => {
  if (!ticketViews.activeView) return false;
  const view = ticketViews.views.find((v) => v.name === ticketViews.activeView);
  return !!view && !view.is_standard;
});
const milestoneOptions = ref<{ title: string; value: string }[]>([]);

const tableItems = computed(() =>
  tickets.items.map((row) => ({
    ...row,
    assignee_group: row.assignee_labels?.length
      ? row.assignee_labels.join(", ")
      : "Unassigned",
  }))
);

const tableGroupBy = computed(() =>
  listGroupBy.value === "assignee" ? [{ key: "assignee_group", order: "asc" as const }] : []
);

const viewOptions = computed(() => [
  { title: "All tickets", value: null as string | null },
  ...ticketViews.views.map((v) => ({ title: v.label, value: v.name })),
]);

const activeFilterChips = computed(() => {
  const chips: { key: string; label: string; clear: () => void }[] = [];
  if (overdueOnly.value) {
    chips.push({
      key: "overdue",
      label: "Overdue",
      clear: () => {
        overdueOnly.value = false;
      },
    });
  }
  if (selectedMilestone.value) {
    chips.push({
      key: "milestone",
      label: `Milestone: ${selectedMilestone.value}`,
      clear: () => {
        selectedMilestone.value = null;
      },
    });
  }
  if (listGroupBy.value === "assignee") {
    chips.push({
      key: "group",
      label: "Grouped by assignee",
      clear: () => {
        listGroupBy.value = "none";
      },
    });
  }
  for (const row of ticketFilters.rows) {
    if (!row.field || !row.operator) continue;
    const value =
      row.operator === "is set" || row.operator === "is not set"
        ? row.operator
        : row.value || "…";
    chips.push({
      key: `filter-${row.field}-${row.operator}-${value}`,
      label: `${row.field} ${row.operator} ${value}`.trim(),
      clear: () => {
        void ticketFilters.applyRows(ticketFilters.rows.filter((r) => r !== row));
      },
    });
  }
  return chips;
});

function clearAllFilters() {
  overdueOnly.value = false;
  selectedMilestone.value = null;
  listGroupBy.value = "none";
  ticketFilters.clear();
  void ticketViews.selectView(null);
}

async function onClearChip(chip: { clear: () => void }) {
  chip.clear();
  if (ticketViews.activeView) {
    await ticketViews.selectView(null);
  }
}

const { allColumns, visibleColumns, visibility, toggleColumn } = useTicketListColumns(
  () => formFields.fieldsForList()
);

const hasSelection = computed(() => selected.value.length > 0);

const statusOptions = computed(() =>
  statuses.rows.length
    ? statuses.statusOptions()
    : [
        { title: "Open", value: "Open" },
        { title: "Closed", value: "Closed" },
      ]
);

const priorityOptions = computed(() =>
  priorities.rows.length
    ? priorities.rows.map((p) => ({ title: p.name, value: p.name }))
    : [
        { title: "Low", value: "Low" },
        { title: "Medium", value: "Medium" },
        { title: "High", value: "High" },
      ]
);

watch(viewMode, (mode) => {
  localStorage.setItem("ticket-hub:ticket-view-mode", mode);
  if (mode === "kanban") tickets.fetchKanban({ groupByField: kanbanField.value });
});

watch(kanbanField, async (field) => {
  localStorage.setItem("ticket-hub:kanban-field", field);
  if (viewMode.value === "kanban") await tickets.fetchKanban({ groupByField: field });
});

watch(listGroupBy, (mode) => {
  localStorage.setItem("ticket-hub:list-group-by", mode);
});

watch(overdueOnly, async () => {
  selected.value = [];
  await tickets.fetchTickets({ overdueOnly: overdueOnly.value });
});

watch(selectedMilestone, async (value) => {
  tickets.milestoneFilter = value || null;
  selected.value = [];
  await tickets.fetchTickets({ overdueOnly: overdueOnly.value });
});

watch(
  () => ticketViews.activeView,
  async () => {
    selected.value = [];
    await tickets.fetchTickets({ overdueOnly: overdueOnly.value });
  }
);

watch(
  () => ticketFilters.resolvedFilters,
  async () => {
    selected.value = [];
    await tickets.fetchTickets({ overdueOnly: overdueOnly.value });
  },
  { deep: true }
);

onMounted(async () => {
  if (!ws.context) await ws.fetchContext();
  tickets.subscribeRealtime();
  try {
    const milestones = await frappeCall<string[]>(
      "helpdesk.api.ticket_lifecycle.list_ticket_milestones"
    );
    milestoneOptions.value = milestones.map((m) => ({ title: m, value: m }));
  } catch {
    milestoneOptions.value = [];
  }
  await Promise.all([
    ticketViews.fetchViews(),
    tickets.fetchTickets({ overdueOnly: overdueOnly.value }),
    statuses.fetch(),
    priorities.fetch(),
  ]);
  if (viewMode.value === "kanban") await tickets.fetchKanban({ groupByField: kanbanField.value });
});

function rowProps() {
  return {
    class: "ticket-row",
    tabindex: 0,
    role: "row",
  };
}

function onRowClick(_: Event, { item }: { item: TicketRow }) {
  router.push({ name: "ticket-detail", params: { id: item.name } });
}

async function onKanbanUpdated() {
  await tickets.fetchKanban({ silent: true });
}

async function applyBulkUpdate() {
  if (!selected.value.length) return;
  bulkSaving.value = true;
  try {
    await tickets.bulkUpdate(
      selected.value,
      bulkStatus.value || undefined,
      bulkPriority.value || undefined
    );
    selected.value = [];
    bulkStatus.value = "";
    bulkPriority.value = "";
  } finally {
    bulkSaving.value = false;
  }
}

function isPastDue(due?: string) {
  if (!due) return false;
  return due < new Date().toISOString().slice(0, 10);
}

async function onViewChange(viewName: string | null) {
  await ticketViews.selectView(viewName);
}

async function onImportFile(event: Event) {
  const input = event.target as HTMLInputElement;
  const file = input.files?.[0];
  input.value = "";
  if (!file) return;
  importing.value = true;
  importResult.value = null;
  try {
    const result = await tickets.importCsv(file);
    const errCount = result.errors?.length || 0;
    importResult.value =
      errCount > 0
        ? `Imported ${result.count} ticket(s); ${errCount} row(s) failed.`
        : `Imported ${result.count} ticket(s).`;
  } catch (e) {
    importResult.value = e instanceof Error ? e.message : "Import failed";
  } finally {
    importing.value = false;
  }
}

async function saveCurrentView() {
  const label = saveViewLabel.value.trim();
  if (!label) {
    toast.error("View name is required");
    return;
  }
  const filters: Record<string, unknown> = {};
  if (overdueOnly.value) {
    filters.due_date = ["<", new Date().toISOString().slice(0, 10)];
  }
  for (const row of ticketFilters.rows) {
    if (!row.field || !row.operator) continue;
    if (row.operator === "is set" || row.operator === "is not set") {
      filters[row.field] = [row.operator];
    } else if (row.operator === "in") {
      filters[row.field] = [
        "in",
        row.value
          .split(",")
          .map((v) => v.trim())
          .filter(Boolean),
      ];
    } else {
      filters[row.field] = [row.operator, row.value];
    }
  }
  await ticketViews.saveView(label, filters, ticketViews.activeOrderBy);
  saveViewLabel.value = "";
  saveViewDialog.value = false;
  toast.success(`Saved view "${label}"`);
}

async function deleteActiveView() {
  if (!ticketViews.activeView || !canDeleteActiveView.value) return;
  const view = ticketViews.views.find((v) => v.name === ticketViews.activeView);
  const label = view?.label || ticketViews.activeView;
  await ticketViews.deleteView(ticketViews.activeView);
  ticketViews.clearView();
  await tickets.fetchTickets({ overdueOnly: overdueOnly.value });
  toast.success(`Deleted view "${label}"`);
}
</script>

<template>
  <v-card class="gitlab-issue-list">
    <div class="gitlab-issue-list__header">
      <div class="gitlab-issue-list__heading">
        <h1 class="gitlab-issue-list__title">Issues</h1>
        <span
          v-if="viewMode === 'list' && !tickets.loading"
          class="gitlab-issue-list__count"
        >
          {{ tickets.items.length }}
        </span>
      </div>
      <v-btn
        v-if="ws.canCreateTicket"
        color="primary"
        size="small"
        prepend-icon="mdi-plus"
        @click="router.push({ name: 'ticket-create' })"
      >
        New Issue
      </v-btn>
    </div>

    <IssueListFilterBar
      v-model:view-mode="viewMode"
      v-model:kanban-field="kanbanField"
      :active-view="ticketViews.activeView"
      :views="ticketViews.views"
      :filter-count="ticketFilters.rows.length"
      :kanban-field-options="kanbanFieldOptions"
      :overdue-only="overdueOnly"
      :has-milestones="milestoneOptions.length > 0"
      :milestone-options="milestoneOptions"
      :selected-milestone="selectedMilestone"
      :list-group-by="listGroupBy"
      :can-delete-active-view="canDeleteActiveView"
      @select-view="onViewChange"
      @open-filters="filterDialog = true"
      @open-columns="columnMenu = true"
      @set-group-by="listGroupBy = $event"
      @set-milestone="selectedMilestone = $event"
      @toggle-overdue="overdueOnly = !overdueOnly"
      @save-view="saveViewDialog = true"
      @delete-view="deleteActiveView"
      @export-csv="tickets.exportCsv(overdueOnly)"
      @import-csv="importInput?.click()"
    />

    <div v-if="viewMode === 'list' && activeFilterChips.length" class="gitlab-issue-list__chips">
      <v-chip
        v-for="chip in activeFilterChips"
        :key="chip.key"
        size="small"
        variant="outlined"
        closable
        class="gitlab-issue-list__chip"
        @click:close="onClearChip(chip)"
      >
        {{ chip.label }}
      </v-chip>
      <button type="button" class="gitlab-issue-list__clear-filters" @click="clearAllFilters">
        Clear all
      </button>
    </div>

    <v-menu v-model="columnMenu" :close-on-content-click="false" location="bottom end">
      <template #activator="{ props: columnActivator }">
        <span v-bind="columnActivator" class="d-none" aria-hidden="true" />
      </template>
      <v-card min-width="260">
        <v-card-title class="text-subtitle-2">Visible columns</v-card-title>
        <v-divider />
        <v-list density="compact">
          <v-list-item v-for="column in allColumns" :key="column.key">
            <template #prepend>
              <v-checkbox
                :model-value="visibility[column.key] !== false"
                hide-details
                density="compact"
                @update:model-value="toggleColumn(column.key, !!$event)"
              />
            </template>
            <v-list-item-title>{{ column.title }}</v-list-item-title>
          </v-list-item>
        </v-list>
      </v-card>
    </v-menu>

    <input
      ref="importInput"
      type="file"
      accept=".csv,text/csv"
      class="d-none"
      @change="onImportFile"
    />

    <v-alert
      v-if="!ws.canCreateTicket && ws.isInWorkspace && !tickets.loading"
      type="warning"
      variant="tonal"
      class="ma-4"
      text="You are not assigned to a project in this workspace. Ask an administrator to add you before creating tickets."
    />

    <v-divider />

    <v-toolbar v-if="viewMode === 'list' && hasSelection" density="compact" class="px-4" color="surface">
      <span class="text-caption mr-4">{{ selected.length }} selected</span>
      <v-select
        v-model="bulkStatus"
        :items="statusOptions"
        label="Status"
        density="compact"
        variant="outlined"
        hide-details
        clearable
        style="max-width: 160px"
        class="mr-2"
      />
      <v-select
        v-model="bulkPriority"
        :items="priorityOptions"
        label="Priority"
        density="compact"
        variant="outlined"
        hide-details
        clearable
        style="max-width: 160px"
        class="mr-2"
      />
      <v-btn
        size="small"
        variant="tonal"
        color="primary"
        :disabled="!bulkStatus && !bulkPriority"
        :loading="bulkSaving"
        @click="applyBulkUpdate"
      >
        Apply
      </v-btn>
    </v-toolbar>

    <v-alert
      v-if="!ws.isInWorkspace && !tickets.loading"
      type="info"
      variant="tonal"
      class="ma-4"
      text="Select a workspace to view tickets for that organisation."
    />

    <v-alert
      v-if="tickets.error"
      type="error"
      variant="tonal"
      class="ma-4"
      :text="tickets.error"
    />

    <v-alert
      v-if="importResult"
      type="success"
      variant="tonal"
      class="ma-4"
      :text="importResult"
      closable
      @click:close="importResult = null"
    />

    <template v-if="viewMode === 'kanban'">
      <v-skeleton-loader v-if="tickets.kanbanLoading" type="heading, list-item@4" class="ma-4" />
      <TicketKanbanView
        v-else-if="tickets.kanbanColumns.length || tickets.kanbanItems.length"
        :key="kanbanField"
        :tickets="tickets.kanbanItems"
        :columns="tickets.kanbanColumns"
        :group-by-field="kanbanField"
        @updated="onKanbanUpdated"
      />
      <div v-else class="text-center pa-8 text-medium-emphasis">No tickets on this board.</div>
    </template>

    <SearchableDataTable
      v-else
      v-model="selected"
      hide-column-picker
      full-width-search
      search-label=""
      search-placeholder="Search tickets..."
      :headers="visibleColumns"
      :items="tableItems"
      :group-by="tableGroupBy"
      :loading="tickets.loading"
      density="compact"
      item-value="name"
      show-select
      hover
      class="ticket-data-table"
      :row-props="rowProps"
      aria-label="Ticket list"
      @click:row="onRowClick"
    >
      <template #group-header="{ item, columns, toggleGroup, isGroupOpen }">
        <tr>
          <td :colspan="columns.length + 1">
            <v-btn
              :icon="isGroupOpen(item) ? 'mdi-chevron-down' : 'mdi-chevron-right'"
              variant="text"
              size="x-small"
              @click="toggleGroup(item)"
            />
            <span class="font-weight-medium">{{ item.value }}</span>
            <span class="text-caption text-medium-emphasis ms-2">
              ({{ item.items?.length || 0 }})
            </span>
          </td>
        </tr>
      </template>

      <template #item.status="{ item }">
        <TicketStatusChip :status="item.status" />
      </template>

      <template #item.subject="{ item }">
        <span class="font-weight-medium text-truncate d-inline-block" style="max-width: 420px">
          {{ item.subject }}
        </span>
      </template>

      <template #item.assignee_labels="{ item }">
        <span
          class="text-caption"
          :class="{ 'text-medium-emphasis': !item.assignee_labels?.length }"
        >
          {{ item.assignee_labels?.length ? item.assignee_labels.join(", ") : "Unassigned" }}
        </span>
      </template>

      <template #item.creator_label="{ item }">
        <span class="text-caption">{{ item.creator_label || "—" }}</span>
      </template>

      <template #item.creation="{ item }">
        <span class="text-caption">{{ formatDateTimeUtc(item.creation) }}</span>
      </template>

      <template #item.modified="{ item }">
        <span class="text-caption">{{ formatDateTimeUtc(item.modified) }}</span>
      </template>

      <template #item.due_date="{ item }">
        <span
          class="text-caption"
          :class="{
            'text-error': overdueOnly || isPastDue(item.due_date),
          }"
        >
          {{ item.due_date || "—" }}
        </span>
      </template>

      <template #no-data>
        <div class="text-center pa-8 text-medium-emphasis">
          No tickets found.
        </div>
      </template>
    </SearchableDataTable>

    <TicketFilterBuilder v-model="filterDialog" @applied="tickets.fetchTickets({ overdueOnly: overdueOnly })" />

    <v-dialog v-model="saveViewDialog" max-width="400">
      <v-card>
        <v-card-title>Save ticket view</v-card-title>
        <v-card-text>
          <v-text-field
            v-model="saveViewLabel"
            label="View name"
            variant="outlined"
            density="compact"
            autofocus
            @keyup.enter="saveCurrentView"
          />
          <p class="text-caption text-medium-emphasis">
            Saves the view name, filter rules from the filter builder, overdue-only toggle, and sort order
            ({{ ticketViews.activeOrderBy }}). Does not save column visibility or kanban settings.
          </p>
          <p v-if="overdueOnly" class="text-caption text-medium-emphasis mb-0">
            Includes overdue-only filter.
          </p>
        </v-card-text>
        <v-card-actions>
          <v-spacer />
          <v-btn variant="text" @click="saveViewDialog = false">Cancel</v-btn>
          <v-btn color="primary" variant="tonal" :disabled="!saveViewLabel.trim()" @click="saveCurrentView">
            Save
          </v-btn>
        </v-card-actions>
      </v-card>
    </v-dialog>
  </v-card>
</template>

<style scoped>
.ticket-data-table :deep(tbody tr) {
  cursor: pointer;
}
</style>
