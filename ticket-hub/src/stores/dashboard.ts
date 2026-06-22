import { defineStore } from "pinia";
import { ref } from "vue";
import { frappeCall } from "@/api/frappe";

export interface NumberCard {
  title: string;
  value: number | string;
  delta?: number;
  deltaSuffix?: string;
  negativeIsBetter?: boolean;
  tooltip?: string;
  suffix?: string;
}

export interface OverviewKpi {
  key: string;
  title: string;
  value: number | string;
}

export interface DashboardChartConfig {
  type?: string;
  title?: string;
  subtitle?: string;
  data?: Array<Record<string, unknown>>;
  categoryColumn?: string;
  valueColumn?: string;
  xAxis?: { key?: string };
  series?: Array<{ name?: string }>;
}

export interface CsatSummary {
  avg_rating: number;
  avg_rating_delta: number;
  rated_count: number;
  rated_count_delta: number;
  response_rate: number;
  response_rate_delta: number;
  resolved_count: number;
}

export interface CsatBreakdownRow {
  team?: string;
  category?: string;
  avg_rating: number;
  count: number;
}

export interface CsatLowScoreRow {
  name: string;
  subject: string;
  stars: number;
  modified: string;
}

export interface CsatAnalytics {
  summary: CsatSummary;
  by_team: CsatBreakdownRow[];
  by_type: CsatBreakdownRow[];
  low_scores: CsatLowScoreRow[];
}

function isChannelChart(chart: DashboardChartConfig) {
  return String(chart.title || "").toLowerCase().includes("channel");
}

function isFirstResponseCard(card: NumberCard) {
  return String(card.title || "").toLowerCase().includes("first response");
}

function parsePeriod(period: string) {
  const [from, to] = period.split(",");
  return { from_date: from, to_date: to };
}

export const useDashboardStore = defineStore("dashboard", () => {
  const numberCards = ref<NumberCard[]>([]);
  const overviewKpis = ref<OverviewKpi[]>([]);
  const overviewCharts = ref<DashboardChartConfig[]>([]);
  const masterCharts = ref<DashboardChartConfig[]>([]);
  const trendCharts = ref<DashboardChartConfig[]>([]);
  const csatAnalytics = ref<CsatAnalytics | null>(null);
  const platformOverview = ref<{
    kpis: OverviewKpi[];
    charts: DashboardChartConfig[];
    org_breakdown: {
      organization: string;
      organization_name: string;
      total: number;
      open: number;
    }[];
    organization_count: number;
  } | null>(null);
  const loading = ref(false);
  const error = ref<string | null>(null);
  const viewMyStats = ref(false);
  const period = ref(getDefaultPeriod());

  function getDefaultPeriod() {
    const to = new Date();
    const from = new Date();
    from.setDate(to.getDate() - 30);
    const fmt = (d: Date) => d.toISOString().slice(0, 10);
    return `${fmt(from)},${fmt(to)}`;
  }

  function buildFilters(agent?: string | null, team?: string | null) {
    const dates = parsePeriod(period.value);
    return {
      ...dates,
      agent: agent || undefined,
      team: team || undefined,
    };
  }

  async function fetchPlatform() {
    loading.value = true;
    error.value = null;
    const dates = parsePeriod(period.value);
    try {
      platformOverview.value = await frappeCall(
        "helpdesk.api.dashboard.get_platform_dashboard_overview",
        { filters: dates }
      );
      overviewKpis.value = platformOverview.value?.kpis || [];
      overviewCharts.value = platformOverview.value?.charts || [];
      numberCards.value = [];
      masterCharts.value = [];
      trendCharts.value = [];
      csatAnalytics.value = null;
    } catch (e) {
      error.value = e instanceof Error ? e.message : "Failed to load platform dashboard";
      platformOverview.value = null;
      overviewKpis.value = [];
      overviewCharts.value = [];
    } finally {
      loading.value = false;
    }
  }

  async function fetch(agent?: string | null, team?: string | null) {
    loading.value = true;
    error.value = null;
    platformOverview.value = null;
    const filters = buildFilters(agent, team);
    try {
      const [overview, cards, master, trend, csat] = await Promise.all([
        frappeCall<{ kpis: OverviewKpi[]; charts: DashboardChartConfig[] }>(
          "helpdesk.api.dashboard.get_dashboard_overview",
          { filters: { agent: agent ? "@me" : undefined } }
        ),
        frappeCall<NumberCard[]>("helpdesk.api.dashboard.get_dashboard_data", {
          dashboard_type: "number_card",
          filters,
        }),
        frappeCall<DashboardChartConfig[]>(
          "helpdesk.api.dashboard.get_dashboard_data",
          { dashboard_type: "master", filters }
        ),
        frappeCall<DashboardChartConfig[]>(
          "helpdesk.api.dashboard.get_dashboard_data",
          { dashboard_type: "trend", filters }
        ),
        frappeCall<CsatAnalytics>("helpdesk.api.dashboard.get_csat_analytics", {
          filters: {
            ...filters,
            agent: agent ? "@me" : undefined,
          },
        }),
      ]);
      overviewKpis.value = overview?.kpis || [];
      overviewCharts.value = overview?.charts || [];
      numberCards.value = (cards || []).filter((c) => !isFirstResponseCard(c));
      masterCharts.value = (master || []).filter((c) => !isChannelChart(c));
      trendCharts.value = (trend || []).filter((c) => !isChannelChart(c));
      csatAnalytics.value = csat || null;
    } catch (e) {
      error.value = e instanceof Error ? e.message : "Failed to load dashboard";
      overviewKpis.value = [];
      overviewCharts.value = [];
      numberCards.value = [];
      masterCharts.value = [];
      trendCharts.value = [];
      csatAnalytics.value = null;
    } finally {
      loading.value = false;
    }
  }

  return {
    numberCards,
    overviewKpis,
    overviewCharts,
    masterCharts,
    trendCharts,
    csatAnalytics,
    platformOverview,
    loading,
    error,
    viewMyStats,
    period,
    fetch,
    fetchPlatform,
    getDefaultPeriod,
  };
});
