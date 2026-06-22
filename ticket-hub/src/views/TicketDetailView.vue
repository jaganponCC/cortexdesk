<script setup lang="ts">
import { onBeforeUnmount, onMounted, ref, watch } from "vue";
import { useRoute, useRouter } from "vue-router";
import TicketActivityFeed from "@/components/TicketActivityFeed.vue";
import TicketContextPanel from "@/components/TicketContextPanel.vue";
import TicketEpicPanel from "@/components/TicketEpicPanel.vue";
import TicketLifecyclePanel from "@/components/TicketLifecyclePanel.vue";
import TicketSplitDialog from "@/components/TicketSplitDialog.vue";
import TicketSuggestedArticles from "@/components/TicketSuggestedArticles.vue";
import TicketReplyComposer from "@/components/TicketReplyComposer.vue";
import TicketStatusChip from "@/components/TicketStatusChip.vue";
import { useTicketDetailStore } from "@/stores/ticketDetail";
import { useNotificationsStore } from "@/stores/notifications";
import { useToastStore } from "@/stores/toast";

const route = useRoute();
const router = useRouter();
const detail = useTicketDetailStore();
const notifications = useNotificationsStore();
const toast = useToastStore();
const splitDialog = ref(false);
const splitCommunicationId = ref("");

async function loadFromRoute() {
  const id = String(route.params.id || "");
  if (!id) return;
  await detail.load(id);
  await notifications.markTicketRead(id);
}

onMounted(loadFromRoute);
watch(() => route.params.id, loadFromRoute);
onBeforeUnmount(() => detail.reset());

async function onAssigned() {
  await detail.reloadAssignees();
}

async function onSaveCustomFields(values: Parameters<typeof detail.saveCustomFields>[0]) {
  try {
    const ok = await detail.saveCustomFields(values);
    if (ok) toast.success("Custom fields saved");
  } catch {
    if (detail.error) toast.error(detail.error);
  }
}

function openSplit(communicationId: string) {
  splitCommunicationId.value = communicationId;
  splitDialog.value = true;
}

async function onSplitComplete(newTicketId: string) {
  await router.push({ name: "ticket-detail", params: { id: newTicketId } });
}

async function closeTicket() {
  if (!detail.doc || !confirm(`Close ticket ${detail.doc.name}?`)) return;
  const ok = await detail.closeTicket();
  if (ok) await detail.load(detail.doc.name);
}
</script>

<template>
  <div class="ticket-detail-layout gitlab-issue-detail">
    <v-btn
      variant="text"
      prepend-icon="mdi-chevron-left"
      class="mb-2 gitlab-issue-detail__back"
      aria-label="Back to ticket list"
      @click="router.push({ name: 'tickets' })"
    >
      Tickets
    </v-btn>

    <v-alert v-if="detail.error" type="error" variant="tonal" :text="detail.error" class="mb-4" />

    <v-skeleton-loader v-if="detail.loading && !detail.doc" type="heading, article" />

    <template v-else-if="detail.doc">
      <header class="gitlab-issue-header">
        <nav class="gitlab-issue-header__breadcrumb" aria-label="Breadcrumb">
          <span
            class="gitlab-issue-header__crumb-link"
            role="link"
            tabindex="0"
            @click="router.push({ name: 'tickets' })"
            @keyup.enter="router.push({ name: 'tickets' })"
          >
            Tickets
          </span>
          <span aria-hidden="true"> › </span>
          <span>#{{ detail.doc.name }}</span>
        </nav>

        <div class="gitlab-issue-header__title-row">
          <span class="gitlab-issue-id-badge">#{{ detail.doc.name }}</span>
          <h1 class="gitlab-issue-header__title">{{ detail.doc.subject }}</h1>
        </div>

        <div class="gitlab-issue-header__meta">
          <TicketStatusChip :status="detail.doc.status" />
          <v-chip
            v-if="detail.doc.priority"
            size="small"
            variant="outlined"
            prepend-icon="mdi-flag-outline"
          >
            {{ detail.doc.priority }}
          </v-chip>
          <v-chip
            v-if="detail.doc.ticket_type"
            size="small"
            variant="outlined"
          >
            {{ detail.doc.ticket_type }}
          </v-chip>
          <v-spacer />
          <v-btn
            icon="mdi-refresh"
            variant="text"
            size="small"
            aria-label="Refresh ticket"
            :loading="detail.loading"
            @click="detail.load(detail.doc.name)"
          />
          <v-btn
            v-if="detail.doc.status !== 'Closed' && detail.canClose"
            prepend-icon="mdi-archive-arrow-down-outline"
            variant="tonal"
            color="secondary"
            size="small"
            aria-label="Close ticket"
            :loading="detail.saving"
            @click="closeTicket"
          >
            Close
          </v-btn>
        </div>
      </header>

      <div class="ticket-detail-grid">
        <section class="ticket-thread" aria-label="Ticket conversation">
          <v-card class="gitlab-issue-thread" :border="false">
            <v-card-title>Activity</v-card-title>
            <v-card-text class="pa-0">
              <div class="pa-4">
                <TicketActivityFeed
                  :items="detail.timeline"
                  :loading="detail.loading"
                  allow-split
                  @split-from="openSplit"
                />
              </div>
            </v-card-text>
            <v-divider />
            <v-card-text>
              <TicketReplyComposer
                :ticket-id="detail.doc?.name"
                :saving="detail.saving"
                @reply="(p) => detail.replyViaAgent(p.message, p.attachments)"
                @comment="(p) => detail.addComment(p.content, p.attachments)"
              />
            </v-card-text>
          </v-card>
        </section>

        <aside class="ticket-context issue-sidebar" aria-label="Ticket context">
          <TicketEpicPanel v-if="detail.doc" :ticket-id="detail.doc.name" />
          <TicketContextPanel
            :doc="detail.doc"
            :contact="detail.contact"
            :assignees="detail.assignees"
            :saving="detail.saving"
            :can-close="detail.canClose"
            :closed-statuses="detail.closedStatuses"
            :creator-label="detail.creatorLabel"
            :ticket-files="detail.ticketFiles"
            :form-scripts="detail.formScripts"
            @apply-changes="(p) => detail.applyFieldChanges(p.status, p.priority, p.project)"
            @save-custom-fields="onSaveCustomFields"
            @assigned="onAssigned"
          />
          <TicketLifecyclePanel
            v-if="detail.doc"
            :ticket-id="detail.doc.name"
            :saving="detail.saving"
          />
          <TicketSuggestedArticles v-if="detail.doc" :ticket-id="detail.doc.name" />
        </aside>
      </div>

      <TicketSplitDialog
        v-if="detail.doc"
        v-model="splitDialog"
        :ticket-id="detail.doc.name"
        :communication-id="splitCommunicationId"
        @split="onSplitComplete"
      />
    </template>
  </div>
</template>

<style scoped>
.ticket-detail-grid {
  display: grid;
  grid-template-columns: minmax(0, 1fr) minmax(var(--gl-sidebar-width, 320px), 340px);
  gap: 16px;
  align-items: start;
}

@media (max-width: 1023px) {
  .ticket-detail-grid {
    grid-template-columns: 1fr;
  }
}
</style>
