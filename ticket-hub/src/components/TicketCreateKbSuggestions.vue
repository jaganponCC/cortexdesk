<script setup lang="ts">
import { ref, watch } from "vue";
import { useRouter } from "vue-router";
import IssueSidebarBlock from "@/components/IssueSidebarBlock.vue";
import { frappeCall } from "@/api/frappe";

const props = withDefaults(
  defineProps<{
    query: string;
    minLength?: number;
  }>(),
  { minLength: 3 }
);

const router = useRouter();
const articles = ref<
  { name: string; subject?: string; description?: string; headings?: string }[]
>([]);
const loading = ref(false);

let debounceTimer: ReturnType<typeof setTimeout> | undefined;

function articleId(raw: string) {
  return raw.split("#")[0];
}

function openArticle(raw: string) {
  router.push({ name: "kb-article", params: { id: articleId(raw) } });
}

async function search() {
  const q = props.query.trim();
  if (q.length < props.minLength) {
    articles.value = [];
    return;
  }
  loading.value = true;
  try {
    articles.value = await frappeCall<typeof articles.value>(
      "helpdesk.api.article.search",
      { query: q }
    );
  } catch {
    articles.value = [];
  } finally {
    loading.value = false;
  }
}

watch(
  () => props.query,
  () => {
    clearTimeout(debounceTimer);
    debounceTimer = setTimeout(search, 450);
  }
);
</script>

<template>
  <IssueSidebarBlock
    v-if="query.trim().length >= minLength && (loading || articles.length)"
    title="Related articles"
  >
    <p class="text-caption text-medium-emphasis mb-2">
      These articles may already answer this issue.
    </p>
    <v-skeleton-loader v-if="loading && !articles.length" type="list-item@2" />
    <div v-else>
      <div
        v-for="article in articles.slice(0, 5)"
        :key="article.name"
        class="gitlab-kb-suggest-item"
        role="link"
        tabindex="0"
        @click="openArticle(article.name)"
        @keyup.enter="openArticle(article.name)"
      >
        <div class="gitlab-kb-suggest-item__title">
          {{ article.subject || articleId(article.name) }}
        </div>
        <div v-if="article.description" class="gitlab-kb-suggest-item__desc">
          {{ article.description }}
        </div>
      </div>
    </div>
    <v-btn
      variant="text"
      size="small"
      class="mt-2 px-0"
      prepend-icon="mdi-book-open-outline"
      :to="{ name: 'kb' }"
    >
      Browse knowledge base
    </v-btn>
  </IssueSidebarBlock>
</template>
