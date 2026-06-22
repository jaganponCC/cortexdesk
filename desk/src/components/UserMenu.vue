<template>
  <Dropdown :options="options">
    <template #default="{ open }">
      <button
        class="flex rounded-md duration-300 ease-in-out"
        :class="
          !sidebarStore.isExpanded
            ? 'h-12 w-auto items-center px-0 py-2'
            : open
              ? 'w-full flex-col items-start px-2 py-2 bg-surface-white shadow-sm'
              : 'w-full flex-col items-start px-2 py-2 hover:bg-surface-gray-3'
        "
      >
        <BrandLogo />
        <div
          v-if="sidebarStore.isExpanded"
          class="mt-1.5 flex w-full min-w-0 items-center gap-1.5"
        >
          <div class="min-w-0 flex-1 text-start">
            <div
              v-if="config.brandLogo"
              class="text-base font-medium leading-tight text-ink-gray-9"
            >
              {{ config.brandName }}
            </div>
            <div
              class="text-sm leading-snug text-ink-gray-7"
              :class="config.brandLogo ? 'mt-0.5' : ''"
            >
              {{ authStore.userName }}
            </div>
          </div>
          <FeatherIcon
            name="chevron-down"
            class="h-4 w-4 shrink-0 text-ink-gray-5"
            aria-hidden="true"
          />
        </div>
      </button>
    </template>
  </Dropdown>
</template>

<script setup lang="ts">
import BrandLogo from "@/components/BrandLogo.vue";
import { useAuthStore } from "@/stores/auth";
import { useConfigStore } from "@/stores/config";
import { useSidebarStore } from "@/stores/sidebar";
import { Dropdown } from "frappe-ui";

const config = useConfigStore();

defineProps({
  options: {
    type: Array,
    required: true,
  },
});

const authStore = useAuthStore();
const sidebarStore = useSidebarStore();
</script>
