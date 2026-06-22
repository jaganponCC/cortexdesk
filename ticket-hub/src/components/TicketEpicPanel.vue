<script setup lang="ts">
import { onMounted, ref, watch } from "vue";
import { useRouter } from "vue-router";
import IssueSidebarBlock from "@/components/IssueSidebarBlock.vue";
import TicketStatusChip from "@/components/TicketStatusChip.vue";
import { frappeCall } from "@/api/frappe";

export interface ParentTicketInfo {
  name: string;
  subject: string;
  status: string;
  milestone?: string;
}

export interface SubTaskRow {
  name: string;
  subject: string;
  status: string;
  priority?: string;
  status_category?: string;
  weight?: number;
}

export interface HierarchySummary {
  child_count: number;
  closed_count: number;
  weight_total: number;
  is_parent: boolean;
  has_parent: boolean;
}

export interface EpicContext {
  parent_ticket?: string;
  parent_info?: ParentTicketInfo | null;
  milestone?: string;
  weight?: number;
  sub_tasks?: SubTaskRow[];
  hierarchy?: HierarchySummary;
}

const props = defineProps<{
  ticketId: string;
}>();

const emit = defineEmits<{
  updated: [];
}>();

const router = useRouter();
const loading = ref(false);
const saving = ref(false);
const ctx = ref<EpicContext | null>(null);
const parentInput = ref("");

async function load() {
  if (!props.ticketId) return;
  loading.value = true;
  try {
    ctx.value = await frappeCall<EpicContext>(
      "helpdesk.api.ticket_lifecycle.get_lifecycle_context",
      { ticket: props.ticketId }
    );
    parentInput.value = ctx.value.parent_ticket || "";
  } finally {
    loading.value = false;
  }
}

async function saveParent() {
  saving.value = true;
  try {
    ctx.value = await frappeCall<EpicContext>(
      "helpdesk.api.ticket_lifecycle.update_lifecycle_fields",
      {
        ticket: props.ticketId,
        fields: { parent_ticket: parentInput.value.trim() || null },
      }
    );
    parentInput.value = ctx.value.parent_ticket || "";
    emit("updated");
  } finally {
    saving.value = false;
  }
}

function openTicket(id: string) {
  router.push({ name: "ticket-detail", params: { id } });
}

function childProgressPercent(): number {
  const h = ctx.value?.hierarchy;
  if (!h?.child_count) return 0;
  return Math.round((h.closed_count / h.child_count) * 100);
}

onMounted(load);
watch(() => props.ticketId, load);
</script>

<template>
  <IssueSidebarBlock title="Epic & hierarchy" class="gitlab-epic-panel">
    <template #actions>
      <v-btn
        icon="mdi-refresh"
        variant="text"
        size="x-small"
        :loading="loading"
        aria-label="Refresh hierarchy"
        @click="load"
      />
    </template>

    <v-skeleton-loader v-if="loading && !ctx" type="list-item@2" />

    <template v-else-if="ctx">
      <div v-if="ctx.parent_info" class="mb-3">
        <div class="gitlab-epic-parent__label mb-1">Parent</div>
        <a
          class="gitlab-epic-parent"
          href="#"
          @click.prevent="openTicket(ctx.parent_info!.name)"
        >
          <span class="gitlab-epic-parent__id">#{{ ctx.parent_info.name }}</span>
          <span class="gitlab-epic-parent__subject">{{ ctx.parent_info.subject }}</span>
          <div class="mt-1">
            <TicketStatusChip :status="ctx.parent_info.status" />
          </div>
        </a>
      </div>

      <div v-else class="mb-3">
        <div class="text-caption text-medium-emphasis mb-2">Parent ticket</div>
        <div class="d-flex ga-2">
          <v-text-field
            v-model="parentInput"
            placeholder="Ticket ID"
            density="compact"
            variant="outlined"
            hide-details
            class="flex-grow-1"
            @keyup.enter="saveParent"
          />
          <v-btn
            size="small"
            variant="tonal"
            color="primary"
            :loading="saving"
            @click="saveParent"
          >
            Set
          </v-btn>
        </div>
      </div>

      <div v-if="ctx.milestone" class="mb-3">
        <div class="text-caption text-medium-emphasis mb-1">Milestone</div>
        <v-chip size="small" variant="outlined" prepend-icon="mdi-flag-outline">
          {{ ctx.milestone }}
        </v-chip>
      </div>

      <div v-if="ctx.hierarchy?.is_parent">
        <div class="d-flex align-center justify-space-between mb-2">
          <span class="text-caption text-medium-emphasis">Child items</span>
          <span class="text-caption">{{ ctx.hierarchy.child_count }}</span>
        </div>

        <div v-if="ctx.hierarchy.child_count" class="gitlab-epic-progress mb-3">
          <div class="gitlab-epic-progress__label">
            {{ ctx.hierarchy.closed_count }} of {{ ctx.hierarchy.child_count }} closed
            <span v-if="ctx.hierarchy.weight_total"> · {{ ctx.hierarchy.weight_total }} weight</span>
          </div>
          <v-progress-linear
            :model-value="childProgressPercent()"
            color="primary"
            height="6"
            rounded
          />
        </div>

        <div v-if="ctx.sub_tasks?.length">
          <div
            v-for="task in ctx.sub_tasks"
            :key="task.name"
            class="gitlab-epic-child"
            role="link"
            tabindex="0"
            @click="openTicket(task.name)"
            @keyup.enter="openTicket(task.name)"
          >
            <span class="gitlab-epic-child__id">#{{ task.name }}</span>
            <span class="gitlab-epic-child__subject">{{ task.subject }}</span>
            <TicketStatusChip :status="task.status" />
          </div>
        </div>
        <p v-else class="text-caption text-medium-emphasis mb-0">No child items yet.</p>
      </div>
    </template>
  </IssueSidebarBlock>
</template>
