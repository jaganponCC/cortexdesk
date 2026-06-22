<script setup lang="ts">
import { computed, onMounted, onUnmounted, ref, watch } from "vue";
import { useRoute } from "vue-router";
import AppNavbar from "@/components/AppNavbar.vue";
import AppSidebar from "@/components/AppSidebar.vue";
import AppToast from "@/components/AppToast.vue";
import { useNotificationsStore } from "@/stores/notifications";
import { useWorkspaceStore } from "@/stores/workspace";

const route = useRoute();
const drawer = ref(true);
const ws = useWorkspaceStore();
const notifications = useNotificationsStore();

const isKnowledgeBasePage = computed(() => route.path.startsWith("/kb"));
const workspaceHostDenied = computed(() => !!ws.context?.workspace_host_denied);

function onPageShow(event: PageTransitionEvent) {
  if (event.persisted) {
    void ws.fetchContext();
  }
}

onMounted(async () => {
  window.addEventListener("pageshow", onPageShow);
  await ws.fetchContext();
  notifications.subscribe();
});

onUnmounted(() => {
  window.removeEventListener("pageshow", onPageShow);
});

watch(
  () => ws.activeOrganization,
  () => {
    if (notifications.subscribed) {
      void notifications.fetch();
    }
  }
);
</script>

<template>
  <v-app class="adminrevamp-theme">
    <AppSidebar v-model:drawer="drawer" />
    <AppNavbar @toggle-drawer="drawer = !drawer" />

    <v-main class="hub-main">
      <v-container
        fluid
        :class="['hub-container', isKnowledgeBasePage ? 'hub-container--kb' : '']"
      >
        <v-alert
          v-if="workspaceHostDenied"
          type="error"
          variant="tonal"
          class="mb-4"
          :title="`No access to ${ws.context?.workspace_host_organization_name || 'this workspace'}`"
          text="Your account is not a member of this organisation. Sign in on your organisation's workspace URL or ask an admin to add you."
        />
        <router-view v-else />
      </v-container>
    </v-main>
    <AppToast />
  </v-app>
</template>

<style scoped>
.hub-container--kb {
  width: 100%;
  max-width: none;
}
</style>
