<template>
  <div class="flex h-screen w-full max-w-full overflow-hidden">
    <Sidebar />
    <div class="flex-1 flex flex-col min-h-0 min-w-0 h-full overflow-hidden relative">
      <AppHeader />
      <OrganizationBanner />
      <div class="flex-1 min-h-0 overflow-auto">
        <slot />
      </div>
    </div>
    <Notifications />
    <CommandPalette />
  </div>
</template>
<script setup>
import { Notifications, CommandPalette } from "@/components";
import OrganizationBanner from "@/components/organization/OrganizationBanner.vue";
import AppHeader from "./AppHeader.vue";
import Sidebar from "./Sidebar.vue";
</script>
