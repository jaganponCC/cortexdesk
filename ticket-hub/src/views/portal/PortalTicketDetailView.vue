<script setup lang="ts">
import { onMounted, ref } from "vue";
import { useRoute, useRouter } from "vue-router";
import { useCustomerPortalStore } from "@/stores/customerPortal";

const route = useRoute();
const router = useRouter();
const portal = useCustomerPortalStore();
const reply = ref("");

onMounted(async () => {
  await portal.loadTicket(String(route.params.id));
});

async function sendReply() {
  const ok = await portal.reply(reply.value);
  if (ok) reply.value = "";
}
</script>

<template>
  <div>
    <v-btn variant="text" prepend-icon="mdi-arrow-left" class="mb-3" @click="router.push({ name: 'portal-tickets' })">
      Back
    </v-btn>

    <v-skeleton-loader v-if="portal.loading && !portal.current" type="article" />

    <template v-else-if="portal.current">
      <v-card variant="outlined">
        <v-card-title class="text-h6">{{ portal.current.subject }}</v-card-title>
        <v-card-subtitle>{{ portal.current.name }} · {{ portal.current.status }}</v-card-subtitle>
        <v-divider />
        <v-card-text class="text-body-2" style="white-space: pre-wrap">
          {{ portal.current.description || "—" }}
        </v-card-text>
        <v-divider />
        <v-card-text>
          <v-textarea v-model="reply" label="Reply" rows="3" density="compact" />
          <v-btn color="primary" :loading="portal.saving" :disabled="!reply.trim()" @click="sendReply">
            Send reply
          </v-btn>
        </v-card-text>
      </v-card>
    </template>
  </div>
</template>
