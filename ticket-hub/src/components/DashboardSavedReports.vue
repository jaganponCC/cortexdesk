<script setup lang="ts">
import { onMounted, reactive, ref } from "vue";
import { frappeCall } from "@/api/frappe";
import { useWorkspaceStore } from "@/stores/workspace";

interface ReportRow {
  name: string;
  label: string;
  metric: string;
  value?: number | string;
  is_public?: number;
  filters_json?: string;
}

const ws = useWorkspaceStore();
const reports = ref<ReportRow[]>([]);
const loading = ref(false);
const saving = ref(false);
const error = ref<string | null>(null);
const dialog = ref(false);
const editing = ref<string | null>(null);

const metricOptions = [
  { title: "Ticket count", value: "ticket_count" },
  { title: "Open tickets", value: "open_count" },
  { title: "Overdue tickets", value: "overdue_count" },
  { title: "Average CSAT (1–5)", value: "avg_csat" },
];

const form = reactive({
  label: "",
  metric: "ticket_count",
  filters_json: "{}",
  is_public: false,
});

function metricLabel(metric: string) {
  return metricOptions.find((m) => m.value === metric)?.title || metric;
}

function formatValue(row: ReportRow) {
  if (row.metric === "avg_csat") return row.value ?? "—";
  return row.value ?? "—";
}

async function load() {
  loading.value = true;
  error.value = null;
  try {
    reports.value = await frappeCall<ReportRow[]>(
      "helpdesk.api.dashboard_reports.get_dashboard_report_values"
    );
  } catch (e) {
    error.value = e instanceof Error ? e.message : "Failed to load reports";
    reports.value = [];
  } finally {
    loading.value = false;
  }
}

function openCreate() {
  editing.value = null;
  form.label = "";
  form.metric = "ticket_count";
  form.filters_json = "{}";
  form.is_public = false;
  dialog.value = true;
}

function openEdit(row: ReportRow) {
  editing.value = row.name;
  form.label = row.label;
  form.metric = row.metric;
  form.filters_json = row.filters_json || "{}";
  form.is_public = !!row.is_public;
  dialog.value = true;
}

async function save() {
  saving.value = true;
  error.value = null;
  let filters: Record<string, unknown> = {};
  try {
    filters = JSON.parse(form.filters_json || "{}");
  } catch {
    error.value = "Filters must be valid JSON";
    saving.value = false;
    return;
  }
  try {
    await frappeCall("helpdesk.api.dashboard_reports.save_dashboard_report", {
      name: editing.value || undefined,
      label: form.label,
      metric: form.metric,
      filters_json: filters,
      cc_organization: ws.activeOrganization || undefined,
      is_public: form.is_public ? 1 : 0,
    });
    dialog.value = false;
    await load();
  } catch (e) {
    error.value = e instanceof Error ? e.message : "Save failed";
  } finally {
    saving.value = false;
  }
}

async function remove(name: string) {
  if (!confirm("Delete this saved report?")) return;
  await frappeCall("helpdesk.api.dashboard_reports.delete_dashboard_report", { name });
  await load();
}

onMounted(load);
</script>

<template>
  <v-card variant="outlined" class="mb-4">
    <v-card-title class="d-flex align-center justify-space-between flex-wrap gap-2">
      <div>
        <div class="text-subtitle-1 font-weight-bold">Saved reports</div>
        <div class="text-caption text-medium-emphasis">
          Custom metrics with optional filters (JSON). Shared reports are visible to your organisation.
        </div>
      </div>
      <div class="d-flex ga-2">
        <v-btn
          prepend-icon="mdi-refresh"
          variant="tonal"
          size="small"
          :loading="loading"
          @click="load"
        >
          Refresh
        </v-btn>
        <v-btn color="primary" prepend-icon="mdi-plus" size="small" @click="openCreate">
          New report
        </v-btn>
      </div>
    </v-card-title>

    <v-alert v-if="error" type="error" variant="tonal" :text="error" class="mx-4 mb-2" />

    <v-row v-if="loading && !reports.length" class="px-4 pb-4">
      <v-col v-for="n in 2" :key="n" cols="12" sm="6" md="3">
        <v-skeleton-loader type="card" />
      </v-col>
    </v-row>

    <v-row v-else-if="reports.length" class="px-4 pb-4">
      <v-col v-for="row in reports" :key="row.name" cols="12" sm="6" md="3">
        <v-card variant="tonal" class="pa-4 h-100">
          <div class="d-flex justify-space-between align-start gap-2">
            <div class="text-caption text-medium-emphasis">{{ metricLabel(row.metric) }}</div>
            <v-menu location="bottom end">
              <template #activator="{ props }">
                <v-btn v-bind="props" icon="mdi-dots-vertical" size="x-small" variant="text" />
              </template>
              <v-list density="compact">
                <v-list-item title="Edit" @click="openEdit(row)" />
                <v-list-item title="Delete" @click="remove(String(row.name))" />
              </v-list>
            </v-menu>
          </div>
          <div class="text-subtitle-2 font-weight-medium mt-1">{{ row.label }}</div>
          <div class="text-h5 font-weight-bold mt-2">{{ formatValue(row) }}</div>
          <v-chip v-if="row.is_public" size="x-small" class="mt-2" variant="outlined">
            Shared
          </v-chip>
        </v-card>
      </v-col>
    </v-row>

    <v-card-text v-else class="text-medium-emphasis text-body-2">
      No saved reports yet. Create one to track filtered ticket metrics on this dashboard.
    </v-card-text>
  </v-card>

  <v-dialog v-model="dialog" max-width="560" persistent>
    <v-card>
      <v-card-title>{{ editing ? "Edit" : "New" }} saved report</v-card-title>
      <v-card-text>
        <v-text-field v-model="form.label" label="Label" density="compact" class="mb-2" />
        <v-select
          v-model="form.metric"
          :items="metricOptions"
          item-title="title"
          item-value="value"
          label="Metric"
          density="compact"
          class="mb-2"
        />
        <v-textarea
          v-model="form.filters_json"
          label='Filters (JSON, e.g. {"status": "Open"})'
          rows="3"
          density="compact"
          class="mb-2"
        />
        <v-switch v-model="form.is_public" label="Share with organisation" color="primary" />
      </v-card-text>
      <v-card-actions>
        <v-spacer />
        <v-btn variant="text" @click="dialog = false">Cancel</v-btn>
        <v-btn color="primary" :loading="saving" @click="save">Save</v-btn>
      </v-card-actions>
    </v-card>
  </v-dialog>
</template>
