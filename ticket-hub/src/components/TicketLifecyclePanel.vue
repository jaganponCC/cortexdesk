<script setup lang="ts">
import IssueSidebarBlock from "@/components/IssueSidebarBlock.vue";
import { computed, onMounted, ref, watch } from "vue";
import { useRouter } from "vue-router";
import { frappeCall } from "@/api/frappe";

export interface TicketLink {
  name: string;
  source_ticket: string;
  target_ticket: string;
  link_type: string;
}

export interface TimeLogRow {
  name: string;
  user: string;
  hours: number;
  note?: string;
  logged_on: string;
}

export interface TimeSummary {
  time_estimate: number;
  time_logged: number;
  time_remaining: number;
}

export interface LifecycleContext {
  due_date?: string | null;
  weight?: number;
  health_status?: string;
  is_confidential?: number;
  time_estimate?: number;
  milestone?: string;
  parent_ticket?: string;
  parent_info?: { name: string; subject: string; status: string; milestone?: string } | null;
  hierarchy?: {
    child_count: number;
    closed_count: number;
    weight_total: number;
    is_parent: boolean;
    has_parent: boolean;
  };
  sub_tasks?: { name: string; subject: string; status: string }[];
  tags: string[];
  links: TicketLink[];
  time_logs: TimeLogRow[];
  time_summary: TimeSummary;
}

const props = defineProps<{
  ticketId: string;
  saving?: boolean;
}>();

const emit = defineEmits<{
  updated: [];
}>();

const router = useRouter();
const loading = ref(false);
const ctx = ref<LifecycleContext | null>(null);
const newTag = ref("");
const linkTarget = ref("");
const linkType = ref("relates to");
const mergeTarget = ref("");
const mergeDialog = ref(false);
const logHours = ref<number | null>(null);
const logNote = ref("");
const localDueDate = ref("");
const localWeight = ref<number | null>(null);
const localHealth = ref("");
const localConfidential = ref(false);
const localEstimate = ref<number | null>(null);
const localMilestone = ref("");

const linkTypes = [
  { title: "Relates to", value: "relates to" },
  { title: "Blocks", value: "blocks" },
  { title: "Is blocked by", value: "is blocked by" },
  { title: "Duplicates", value: "duplicates" },
];

const healthOptions = [
  { title: "—", value: "" },
  { title: "On Track", value: "On Track" },
  { title: "Needs Attention", value: "Needs Attention" },
  { title: "At Risk", value: "At Risk" },
];

const timeSummary = computed(() => ctx.value?.time_summary);

async function load() {
  if (!props.ticketId) return;
  loading.value = true;
  try {
    ctx.value = await frappeCall<LifecycleContext>(
      "helpdesk.api.ticket_lifecycle.get_lifecycle_context",
      { ticket: props.ticketId }
    );
    localDueDate.value = ctx.value.due_date || "";
    localWeight.value = ctx.value.weight ?? null;
    localHealth.value = ctx.value.health_status || "";
    localConfidential.value = !!ctx.value.is_confidential;
    localEstimate.value = ctx.value.time_estimate ?? null;
    localMilestone.value = ctx.value.milestone || "";
  } finally {
    loading.value = false;
  }
}

async function saveFields() {
  await frappeCall("helpdesk.api.ticket_lifecycle.update_lifecycle_fields", {
    ticket: props.ticketId,
    fields: {
      due_date: localDueDate.value || null,
      weight: localWeight.value ?? 0,
      health_status: localHealth.value || null,
      is_confidential: localConfidential.value ? 1 : 0,
      time_estimate: localEstimate.value ?? 0,
      milestone: localMilestone.value || null,
    },
  });
  await load();
  emit("updated");
}

async function addTag() {
  const tag = newTag.value.trim();
  if (!tag) return;
  await frappeCall("helpdesk.api.ticket_lifecycle.add_ticket_tag", {
    ticket: props.ticketId,
    tag,
  });
  newTag.value = "";
  await load();
}

async function removeTag(tag: string) {
  await frappeCall("helpdesk.api.ticket_lifecycle.remove_ticket_tag", {
    ticket: props.ticketId,
    tag,
  });
  await load();
}

async function addLink() {
  const target = linkTarget.value.trim();
  if (!target) return;
  await frappeCall("helpdesk.api.ticket_lifecycle.add_ticket_link", {
    source_ticket: props.ticketId,
    target_ticket: target,
    link_type: linkType.value,
  });
  linkTarget.value = "";
  await load();
}

async function removeLink(name: string) {
  await frappeCall("helpdesk.api.ticket_lifecycle.remove_ticket_link", { name });
  await load();
}

async function submitTimeLog() {
  if (!logHours.value || logHours.value <= 0) return;
  await frappeCall("helpdesk.api.ticket_lifecycle.log_time", {
    ticket: props.ticketId,
    hours: logHours.value,
    note: logNote.value || undefined,
  });
  logHours.value = null;
  logNote.value = "";
  await load();
}

async function deleteTimeLog(name: string) {
  await frappeCall("helpdesk.api.ticket_lifecycle.delete_time_log", { name });
  await load();
}

async function mergeTicket() {
  const target = mergeTarget.value.trim();
  if (!target || !confirm(`Merge this ticket into ${target}? The source will be closed.`)) return;
  await frappeCall("helpdesk.helpdesk.doctype.hd_ticket.api.merge_ticket", {
    source: props.ticketId,
    target,
  });
  mergeDialog.value = false;
  router.push({ name: "ticket-detail", params: { id: target } });
}

function openLinked(ticketId: string) {
  router.push({ name: "ticket-detail", params: { id: ticketId } });
}

onMounted(load);
watch(() => props.ticketId, load);
</script>

<template>
  <IssueSidebarBlock title="Planning & links" class="gitlab-lifecycle-panel">
    <template #actions>
      <v-btn
        icon="mdi-refresh"
        variant="text"
        size="x-small"
        :loading="loading"
        aria-label="Refresh lifecycle"
        @click="load"
      />
    </template>

    <v-skeleton-loader v-if="loading && !ctx" type="list-item@4" />

    <template v-else-if="ctx">
      <v-row dense>
        <v-col cols="12" sm="6">
          <v-text-field
            v-model="localDueDate"
            label="Due date"
            type="date"
            density="compact"
            variant="outlined"
            hide-details
            class="mb-2"
          />
        </v-col>
        <v-col cols="6" sm="3">
          <v-text-field
            v-model.number="localWeight"
            label="Weight"
            type="number"
            min="0"
            density="compact"
            variant="outlined"
            hide-details
            class="mb-2"
          />
        </v-col>
        <v-col cols="6" sm="3">
          <v-select
            v-model="localHealth"
            :items="healthOptions"
            label="Health"
            density="compact"
            variant="outlined"
            hide-details
            class="mb-2"
          />
        </v-col>
        <v-col cols="12" sm="6">
          <v-text-field
            v-model="localMilestone"
            label="Milestone"
            density="compact"
            variant="outlined"
            hide-details
            class="mb-2"
          />
        </v-col>
        <v-col cols="12" sm="6">
          <v-text-field
            v-model.number="localEstimate"
            label="Time estimate (hours)"
            type="number"
            min="0"
            step="0.25"
            density="compact"
            variant="outlined"
            hide-details
            class="mb-2"
          />
        </v-col>
        <v-col cols="12" sm="6" class="d-flex align-center">
          <v-checkbox
            v-model="localConfidential"
            label="Confidential"
            density="compact"
            hide-details
          />
        </v-col>
      </v-row>
      <v-btn
        size="small"
        variant="tonal"
        color="primary"
        :loading="saving"
        class="mb-4"
        @click="saveFields"
      >
        Save planning fields
      </v-btn>

      <div class="text-caption text-medium-emphasis mb-2">Tags</div>
        <div class="d-flex flex-wrap ga-1 mb-2">
          <v-chip
            v-for="tag in ctx.tags"
            :key="tag"
            size="small"
            closable
            @click:close="removeTag(tag)"
          >
            {{ tag }}
          </v-chip>
          <span v-if="!ctx.tags.length" class="text-caption text-medium-emphasis">No tags</span>
        </div>
        <div class="d-flex ga-2 mb-4">
          <v-text-field
            v-model="newTag"
            label="Add tag"
            density="compact"
            variant="outlined"
            hide-details
            class="flex-grow-1"
            @keyup.enter="addTag"
          />
          <v-btn variant="tonal" size="small" @click="addTag">Add</v-btn>
        </div>

        <div class="text-caption text-medium-emphasis mb-2">Linked tickets</div>
        <v-list v-if="ctx.links.length" density="compact" class="mb-2 pa-0">
          <v-list-item
            v-for="link in ctx.links"
            :key="link.name"
            :title="`${link.link_type}: ${link.source_ticket === ticketId ? link.target_ticket : link.source_ticket}`"
            @click="openLinked(link.source_ticket === ticketId ? link.target_ticket : link.source_ticket)"
          >
            <template #append>
              <v-btn
                icon="mdi-close"
                variant="text"
                size="x-small"
                aria-label="Remove link"
                @click.stop="removeLink(link.name)"
              />
            </template>
          </v-list-item>
        </v-list>
        <div class="d-flex flex-wrap ga-2 mb-2">
          <v-text-field
            v-model="linkTarget"
            label="Ticket ID"
            density="compact"
            variant="outlined"
            hide-details
            style="min-width: 120px; flex: 1"
          />
          <v-select
            v-model="linkType"
            :items="linkTypes"
            label="Type"
            density="compact"
            variant="outlined"
            hide-details
            style="min-width: 140px; flex: 1"
          />
          <v-btn variant="tonal" size="small" @click="addLink">Link</v-btn>
        </div>
        <v-btn
          variant="text"
          size="small"
          prepend-icon="mdi-call-merge"
          class="mb-4"
          @click="mergeDialog = true"
        >
          Merge into another ticket
        </v-btn>

        <div class="text-caption text-medium-emphasis mb-2">Time tracking</div>
        <div v-if="timeSummary" class="text-body-2 mb-2">
          Logged {{ timeSummary.time_logged }}h
          <span v-if="timeSummary.time_estimate">
            / {{ timeSummary.time_estimate }}h estimated
            ({{ timeSummary.time_remaining }}h remaining)
          </span>
        </div>
        <v-list v-if="ctx.time_logs.length" density="compact" class="mb-2 pa-0">
          <v-list-item
            v-for="log in ctx.time_logs"
            :key="log.name"
            :title="`${log.hours}h — ${log.user}`"
            :subtitle="log.note || log.logged_on"
          >
            <template #append>
              <v-btn
                icon="mdi-delete-outline"
                variant="text"
                size="x-small"
                aria-label="Delete time log"
                @click="deleteTimeLog(log.name)"
              />
            </template>
          </v-list-item>
        </v-list>
        <div class="d-flex flex-wrap ga-2">
          <v-text-field
            v-model.number="logHours"
            label="Hours"
            type="number"
            min="0.25"
            step="0.25"
            density="compact"
            variant="outlined"
            hide-details
            style="max-width: 100px"
          />
          <v-text-field
            v-model="logNote"
            label="Note"
            density="compact"
            variant="outlined"
            hide-details
            class="flex-grow-1"
          />
          <v-btn variant="tonal" size="small" color="primary" @click="submitTimeLog">Log time</v-btn>
      </div>
    </template>

    <v-dialog v-model="mergeDialog" max-width="420">
      <v-card>
        <v-card-title>Merge ticket</v-card-title>
        <v-card-text>
          <p class="text-body-2 mb-3">
            Move conversation and activity from this ticket into the target. This ticket will be
            closed.
          </p>
          <v-text-field
            v-model="mergeTarget"
            label="Target ticket ID"
            variant="outlined"
            density="compact"
          />
        </v-card-text>
        <v-card-actions>
          <v-spacer />
          <v-btn variant="text" @click="mergeDialog = false">Cancel</v-btn>
          <v-btn color="primary" variant="tonal" @click="mergeTicket">Merge</v-btn>
        </v-card-actions>
      </v-card>
    </v-dialog>
  </IssueSidebarBlock>
</template>
