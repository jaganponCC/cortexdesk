<script setup lang="ts">
import { computed } from "vue";
import { CHART_PALETTE_EXTENDED } from "@/utils/chartPalette";

export interface DonutChartConfig {
  title?: string;
  subtitle?: string;
  data?: Array<Record<string, unknown>>;
  categoryColumn?: string;
  valueColumn?: string;
  colors?: string[];
}

const props = defineProps<{
  chart: DonutChartConfig;
}>();

const DEFAULT_COLORS = [...CHART_PALETTE_EXTENDED];

const rows = computed(() => props.chart.data || []);

const labelKey = computed(() => props.chart.categoryColumn || "name");
const valueKey = computed(() => props.chart.valueColumn || "count");

const total = computed(() =>
  rows.value.reduce((sum, row) => sum + Number(row[valueKey.value] || 0), 0)
);

const segments = computed(() => {
  const colors = props.chart.colors?.length ? props.chart.colors : DEFAULT_COLORS;
  let offset = 0;
  return rows.value.map((row, idx) => {
    const count = Number(row[valueKey.value] || 0);
    const pct = total.value ? (count / total.value) * 100 : 0;
    const segment = {
      label: label(row),
      count,
      pct: Math.round(pct),
      color: colors[idx % colors.length],
      offset,
    };
    offset += pct;
    return segment;
  });
});

const gradient = computed(() => {
  if (!segments.value.length || !total.value) {
    return "conic-gradient(#E2E8F0 0deg 360deg)";
  }
  const stops: string[] = [];
  let cursor = 0;
  for (const seg of segments.value) {
    const end = cursor + (seg.pct / 100) * 360;
    stops.push(`${seg.color} ${cursor}deg ${end}deg`);
    cursor = end;
  }
  return `conic-gradient(${stops.join(", ")})`;
});

function label(row: Record<string, unknown>) {
  const value = row[labelKey.value];
  return value === null || value === undefined || value === "" ? "—" : String(value);
}
</script>

<template>
  <v-card variant="outlined" class="h-100">
    <v-card-title class="text-subtitle-2">{{ chart.title }}</v-card-title>
    <v-card-subtitle v-if="chart.subtitle" class="text-wrap">
      {{ chart.subtitle }}
    </v-card-subtitle>
    <v-card-text>
      <div v-if="rows.length && total" class="donut-layout">
        <div class="donut-ring" :style="{ background: gradient }" aria-hidden="true">
          <div class="donut-hole">
            <span class="donut-total">{{ total }}</span>
          </div>
        </div>
        <ul class="donut-legend">
          <li v-for="(seg, idx) in segments" :key="`${seg.label}-${idx}`">
            <span class="legend-swatch" :style="{ backgroundColor: seg.color }" />
            <span class="legend-label">{{ seg.label }}</span>
            <span class="legend-value">{{ seg.count }} ({{ seg.pct }}%)</span>
          </li>
        </ul>
      </div>
      <p v-else class="text-medium-emphasis text-body-2 mb-0">No unresolved tickets.</p>
    </v-card-text>
  </v-card>
</template>

<style scoped>
.donut-layout {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: 1.5rem;
}

.donut-ring {
  width: 140px;
  height: 140px;
  border-radius: 50%;
  flex-shrink: 0;
}

.donut-hole {
  width: 88px;
  height: 88px;
  margin: 26px;
  border-radius: 50%;
  background: rgb(var(--v-theme-surface));
  display: flex;
  align-items: center;
  justify-content: center;
}

.donut-total {
  font-size: 24px;
  font-weight: 700;
  color: #111827;
}

.donut-legend {
  list-style: none;
  margin: 0;
  padding: 0;
  flex: 1 1 160px;
  display: flex;
  flex-direction: column;
  gap: 0.5rem;
}

.donut-legend li {
  display: grid;
  grid-template-columns: 12px 1fr auto;
  gap: 0.5rem;
  align-items: center;
  font-size: 0.8125rem;
}

.legend-swatch {
  width: 12px;
  height: 12px;
  border-radius: 2px;
}

.legend-label {
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.legend-value {
  color: rgba(var(--v-theme-on-surface), 0.65);
  white-space: nowrap;
}
</style>
