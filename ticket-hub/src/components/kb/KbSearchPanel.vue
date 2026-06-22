<script setup lang="ts">
import { ref, watch } from "vue";
import { useRouter } from "vue-router";
import { frappeCall } from "@/api/frappe";

interface SearchHit {
  name: string;
  subject?: string;
  description?: string;
  headings?: string;
}

const props = withDefaults(
  defineProps<{
    placeholder?: string;
    articleRoute?: string;
    minLength?: number;
  }>(),
  {
    placeholder: "Search knowledge base…",
    articleRoute: "kb-article",
    minLength: 3,
  }
);

const router = useRouter();
const query = ref("");
const loading = ref(false);
const results = ref<SearchHit[]>([]);
const error = ref<string | null>(null);
let debounceTimer: ReturnType<typeof setTimeout> | undefined;

function articleId(raw: string) {
  return raw.split("#")[0];
}

function openArticle(hit: SearchHit) {
  router.push({ name: props.articleRoute, params: { id: articleId(hit.name) } });
}

async function runSearch() {
  const q = query.value.trim();
  if (q.length < props.minLength) {
    results.value = [];
    error.value = null;
    return;
  }
  loading.value = true;
  error.value = null;
  try {
    results.value = await frappeCall<SearchHit[]>("helpdesk.api.article.search", { query: q });
  } catch (e) {
    results.value = [];
    error.value = e instanceof Error ? e.message : "Search failed";
  } finally {
    loading.value = false;
  }
}

watch(query, () => {
  clearTimeout(debounceTimer);
  debounceTimer = setTimeout(runSearch, 400);
});
</script>

<template>
  <div class="gitlab-kb__search">
    <v-text-field
      v-model="query"
      :placeholder="placeholder"
      density="compact"
      variant="outlined"
      hide-details
      prepend-inner-icon="mdi-magnify"
      clearable
      data-testid="kb-search"
    />
    <div v-if="loading" class="text-body-2 text-medium-emphasis mt-2">Searching…</div>
    <v-alert v-else-if="error" type="error" variant="tonal" density="compact" class="mt-2">
      {{ error }}
    </v-alert>
    <div
      v-else-if="query.trim().length >= minLength && !results.length"
      class="text-body-2 text-medium-emphasis mt-2"
    >
      No articles matched your search. Try different keywords.
    </div>
    <div v-else-if="results.length" class="gitlab-kb__search-results">
      <button
        v-for="hit in results"
        :key="hit.name"
        type="button"
        class="gitlab-kb__search-hit"
        @click="openArticle(hit)"
      >
        <div class="gitlab-kb__search-hit-title">{{ hit.subject || hit.name }}</div>
        <div v-if="hit.description" class="gitlab-kb__search-hit-desc">{{ hit.description }}</div>
      </button>
    </div>
  </div>
</template>
