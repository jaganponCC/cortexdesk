<script setup lang="ts">
import { computed } from "vue";
import { RouterView, useRoute } from "vue-router";

const route = useRoute();

const pageTitle = computed(() => {
  if (route.name === "portal-kb" || String(route.name || "").startsWith("portal-kb")) {
    return "Knowledge base";
  }
  return "My support tickets";
});

const pageSubtitle = computed(() => {
  if (String(route.name || "").startsWith("portal-kb")) {
    return "Browse published help articles for your organisation.";
  }
  return "View and create tickets for your organisation.";
});
</script>

<template>
  <v-container class="py-6" style="max-width: 960px">
    <header class="mb-4">
      <h1 class="text-h5 font-weight-bold">{{ pageTitle }}</h1>
      <p class="text-body-2 text-medium-emphasis mb-3">{{ pageSubtitle }}</p>
      <v-tabs density="compact" color="primary">
        <v-tab :to="{ name: 'portal-tickets' }" exact>My tickets</v-tab>
        <v-tab :to="{ name: 'portal-kb' }">Knowledge base</v-tab>
      </v-tabs>
    </header>
    <RouterView />
  </v-container>
</template>
