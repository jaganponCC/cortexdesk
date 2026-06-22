<script setup lang="ts">
import { computed } from "vue";
import { CHART_PALETTE_EXTENDED } from "@/utils/chartPalette";

export interface CategoryBarChartConfig {
  title?: string;
  subtitle?: string;
  data?: Array<Record<string, unknown>>;
  categoryColumn?: string;
  valueColumn?: string;
  colors?: string[];
}

const props = defineProps<{
  chart: CategoryBarChartConfig;
}>();

const DEFAULT_COLORS = [...CHART_PALETTE_EXTENDED];

const rows = computed(() => props.chart.data || []);
const labelKey = computed(() => props.chart.categoryColumn || "category");
const valueKey = computed(() => props.chart.valueColumn || "count");

const maxValue = computed(() => {
  const values = rows.value.map((row) => Number(row[valueKey.value] || 0));
  return Math.max(...values, 1);
});

function label(row: Record<string, unknown>) {
  const value = row[labelKey.value];
  return value === null || value === undefined || value === "" ? "—" : String(value);
}

function count(row: Record<string, unknown>) {
  return Number(row[valueKey.value] || 0);
}

function barColor(idx: number) {
  const colors = props.chart.colors?.length ? props.chart.colors : DEFAULT_COLORS;
  return colors[idx % colors.length];
}

function barWidth(row: Record<string, unknown>) {
  return (count(row) / maxValue.value) * 100;
}
</script>

<template>
  <v-card variant="outlined" class="h-100">
    <v-card-title class="text-subtitle-2">{{ chart.title }}</v-card-title>
    <v-card-subtitle v-if="chart.subtitle" class="text-wrap">
      {{ chart.subtitle }}
    </v-card-subtitle>
    <v-card-text>
      <div v-if="rows.length" class="bar-rows">
        <div v-for="(row, idx) in rows" :key="`${label(row)}-${idx}`" class="bar-row">
          <div class="d-flex justify-space-between align-center text-caption mb-1 gap-2">
            <span class="text-truncate">{{ label(row) }}</span>
            <span class="text-medium-emphasis flex-shrink-0">{{ count(row) }}</span>
          </div>
          <div class="bar-track">
            <div
              class="bar-fill"
              :style="{ width: `${barWidth(row)}%`, backgroundColor: barColor(idx) }"
            />
          </div>
        </div>
      </div>
      <p v-else class="text-medium-emphasis text-body-2 mb-0">No unresolved tickets.</p>
    </v-card-text>
  </v-card>
</template>

<style scoped>
.bar-rows {
  display: flex;
  flex-direction: column;
  gap: 14px;
}

.bar-track {
  height: 10px;
  border-radius: 999px;
  background: rgba(var(--v-theme-on-surface), 0.06);
  overflow: hidden;
}

.bar-fill {
  height: 100%;
  border-radius: 999px;
  min-width: 4px;
  transition: width 0.25s ease;
}
</style>
