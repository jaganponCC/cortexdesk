<script setup lang="ts">
import { onMounted, ref } from "vue";
import { frappeGetList } from "@/api/frappe";

interface CallLogRow {
  name: string;
  caller?: string;
  receiver?: string;
  duration?: number;
  type?: string;
  modified?: string;
}

const rows = ref<CallLogRow[]>([]);
const loading = ref(false);

onMounted(async () => {
  loading.value = true;
  try {
    rows.value = await frappeGetList<CallLogRow>("TP Call Log", {
      fields: ["name", "caller", "receiver", "duration", "type", "modified"],
      limit: 100,
      order_by: "modified desc",
    });
  } finally {
    loading.value = false;
  }
});
</script>

<template>
  <v-card>
    <v-card-title class="text-h6 font-weight-bold">Call logs</v-card-title>
    <SearchableDataTable
      :items="rows"
      :loading="loading"
      density="compact"
      :headers="[
        { title: 'Caller', key: 'caller' },
        { title: 'Receiver', key: 'receiver' },
        { title: 'Type', key: 'type' },
        { title: 'Duration', key: 'duration' },
        { title: 'Modified', key: 'modified' },
      ]"
    >
      <template #no-data>
        <div class="text-center pa-8 text-medium-emphasis">No call logs found.</div>
      </template>
    </SearchableDataTable>
  </v-card>
</template>
