<template>
  <div class="flex flex-1 min-h-0 overflow-x-auto overflow-y-hidden px-5 pb-4 gap-4">
    <div
      v-for="column in columns"
      :key="column.value"
      class="flex w-72 shrink-0 flex-col max-h-full"
    >
      <div
        class="mb-3 flex items-center justify-between rounded-lg border border-outline-gray-2 bg-surface-gray-1 px-3 py-2"
      >
        <div class="flex items-center gap-2 min-w-0">
          <span
            v-if="statusMeta(column.value)"
            class="size-2 shrink-0 rounded-full"
            :class="statusMeta(column.value)?.parsed_color?.[1]"
          />
          <span class="truncate text-sm font-medium text-ink-gray-8">
            {{ column.label || __("Unassigned") }}
          </span>
        </div>
        <span class="text-xs text-ink-gray-5 shrink-0">
          {{ columnCards[column.value]?.length || 0 }}
        </span>
      </div>

      <draggable
        :list="columnCards[column.value]"
        item-key="name"
        group="hd-ticket-kanban"
        class="flex flex-1 flex-col gap-2 overflow-y-auto min-h-[120px] rounded-lg bg-surface-gray-1/60 p-2"
        ghost-class="opacity-50"
        :animation="180"
        @change="(evt) => handleDragChange(evt, column.value)"
      >
        <template #item="{ element }">
          <button
            type="button"
            class="w-full rounded-lg border border-outline-gray-2 bg-surface-white p-3 text-left shadow-sm transition hover:border-outline-gray-3 hover:shadow"
            @click="openTicket(element.name)"
          >
            <div class="flex items-start justify-between gap-2">
              <span class="text-xs font-medium text-ink-gray-5">
                #{{ element.name }}
              </span>
              <span
                v-if="element.priority"
                class="shrink-0 text-xs text-ink-gray-6"
              >
                {{ element.priority }}
              </span>
            </div>
            <p class="mt-1 line-clamp-2 text-sm font-medium text-ink-gray-9">
              {{ element.subject }}
            </p>
            <div class="mt-3 flex flex-col gap-2">
              <div
                v-if="assignees(element).length"
                class="flex items-center gap-2"
              >
                <MultipleAvatar
                  :avatars="assignees(element)"
                  size="sm"
                />
                <span class="truncate text-xs text-ink-gray-6">
                  {{ assigneeLabel(element) }}
                </span>
              </div>
              <div
                v-if="element.cc_organization"
                class="flex items-center gap-1.5 text-xs text-ink-gray-6"
              >
                <LucideBuilding2 class="size-3.5 shrink-0" />
                <span class="truncate">{{ element.cc_organization }}</span>
              </div>
            </div>
          </button>
        </template>
      </draggable>
    </div>
  </div>
</template>

<script setup lang="ts">
import MultipleAvatar from "@/components/MultipleAvatar.vue";
import { useTicketStatusStore } from "@/stores/ticketStatus";
import { __ } from "@/translation";
import { call, toast } from "frappe-ui";
import { computed, reactive, watch } from "vue";
import { useRoute, useRouter } from "vue-router";
import Draggable from "vuedraggable";
import LucideBuilding2 from "~icons/lucide/building-2";

interface KanbanColumn {
  label: string;
  value: string;
}

interface KanbanTicket {
  name: string;
  subject?: string;
  status?: string;
  priority?: string;
  cc_organization?: string;
  _assign?: string | string[] | { name: string }[];
}

interface Props {
  tickets: KanbanTicket[];
  columns: KanbanColumn[];
  kanbanField?: string;
  doctype: string;
  rowRoute?: { name: string; prop: string };
}

const props = withDefaults(defineProps<Props>(), {
  kanbanField: "status",
});

const emit = defineEmits<{
  (e: "updated"): void;
}>();

const router = useRouter();
const route = useRoute();
const { getStatus } = useTicketStatusStore();

const columnCards = reactive<Record<string, KanbanTicket[]>>({});

function assignees(ticket: KanbanTicket): string[] {
  const raw = ticket._assign;
  if (!raw) return [];
  if (Array.isArray(raw)) {
    return raw.map((entry) =>
      typeof entry === "string" ? entry : entry?.name
    ).filter(Boolean) as string[];
  }
  try {
    const parsed = JSON.parse(raw);
    return Array.isArray(parsed) ? parsed : [];
  } catch {
    return [];
  }
}

function assigneeLabel(ticket: KanbanTicket): string {
  const users = assignees(ticket);
  if (!users.length) return __("Unassigned");
  if (users.length === 1) return users[0];
  return `${users.length} ${__("assignees")}`;
}

function statusMeta(status: string) {
  return getStatus(status);
}

function rebuildColumns() {
  const grouped: Record<string, KanbanTicket[]> = {};
  for (const column of props.columns) {
    grouped[column.value] = [];
  }

  for (const ticket of props.tickets) {
    const key = (ticket[props.kanbanField as keyof KanbanTicket] as string) || "";
    if (!grouped[key]) continue;
    grouped[key].push({ ...ticket });
  }

  Object.keys(columnCards).forEach((key) => delete columnCards[key]);
  Object.assign(columnCards, grouped);
}

watch(
  () => [props.tickets, props.columns],
  () => rebuildColumns(),
  { immediate: true, deep: true }
);

const columns = computed(() => props.columns);

async function handleDragChange(
  event: { added?: { element: KanbanTicket } },
  columnValue: string
) {
  if (!event.added?.element) return;

  const ticket = event.added.element;
  const previousStatus = ticket[props.kanbanField as keyof KanbanTicket];

  try {
    await call("helpdesk.api.doc.update_ticket_kanban_field", {
      doctype: props.doctype,
      name: ticket.name,
      field: props.kanbanField,
      value: columnValue,
    });
    ticket[props.kanbanField as keyof KanbanTicket] = columnValue as never;
    emit("updated");
  } catch {
    rebuildColumns();
    ticket[props.kanbanField as keyof KanbanTicket] = previousStatus as never;
    toast.error(__("Failed to update ticket status."));
  }
}

function openTicket(ticketId: string) {
  if (!props.rowRoute?.name) return;
  router.push({
    name: props.rowRoute.name,
    params: { [props.rowRoute.prop]: ticketId },
    query: route.query?.view ? { view: route.query.view as string } : {},
  });
}
</script>
