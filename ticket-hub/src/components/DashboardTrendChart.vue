<script setup lang="ts">
import { computed } from "vue";

const props = defineProps<{
  title?: string;
  subtitle?: string;
  data?: Array<Record<string, unknown>>;
}>();

const seriesKeys = computed(() => {
  if (!props.data?.length) return [];
  return Object.keys(props.data[0]).filter((key) => key !== "date");
});

function value(row: Record<string, unknown>, key: string) {
  return Number(row[key] || 0);
}

function maxFor(key: string) {
  return Math.max(...(props.data || []).map((row) => value(row, key)), 1);
}
</script>

<template>
  <v-card variant="outlined" class="h-100">
    <v-card-title class="text-subtitle-2">{{ title }}</v-card-title>
    <v-card-subtitle v-if="subtitle" class="text-wrap">{{ subtitle }}</v-card-subtitle>
    <v-card-text>
      <div v-if="data?.length" class="trend-table">
        <div class="trend-header text-caption text-medium-emphasis">
          <span>Date</span>
          <span v-for="key in seriesKeys" :key="key">{{ key }}</span>
        </div>
        <div v-for="(row, idx) in data" :key="String(row.date || idx)" class="trend-row">
          <span class="text-caption">{{ row.date }}</span>
          <div v-for="key in seriesKeys" :key="key" class="trend-bar-cell">
            <span class="text-caption">{{ value(row, key) }}</span>
            <v-progress-linear
              :model-value="(value(row, key) / maxFor(key)) * 100"
              :color="key === seriesKeys[0] ? 'brand' : 'primary'"
              height="6"
              rounded
            />
          </div>
        </div>
      </div>
      <p v-else class="text-medium-emphasis text-body-2 mb-0">No trend data for this period.</p>
    </v-card-text>
  </v-card>
</template>

<style scoped>
.trend-table {
  display: flex;
  flex-direction: column;
  gap: 10px;
}

.trend-header,
.trend-row {
  display: grid;
  grid-template-columns: 96px repeat(auto-fit, minmax(80px, 1fr));
  gap: 8px;
  align-items: center;
}

.trend-bar-cell {
  display: flex;
  flex-direction: column;
  gap: 4px;
}
</style>
