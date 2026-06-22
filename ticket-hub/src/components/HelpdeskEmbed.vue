<script setup lang="ts">
import { computed } from "vue";
import { useRoute } from "vue-router";

const route = useRoute();

const src = computed(() => {
  let path = (route.meta.helpdeskPath as string) || "/";
  if (path.includes(":id") && route.params.id) {
    path = path.replace(":id", String(route.params.id));
  }
  return `/helpdesk${path.startsWith("/") ? path : `/${path}`}`;
});
</script>

<template>
  <div class="helpdesk-embed">
    <v-alert
      type="info"
      variant="tonal"
      density="compact"
      class="mb-2"
      text="This view uses the legacy Helpdesk UI inside CortexDesk until fully ported to Vuetify."
    />
    <iframe :src="src" title="Helpdesk" class="helpdesk-embed__frame" />
  </div>
</template>

<style scoped>
.helpdesk-embed__frame {
  width: 100%;
  height: calc(100vh - 140px);
  border: 0;
  border-radius: 8px;
  background: rgb(var(--v-theme-surface));
}
</style>
