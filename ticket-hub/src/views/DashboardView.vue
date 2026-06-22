<script setup lang="ts">
import { computed, onMounted, ref, watch } from "vue";
import DashboardCsatAnalytics from "@/components/DashboardCsatAnalytics.vue";
import DashboardCategoryBarChart from "@/components/DashboardCategoryBarChart.vue";
import DashboardChart from "@/components/DashboardChart.vue";
import DashboardDonutChart from "@/components/DashboardDonutChart.vue";
import DashboardKpiCard from "@/components/DashboardKpiCard.vue";
import DashboardTrendChart from "@/components/DashboardTrendChart.vue";
import DashboardSavedReports from "@/components/DashboardSavedReports.vue";
import { useSessionStore } from "@/stores/session";
import { useDashboardStore } from "@/stores/dashboard";
import { useTicketStore } from "@/stores/tickets";
import { frappeDownload } from "@/api/frappe";
import { useWorkspaceStore } from "@/stores/workspace";

const dashboard = useDashboardStore();
const tickets = useTicketStore();
const ws = useWorkspaceStore();
const session = useSessionStore();

const tab = ref<"organization" | "my_stats" | "platform">("organization");
const selectedDays = ref(30);
const extendedPanels = ref<number[]>([]);

const periodPresets = [
  { label: "Last 7 days", days: 7 },
  { label: "Last 30 days", days: 30 },
  { label: "Last 90 days", days: 90 },
];

function applyPeriod(days: number) {
  const to = new Date();
  const from = new Date();
  from.setDate(to.getDate() - days);
  const fmt = (d: Date) => d.toISOString().slice(0, 10);
  dashboard.period = `${fmt(from)},${fmt(to)}`;
}

const canViewOrgWide = computed(
  () => !!ws.context?.can_view_org_wide_dashboard
);

const isInWorkspace = computed(() => !!ws.context?.is_in_workspace);

const isGlobalAdmin = computed(() => !!ws.context?.is_global_administrator);

const dashboardScopeHint = computed(() => {
  if (tab.value === "platform") {
    return `All organisations (${dashboard.platformOverview?.organization_count ?? "…"})`;
  }
  if (canViewOrgWide.value) {
    return tab.value === "my_stats"
      ? "Tickets assigned to you"
      : ws.activeOrganizationLabel || "Workspace metrics";
  }
  return "Tickets assigned to you, created by you, or in your projects";
});

const statusChart = computed(() =>
  dashboard.overviewCharts.find((c) => c.type === "donut" && String(c.title).includes("status"))
);

const priorityChart = computed(() =>
  dashboard.overviewCharts.find((c) => c.type === "donut" && String(c.title).includes("priority"))
);

const categoryChart = computed(() =>
  dashboard.overviewCharts.find((c) => c.type === "horizontal_bar")
);

function initTab() {
  if (!canViewOrgWide.value) {
    tab.value = "organization";
  }
}

async function reload() {
  if (tab.value === "platform" && isGlobalAdmin.value) {
    applyPeriod(selectedDays.value);
    await dashboard.fetchPlatform();
    return;
  }
  if (!isInWorkspace.value) {
    return;
  }
  const agent =
    canViewOrgWide.value && tab.value === "my_stats" ? session.user : null;
  await dashboard.fetch(agent);
}

watch(tab, reload);
watch(selectedDays, async (days) => {
  applyPeriod(days);
  await reload();
});
watch(canViewOrgWide, initTab);

onMounted(async () => {
  await ws.fetchContext();
  initTab();
  applyPeriod(selectedDays.value);
  await reload();
});
</script>

<template>
  <div>
    <header class="ar-toolbar-row">
      <div>
        <h1 class="ar-page-title">Dashboard</h1>
        <p class="ar-page-subtitle">{{ dashboardScopeHint }}</p>
      </div>
      <v-btn-toggle
        v-if="canViewOrgWide || isGlobalAdmin"
        v-model="tab"
        mandatory
        density="compact"
        color="brand"
        class="ar-scope-toggle"
      >
        <v-btn value="organization" size="small">Organisation</v-btn>
        <v-btn value="my_stats" size="small">Assigned to me</v-btn>
        <v-btn v-if="isGlobalAdmin" value="platform" size="small">All organisations</v-btn>
      </v-btn-toggle>
    </header>

    <div class="mb-4">
      <v-btn
        prepend-icon="mdi-refresh"
        variant="outlined"
        size="small"
        class="ar-btn-secondary ar-btn-uppercase"
        :loading="dashboard.loading"
        aria-label="Refresh dashboard"
        @click="reload"
      >
        Refresh
      </v-btn>
    </div>

    <v-alert
      v-if="!isInWorkspace && tab !== 'platform'"
      type="info"
      variant="tonal"
      class="mb-4"
      text="Select a workspace from Organisations before viewing dashboard metrics."
    />

    <v-alert v-if="dashboard.error" type="error" variant="tonal" :text="dashboard.error" class="mb-4" />

    <template v-if="isInWorkspace || tab === 'platform'">
      <div v-if="dashboard.loading && !dashboard.overviewKpis.length" class="ar-stat-grid">
        <v-skeleton-loader v-for="n in 5" :key="n" type="card" />
      </div>

      <div v-else-if="dashboard.overviewKpis.length" class="ar-stat-grid">
        <DashboardKpiCard
          v-for="kpi in dashboard.overviewKpis"
          :key="kpi.key"
          :title="kpi.title"
          :value="kpi.value"
        />
      </div>

      <div v-if="dashboard.overviewCharts.length" class="ar-analytics-grid">
        <DashboardDonutChart v-if="statusChart" :chart="statusChart" />
        <DashboardCategoryBarChart v-if="categoryChart" :chart="categoryChart" />
        <DashboardDonutChart v-if="priorityChart" :chart="priorityChart" />
      </div>

      <v-card
        v-if="tab === 'platform' && dashboard.platformOverview?.org_breakdown?.length"
        variant="outlined"
        class="mb-4"
      >
        <v-card-title class="text-subtitle-1 font-weight-bold">Tickets by organisation</v-card-title>
        <SearchableDataTable
          :headers="[
            { title: 'Organisation', key: 'organization_name' },
            { title: 'Open', key: 'open' },
            { title: 'Total (period)', key: 'total' },
          ]"
          :items="dashboard.platformOverview.org_breakdown"
          density="compact"
          hide-default-footer
        />
      </v-card>

      <v-expansion-panels v-if="tab !== 'platform'" v-model="extendedPanels" class="mb-2">
        <v-expansion-panel>
          <v-expansion-panel-title class="text-subtitle-2">
            SLA, CSAT, trends &amp; exports
          </v-expansion-panel-title>
          <v-expansion-panel-text>
            <div class="d-flex align-center flex-wrap ga-2 mb-4">
              <v-btn-toggle
                v-model="selectedDays"
                mandatory
                density="compact"
                color="brand"
                divided
              >
                <v-btn
                  v-for="p in periodPresets"
                  :key="p.days"
                  :value="p.days"
                  size="small"
                >
                  {{ p.label }}
                </v-btn>
              </v-btn-toggle>

              <v-btn
                prepend-icon="mdi-download"
                variant="tonal"
                size="small"
                aria-label="Export time logs CSV"
                @click="tickets.exportTimeLogs()"
              >
                Export time logs
              </v-btn>
              <v-btn
                prepend-icon="mdi-download"
                variant="tonal"
                size="small"
                aria-label="Export activity log CSV"
                @click="frappeDownload('helpdesk.api.audit_export.export_activity_log_csv', {})"
              >
                Export activity log
              </v-btn>
            </div>

            <DashboardSavedReports class="mb-4" />

            <DashboardCsatAnalytics :analytics="dashboard.csatAnalytics" class="mb-4" />

            <v-row v-if="dashboard.numberCards.length">
              <v-col
                v-for="card in dashboard.numberCards"
                :key="card.title"
                cols="12"
                sm="6"
                md="3"
              >
                <v-card variant="outlined" class="pa-4 h-100">
                  <div class="text-caption text-medium-emphasis">{{ card.title }}</div>
                  <div class="text-h5 font-weight-bold mt-1 metric-secondary">
                    {{ card.value }}{{ card.suffix || "" }}
                  </div>
                  <div
                    v-if="card.delta !== undefined"
                    class="text-caption mt-1"
                    :class="card.negativeIsBetter ? 'text-success' : 'text-medium-emphasis'"
                  >
                    {{ card.delta > 0 ? "+" : "" }}{{ Math.round(card.delta) }}{{ card.deltaSuffix || "%" }}
                    vs prior period
                  </div>
                </v-card>
              </v-col>
            </v-row>

            <v-row v-if="dashboard.trendCharts.length" class="mt-2">
              <v-col v-for="(chart, idx) in dashboard.trendCharts" :key="`trend-${idx}`" cols="12">
                <DashboardTrendChart
                  :title="chart.title"
                  :subtitle="chart.subtitle"
                  :data="chart.data"
                />
              </v-col>
            </v-row>

            <v-row v-if="dashboard.masterCharts.length" class="mt-2">
              <v-col
                v-for="(chart, idx) in dashboard.masterCharts"
                :key="`master-${idx}`"
                cols="12"
                md="6"
              >
                <DashboardChart :chart="chart" />
              </v-col>
            </v-row>
          </v-expansion-panel-text>
        </v-expansion-panel>
      </v-expansion-panels>
    </template>
  </div>
</template>

<style scoped>
.dashboard-toolbar :deep(.v-btn) {
  min-height: 32px;
}

.metric-secondary {
  color: rgb(var(--v-theme-metric));
}

:deep(.v-expansion-panel-text__wrapper) {
  padding-top: 1rem;
}
</style>
