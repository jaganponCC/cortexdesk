<script setup lang="ts">
import { computed, reactive, ref, watch } from "vue";
import { useRouter } from "vue-router";
import draggable from "vuedraggable";
import TicketStatusChip from "@/components/TicketStatusChip.vue";
import { useTicketStore, type KanbanColumn, type KanbanTicket } from "@/stores/tickets";

const props = defineProps<{
  tickets: KanbanTicket[];
  columns: KanbanColumn[];
  groupByField?: string;
}>();

const emit = defineEmits<{
  updated: [];
}>();

const router = useRouter();
const tickets = useTicketStore();
const columnCards = reactive<Record<string, KanbanTicket[]>>({});
const updating = ref(false);

const groupField = computed(() => props.groupByField || "status");
const dragEnabled = computed(() => groupField.value === "status" || groupField.value === "priority");

const displayColumns = computed(() => {
  const columns = [...props.columns];
  // Status/priority columns come from the API — do not infer extra columns from
  // stale ticket field values (avoids priority names appearing on status board).
  if (groupField.value !== "assignee") {
    return columns;
  }
  const values = new Set(columns.map((col) => col.value));
  for (const ticket of props.tickets) {
    const key = groupKey(ticket);
    if (key !== undefined && !values.has(key)) {
      columns.push({ label: columnLabel(key), value: key });
      values.add(key);
    }
  }
  return columns;
});

function parseAssignees(raw: KanbanTicket["_assign"]): string[] {
  if (!raw) return [];
  if (Array.isArray(raw)) return raw.filter(Boolean) as string[];
  try {
    const parsed = JSON.parse(raw);
    return Array.isArray(parsed) ? parsed : [];
  } catch {
    return [];
  }
}

function groupKey(ticket: KanbanTicket): string {
  if (groupField.value === "assignee") {
    return parseAssignees(ticket._assign)[0] || "";
  }
  const value = (ticket as Record<string, unknown>)[groupField.value];
  return String(value ?? "");
}

function columnLabel(value: string): string {
  if (groupField.value === "assignee" && !value) return "Unassigned";
  return value;
}

function rebuildColumns() {
  const grouped: Record<string, KanbanTicket[]> = {};
  for (const column of displayColumns.value) {
    grouped[column.value] = [];
  }
  for (const ticket of props.tickets) {
    const key = groupKey(ticket);
    if (!grouped[key]) grouped[key] = [];
    grouped[key].push({ ...ticket });
  }
  Object.keys(columnCards).forEach((key) => delete columnCards[key]);
  Object.assign(columnCards, grouped);
}

watch(
  () => [props.tickets, displayColumns.value, groupField.value],
  () => {
    if (updating.value) return;
    rebuildColumns();
  },
  { immediate: true, deep: true }
);

async function handleDragChange(
  event: { added?: { element: KanbanTicket } },
  columnValue: string
) {
  if (!dragEnabled.value || !event.added?.element || updating.value) return;

  const field = groupField.value;
  const allowedValues = new Set(displayColumns.value.map((col) => col.value));
  if (!allowedValues.has(columnValue)) return;

  const ticket = event.added.element;
  const previousValue = String((ticket as Record<string, unknown>)[field] ?? "");

  if (previousValue === columnValue) return;

  updating.value = true;
  (ticket as Record<string, unknown>)[field] = columnValue;

  try {
    await tickets.updateKanbanField(ticket.name, field, columnValue);
    emit("updated");
  } catch {
    (ticket as Record<string, unknown>)[field] = previousValue;
    rebuildColumns();
  } finally {
    updating.value = false;
  }
}

function openTicket(ticketId: string) {
  router.push({ name: "ticket-detail", params: { id: ticketId } });
}
</script>

<template>
  <div class="gitlab-kanban" :key="groupField">
    <v-alert
      v-if="tickets.error"
      type="error"
      variant="tonal"
      class="ma-4 mb-0"
      :text="tickets.error"
    />

    <v-alert
      v-if="groupField === 'assignee'"
      type="info"
      variant="tonal"
      density="compact"
      class="ma-4 mb-0"
      text="Assignee board is read-only. Drag cards on status or priority boards to update tickets."
    />

    <div class="ticket-kanban">
      <div v-for="column in displayColumns" :key="column.value" class="ticket-kanban__column">
        <div class="ticket-kanban__column-header">
          <TicketStatusChip
            v-if="groupField === 'status'"
            :status="column.label || column.value"
          />
          <span v-else class="text-body-2 font-weight-medium">
            {{ column.label || column.value || "Unassigned" }}
          </span>
          <span class="text-caption text-medium-emphasis">
            {{ columnCards[column.value]?.length || 0 }}
          </span>
        </div>

        <draggable
          :list="columnCards[column.value]"
          item-key="name"
          group="ticket-kanban"
          class="ticket-kanban__cards"
          ghost-class="ticket-kanban__card--ghost"
          :animation="180"
          :disabled="updating || !dragEnabled"
          @change="(evt) => handleDragChange(evt, column.value)"
        >
          <template #item="{ element }">
            <v-card
              variant="outlined"
              class="ticket-kanban__card"
              @click="openTicket(element.name)"
            >
              <v-card-text class="pa-3">
                <div class="d-flex align-center justify-space-between mb-1 gap-2">
                  <span class="ticket-kanban__card-id">#{{ element.name }}</span>
                  <v-chip
                    v-if="element.priority"
                    size="x-small"
                    variant="outlined"
                    label
                  >
                    {{ element.priority }}
                  </v-chip>
                </div>
                <div class="text-body-2 font-weight-medium text-truncate-2">
                  {{ element.subject }}
                </div>
                <div
                  v-if="groupField !== 'assignee' && parseAssignees(element._assign).length"
                  class="text-caption text-medium-emphasis mt-2 text-truncate"
                >
                  {{ parseAssignees(element._assign).join(", ") }}
                </div>
                <div v-else-if="groupField !== 'status' && element.status" class="mt-2">
                  <TicketStatusChip :status="element.status" />
                </div>
              </v-card-text>
            </v-card>
          </template>
        </draggable>
      </div>
    </div>
  </div>
</template>

<style scoped>
.ticket-kanban {
  display: flex;
  gap: 16px;
  overflow-x: auto;
  padding: 16px;
  min-height: 420px;
}

.ticket-kanban__column {
  flex: 0 0 280px;
  display: flex;
  flex-direction: column;
  gap: 12px;
  max-height: 70vh;
}

.ticket-kanban__column-header {
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding: 8px 12px;
  border-radius: 4px;
}

.ticket-kanban__cards {
  display: flex;
  flex-direction: column;
  gap: 10px;
  overflow-y: auto;
  padding-bottom: 8px;
  min-height: 120px;
}

.ticket-kanban__card {
  cursor: grab;
}

.ticket-kanban__card--ghost {
  opacity: 0.45;
}

.text-truncate-2 {
  display: -webkit-box;
  -webkit-line-clamp: 2;
  -webkit-box-orient: vertical;
  overflow: hidden;
}
</style>
