<template>
  <img
    v-if="config.brandLogo"
    :src="config.brandLogo"
    alt="CortexCraft"
    class="h-8 w-auto max-w-[80px] shrink-0 object-contain object-left"
  />
  <CortexcraftIcon
    v-else-if="!sidebarStore.isExpanded"
    class="h-8 w-8 shrink-0"
  />
  <HDLogo v-else class="h-8 w-auto max-w-[80px] shrink-0" />
</template>

<script setup lang="ts">
import CortexcraftIcon from "@/assets/logos/CortexcraftIcon.vue";
import HDLogo from "@/assets/logos/HDLogo.vue";
import { useConfigStore } from "@/stores/config";
import { useSidebarStore } from "@/stores/sidebar";

const config = useConfigStore();
const sidebarStore = useSidebarStore();
</script>
