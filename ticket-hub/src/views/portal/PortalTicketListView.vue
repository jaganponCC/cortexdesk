<script setup lang="ts">
import { onMounted } from "vue";
import { useRouter } from "vue-router";
import { useCustomerPortalStore } from "@/stores/customerPortal";

const portal = useCustomerPortalStore();
const router = useRouter();

onMounted(() => portal.fetchTickets());
</script>

<template>
  <div>
    <div class="d-flex justify-end mb-4">
      <v-btn color="primary" prepend-icon="mdi-plus" @click="router.push({ name: 'portal-ticket-new' })">
        New ticket
      </v-btn>
    </div>

    <v-alert v-if="portal.error" type="error" variant="tonal" :text="portal.error" class="mb-4" />

    <v-skeleton-loader v-if="portal.loading" type="table-row@5" />

    <SearchableDataTable
      v-else
      :items="portal.tickets"
      :headers="[
        { title: 'ID', key: 'name' },
        { title: 'Subject', key: 'subject' },
        { title: 'Status', key: 'status' },
        { title: 'Priority', key: 'priority' },
        { title: 'Updated', key: 'modified' },
      ]"
      density="compact"
      hover
      @click:row="(_e, { item }) => router.push({ name: 'portal-ticket-detail', params: { id: item.name } })"
    >
      <template #no-data>
        <div class="text-center pa-8 text-medium-emphasis">No tickets yet.</div>
      </template>
    </SearchableDataTable>
  </div>
</template>
