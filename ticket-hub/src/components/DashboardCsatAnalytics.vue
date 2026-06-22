<script setup lang="ts">
import { computed } from "vue";
import { useRouter } from "vue-router";
import type { CsatAnalytics } from "@/stores/dashboard";

const props = defineProps<{
  analytics: CsatAnalytics | null;
}>();

const router = useRouter();

const summary = computed(() => props.analytics?.summary);
const byTeam = computed(() => props.analytics?.by_team || []);
const byType = computed(() => props.analytics?.by_type || []);
const lowScores = computed(() => props.analytics?.low_scores || []);

const hasData = computed(
  () =>
    !!summary.value?.rated_count ||
    byTeam.value.length > 0 ||
    byType.value.length > 0
);

function maxRating(rows: Array<{ avg_rating?: number }>) {
  return Math.max(...rows.map((r) => Number(r.avg_rating || 0)), 5);
}

function barWidth(rating: number, rows: Array<{ avg_rating?: number }>) {
  return (rating / maxRating(rows)) * 100;
}

function deltaClass(delta: number | undefined, higherIsBetter = true) {
  if (delta === undefined || delta === 0) return "text-medium-emphasis";
  const improved = higherIsBetter ? delta > 0 : delta < 0;
  return improved ? "text-success" : "text-error";
}

function formatDelta(delta: number | undefined, suffix = "") {
  if (delta === undefined) return "";
  const sign = delta > 0 ? "+" : "";
  return `${sign}${delta}${suffix}`;
}

function openTicket(name: string) {
  router.push({ name: "ticket-detail", params: { id: name } });
}
</script>

<template>
  <div v-if="analytics" class="csat-analytics">
    <h3 class="text-subtitle-2 font-weight-bold mb-3">CSAT analytics</h3>

    <v-row v-if="summary" class="mb-4">
      <v-col cols="12" sm="4">
        <v-card variant="outlined" class="pa-4 h-100">
          <div class="text-caption text-medium-emphasis">Average rating</div>
          <div class="csat-metric">{{ summary.avg_rating }}<span class="csat-suffix">/5</span></div>
          <div class="text-caption mt-1" :class="deltaClass(summary.avg_rating_delta)">
            {{ formatDelta(summary.avg_rating_delta, " vs prior period") }}
          </div>
        </v-card>
      </v-col>
      <v-col cols="12" sm="4">
        <v-card variant="outlined" class="pa-4 h-100">
          <div class="text-caption text-medium-emphasis">Response rate</div>
          <div class="csat-metric">{{ summary.response_rate }}<span class="csat-suffix">%</span></div>
          <div class="text-caption mt-1" :class="deltaClass(summary.response_rate_delta)">
            {{ formatDelta(summary.response_rate_delta, "% vs prior period") }}
          </div>
          <div class="text-caption text-medium-emphasis mt-1">
            {{ summary.rated_count }} of {{ summary.resolved_count }} resolved tickets rated
          </div>
        </v-card>
      </v-col>
      <v-col cols="12" sm="4">
        <v-card variant="outlined" class="pa-4 h-100">
          <div class="text-caption text-medium-emphasis">Rated tickets</div>
          <div class="csat-metric">{{ summary.rated_count }}</div>
          <div class="text-caption mt-1" :class="deltaClass(summary.rated_count_delta)">
            {{ formatDelta(summary.rated_count_delta, " vs prior period") }}
          </div>
        </v-card>
      </v-col>
    </v-row>

    <p v-if="!hasData" class="text-medium-emphasis text-body-2 mb-0">
      No customer feedback in the selected period.
    </p>

    <v-row v-else class="mb-2">
      <v-col cols="12" md="6">
        <v-card variant="outlined" class="h-100">
          <v-card-title class="text-subtitle-2">CSAT by team</v-card-title>
          <v-card-text>
            <div v-if="byTeam.length" class="breakdown-rows">
              <div v-for="(row, idx) in byTeam" :key="`team-${idx}`" class="breakdown-row">
                <div class="d-flex justify-space-between text-caption mb-1 gap-2">
                  <span class="text-truncate">{{ row.team }}</span>
                  <span class="flex-shrink-0 text-medium-emphasis">
                    {{ row.avg_rating }}/5 · {{ row.count }}
                  </span>
                </div>
                <div class="bar-track">
                  <div
                    class="bar-fill"
                    :style="{ width: `${barWidth(Number(row.avg_rating), byTeam)}%` }"
                  />
                </div>
              </div>
            </div>
            <p v-else class="text-medium-emphasis text-body-2 mb-0">No team ratings yet.</p>
          </v-card-text>
        </v-card>
      </v-col>

      <v-col cols="12" md="6">
        <v-card variant="outlined" class="h-100">
          <v-card-title class="text-subtitle-2">CSAT by ticket type</v-card-title>
          <v-card-text>
            <div v-if="byType.length" class="breakdown-rows">
              <div v-for="(row, idx) in byType" :key="`type-${idx}`" class="breakdown-row">
                <div class="d-flex justify-space-between text-caption mb-1 gap-2">
                  <span class="text-truncate">{{ row.category }}</span>
                  <span class="flex-shrink-0 text-medium-emphasis">
                    {{ row.avg_rating }}/5 · {{ row.count }}
                  </span>
                </div>
                <div class="bar-track">
                  <div
                    class="bar-fill"
                    :style="{ width: `${barWidth(Number(row.avg_rating), byType)}%` }"
                  />
                </div>
              </div>
            </div>
            <p v-else class="text-medium-emphasis text-body-2 mb-0">No type ratings yet.</p>
          </v-card-text>
        </v-card>
      </v-col>
    </v-row>

    <v-card v-if="lowScores.length" variant="outlined">
      <v-card-title class="text-subtitle-2">Low scores (2 stars or below)</v-card-title>
      <v-card-text class="pa-0">
        <v-table density="compact">
          <thead>
            <tr>
              <th>Ticket</th>
              <th class="text-end">Rating</th>
              <th class="text-end d-none d-sm-table-cell">Modified</th>
            </tr>
          </thead>
          <tbody>
            <tr
              v-for="row in lowScores"
              :key="row.name"
              class="low-score-row"
              tabindex="0"
              @click="openTicket(row.name)"
              @keydown.enter="openTicket(row.name)"
            >
              <td>
                <span class="ticket-id text-medium-emphasis">{{ row.name }}</span>
                {{ row.subject }}
              </td>
              <td class="text-end">{{ row.stars }}/5</td>
              <td class="text-end d-none d-sm-table-cell text-medium-emphasis">
                {{ row.modified }}
              </td>
            </tr>
          </tbody>
        </v-table>
      </v-card-text>
    </v-card>
  </div>
</template>

<style scoped>
.csat-metric {
  margin-top: 0.25rem;
  font-size: 1.75rem;
  font-weight: 700;
  color: rgb(var(--v-theme-metric));
}

.csat-suffix {
  font-size: 1rem;
  font-weight: 500;
  color: rgba(var(--v-theme-on-surface), 0.55);
}

.breakdown-rows {
  display: flex;
  flex-direction: column;
  gap: 12px;
}

.bar-track {
  height: 8px;
  border-radius: 999px;
  background: rgba(var(--v-theme-on-surface), 0.06);
  overflow: hidden;
}

.bar-fill {
  height: 100%;
  border-radius: 999px;
  background: rgb(var(--v-theme-metric));
  min-width: 4px;
}

.low-score-row {
  cursor: pointer;
}

.low-score-row:hover {
  background: rgba(var(--v-theme-on-surface), 0.04);
}

.ticket-id {
  margin-right: 0.5rem;
  font-size: 0.75rem;
}
</style>
