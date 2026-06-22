<template>
  <SettingsLayoutBase
    :title="__('Ticket statuses')"
    :description="
      __(
        'Configure ticket lifecycle statuses. Open keeps the SLA running, Paused pauses it, and Resolved stops it.'
      )
    "
  >
    <template #header-actions>
      <Button
        :label="__('New')"
        theme="gray"
        variant="solid"
        icon-left="plus"
        @click="openNew"
      />
    </template>
    <template #content>
      <div v-if="statuses.loading" class="flex justify-center py-16">
        <LoadingIndicator class="w-4" />
      </div>
      <div v-else-if="!sortedStatuses.length" class="text-sm text-ink-gray-6">
        {{ __("No ticket statuses found. Run site setup or create one.") }}
      </div>
      <div v-else class="w-full -ms-2">
        <div class="flex text-sm text-ink-gray-5 ms-2 gap-4">
          <p class="flex-1">{{ __("Status") }}</p>
          <p class="w-24">{{ __("Category") }}</p>
          <p class="w-16">{{ __("Order") }}</p>
        </div>
        <hr class="mx-2 mt-2" />
        <template v-for="(status, index) in sortedStatuses" :key="status.name">
          <div
            class="flex items-center cursor-pointer hover:bg-surface-menu-bar rounded min-h-12"
            @click="emit('edit', status.name)"
          >
            <div class="flex-1 py-3 ps-2 flex items-center gap-2">
              <IndicatorIcon :class="status.parsed_color" />
              <span class="text-base text-ink-gray-8 font-medium">
                {{ status.label_agent }}
              </span>
              <Badge v-if="!status.enabled" :label="__('Disabled')" />
            </div>
            <span class="w-24 text-sm text-ink-gray-6">{{ status.category }}</span>
            <span class="w-16 text-sm text-ink-gray-6 pe-2">{{ status.order }}</span>
          </div>
          <hr v-if="index !== sortedStatuses.length - 1" class="mx-2" />
        </template>
      </div>
    </template>
  </SettingsLayoutBase>
</template>

<script setup lang="ts">
import SettingsLayoutBase from "@/components/layouts/SettingsLayoutBase.vue";
import { IndicatorIcon } from "@/components/icons";
import { useTicketStatusStore } from "@/stores/ticketStatus";
import { HDTicketStatus } from "@/types/doctypes";
import { Badge, Button, LoadingIndicator } from "frappe-ui";
import { computed, inject } from "vue";

const emit = defineEmits<{
  (e: "update:step", step: "list" | "edit"): void;
  (e: "edit", name: string): void;
}>();

const statuses = inject<ReturnType<typeof useTicketStatusStore>["statuses"]>(
  "ticketStatusesResource"
)!;

const sortedStatuses = computed(() => {
  const data = statuses.data || [];
  return [...data].sort(
    (a: HDTicketStatus, b: HDTicketStatus) => (a.order || 0) - (b.order || 0)
  );
});

function openNew() {
  emit("edit", "");
}
</script>
