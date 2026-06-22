<script setup lang="ts">
import TicketAttachmentChips from "@/components/TicketAttachmentChips.vue";
import type { TimelineItem } from "@/utils/activities";

defineProps<{
  items: TimelineItem[];
  loading?: boolean;
  allowSplit?: boolean;
}>();

const emit = defineEmits<{
  splitFrom: [communicationId: string];
}>();

function canSplitItem(item: TimelineItem) {
  return item.key.startsWith("email-") && item.raw?.name;
}

function chipColor(kind: TimelineItem["kind"]) {
  if (kind === "ticket") return "success";
  if (kind === "comment") return "warning";
  if (kind === "email") return "primary";
  if (kind === "call") return "info";
  return "secondary";
}

function cardClass(kind: TimelineItem["kind"]) {
  if (kind === "comment") return "activity-internal";
  if (kind === "history") return "activity-history";
  if (kind === "ticket") return "activity-ticket";
  return "activity-public";
}

function useHtml(item: TimelineItem) {
  return Boolean(item.bodyHtml && item.bodyHtml.replace(/<[^>]+>/g, "").trim());
}
</script>

<template>
  <v-skeleton-loader v-if="loading" type="article@4" />
  <v-timeline v-else side="end" density="compact" truncate-line="both">
    <v-timeline-item
      v-for="item in items"
      :key="item.key"
      :dot-color="chipColor(item.kind)"
      size="small"
    >
      <v-card :class="cardClass(item.kind)" variant="outlined" class="mb-2">
        <v-card-title class="d-flex align-center justify-space-between py-2 px-3">
          <div class="d-flex align-center gap-2 flex-wrap">
            <span class="text-body-2 font-weight-medium">{{ item.title }}</span>
            <v-chip size="x-small" :color="chipColor(item.kind)" variant="tonal">
              {{ item.chipLabel }}
            </v-chip>
          </div>
          <div class="d-flex align-center gap-1">
            <v-btn
              v-if="allowSplit && canSplitItem(item)"
              size="x-small"
              variant="text"
              prepend-icon="mdi-call-split"
              @click.stop="emit('splitFrom', String(item.raw?.name))"
            >
              Split
            </v-btn>
            <span class="text-caption text-medium-emphasis">{{ item.creation }}</span>
          </div>
        </v-card-title>
        <v-card-text class="text-body-2 py-2 px-3 activity-body">
          <div
            v-if="useHtml(item)"
            class="activity-html"
            v-html="item.bodyHtml"
          />
          <template v-else>{{ item.body || "—" }}</template>
          <TicketAttachmentChips
            v-if="item.attachments?.length"
            :attachments="item.attachments"
          />
        </v-card-text>
      </v-card>
    </v-timeline-item>
  </v-timeline>
  <div v-if="!loading && !items.length" class="text-center pa-8 text-medium-emphasis">
    No activity yet.
  </div>
</template>

<style scoped>
.activity-internal {
  background: #fffbeb;
  border-color: #f59e0b;
  border-left-width: 4px;
}
.activity-ticket {
  background: #f0fdf4;
  border-color: #22c55e;
  border-left-width: 4px;
}
.activity-history {
  background: #f8fafc;
  border-color: #94a3b8;
  border-left-width: 4px;
}
.activity-public {
  background: #ffffff;
}
.activity-html :deep(p) {
  margin-bottom: 0.5rem;
}
.activity-html :deep(p:last-child) {
  margin-bottom: 0;
}
</style>
