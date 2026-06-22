<script setup lang="ts">
import { ref } from "vue";
import { useRouter } from "vue-router";
import { frappeCall } from "@/api/frappe";

interface SearchHit {
  id?: string;
  title?: string;
  content?: string;
  doctype?: string;
  reference_name?: string;
}

const router = useRouter();
const query = ref("");
const results = ref<SearchHit[]>([]);
const loading = ref(false);
const error = ref<string | null>(null);

async function search() {
  if (query.value.trim().length < 2) return;
  loading.value = true;
  error.value = null;
  try {
    const data = await frappeCall<{ results?: SearchHit[] } | SearchHit[]>(
      "helpdesk.api.search.search",
      { query: query.value.trim(), limit: 50 }
    );
    results.value = Array.isArray(data) ? data : data.results || [];
  } catch (e) {
    error.value = e instanceof Error ? e.message : "Search failed";
    results.value = [];
  } finally {
    loading.value = false;
  }
}

function openHit(hit: SearchHit) {
  const id = hit.reference_name || hit.id;
  if (!id) return;
  if (hit.doctype === "HD Ticket" || !hit.doctype) {
    router.push({ name: "ticket-detail", params: { id: String(id) } });
  }
}
</script>

<template>
  <v-card>
    <v-card-title class="text-h6 font-weight-bold">Search</v-card-title>
    <v-card-text>
      <v-text-field
        v-model="query"
        label="Search tickets, comments, and communications"
        prepend-inner-icon="mdi-magnify"
        density="compact"
        clearable
        @keydown.enter="search"
      />
      <v-btn color="primary" :loading="loading" class="mb-4" @click="search">Search</v-btn>
      <v-alert v-if="error" type="error" variant="tonal" :text="error" class="mb-4" />
      <v-list v-if="results.length">
        <v-list-item
          v-for="(hit, i) in results"
          :key="i"
          :title="hit.title || hit.reference_name || 'Result'"
          :subtitle="hit.content"
          @click="openHit(hit)"
        />
      </v-list>
      <p v-else-if="!loading && query.length >= 2" class="text-medium-emphasis">
        No results.
      </p>
    </v-card-text>
  </v-card>
</template>
