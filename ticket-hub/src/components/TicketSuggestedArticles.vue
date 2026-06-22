<script setup lang="ts">
import { onMounted, ref, watch } from "vue";
import { useRouter } from "vue-router";
import IssueSidebarBlock from "@/components/IssueSidebarBlock.vue";
import { frappeCall } from "@/api/frappe";

const props = defineProps<{ ticketId: string }>();

const router = useRouter();
const articles = ref<
  { name: string; title: string; category_name?: string; modified?: string }[]
>([]);
const loading = ref(false);

async function load() {
  if (!props.ticketId) return;
  loading.value = true;
  try {
    articles.value = await frappeCall<typeof articles.value>(
      "helpdesk.api.knowledge_base.suggest_articles_for_ticket",
      { ticket: props.ticketId, limit: 5 }
    );
  } catch {
    articles.value = [];
  } finally {
    loading.value = false;
  }
}

function openArticle(id: string) {
  router.push({ name: "kb-article", params: { id } });
}

onMounted(load);
watch(() => props.ticketId, load);
</script>

<template>
  <IssueSidebarBlock v-if="articles.length || loading" title="Suggested articles">
    <template #actions>
      <v-btn icon="mdi-refresh" variant="text" size="x-small" :loading="loading" @click="load" />
    </template>

    <v-skeleton-loader v-if="loading && !articles.length" type="list-item@2" />
    <div v-else>
      <div
        v-for="article in articles"
        :key="article.name"
        class="gitlab-kb-suggest-item"
        role="link"
        tabindex="0"
        @click="openArticle(article.name)"
        @keyup.enter="openArticle(article.name)"
      >
        <div class="gitlab-kb-suggest-item__title">{{ article.title }}</div>
        <div class="gitlab-kb-suggest-item__meta">
          {{ article.category_name || "Knowledge base" }}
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
