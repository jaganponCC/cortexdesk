<script setup lang="ts">
import { computed } from "vue";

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

const props = defineProps<{
  chart: DashboardChartConfig;
}>();

const rows = computed(() => props.chart.data || []);

const labelKey = computed(() => {
  if (props.chart.type === "pie") {
    return props.chart.categoryColumn || "name";
  }
  return props.chart.xAxis?.key || props.chart.categoryColumn || "name";
});

const valueKey = computed(() => {
  if (props.chart.type === "pie") {
    return props.chart.valueColumn || "count";
  }
  return props.chart.series?.[0]?.name || props.chart.valueColumn || "count";
});

const maxValue = computed(() => {
  const values = rows.value.map((row) => Number(row[valueKey.value] || 0));
  return Math.max(...values, 1);
});

const totalValue = computed(() =>
  rows.value.reduce((sum, row) => sum + Number(row[valueKey.value] || 0), 0)
);

function label(row: Record<string, unknown>) {
  const value = row[labelKey.value];
  return value === null || value === undefined || value === "" ? "—" : String(value);
}

function count(row: Record<string, unknown>) {
  return Number(row[valueKey.value] || 0);
}

function barWidth(row: Record<string, unknown>) {
  return (count(row) / maxValue.value) * 100;
}

function share(row: Record<string, unknown>) {
  if (!totalValue.value) return 0;
  return Math.round((count(row) / totalValue.value) * 100);
}
</script>

<template>
  <v-card variant="outlined" class="h-100">
    <v-card-title class="text-subtitle-2">{{ chart.title }}</v-card-title>
    <v-card-subtitle v-if="chart.subtitle" class="text-wrap">
      {{ chart.subtitle }}
    </v-card-subtitle>
    <v-card-text>
      <div v-if="rows.length" class="chart-rows">
        <div v-for="(row, idx) in rows" :key="`${label(row)}-${idx}`" class="chart-row">
          <div class="d-flex justify-space-between align-center text-caption mb-1 gap-2">
            <span class="text-truncate">{{ label(row) }}</span>
            <span class="text-medium-emphasis flex-shrink-0">
              {{ count(row) }}
              <span v-if="chart.type === 'pie'">({{ share(row) }}%)</span>
            </span>
          </div>
          <v-progress-linear
            :model-value="barWidth(row)"
            :color="idx % 2 === 0 ? 'brand' : 'primary'"
            height="10"
            rounded
            aria-hidden="true"
          />
        </div>
      </div>
      <p v-else class="text-medium-emphasis text-body-2 mb-0">No data for this period.</p>
    </v-card-text>
  </v-card>
</template>

<style scoped>
.chart-rows {
  display: flex;
  flex-direction: column;
  gap: 12px;
}
</style>
