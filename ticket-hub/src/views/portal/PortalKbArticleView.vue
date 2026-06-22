<script setup lang="ts">
import { onMounted, ref } from "vue";
import { useRoute, useRouter } from "vue-router";
import KbArticleContent from "@/components/kb/KbArticleContent.vue";
import KbHubLayout from "@/components/kb/KbHubLayout.vue";
import { frappeCall } from "@/api/frappe";

interface ArticleDoc {
  name: string;
  title: string;
  content: string;
  category_name?: string;
  category_id?: string;
  modified?: string;
  author?: { fullname?: string; name?: string };
}

interface Category {
  name: string;
  category_name?: string;
  article_count?: number;
}

const route = useRoute();
const router = useRouter();
const article = ref<ArticleDoc | null>(null);
const categories = ref<Category[]>([]);
const loading = ref(false);
const error = ref<string | null>(null);

function formatDate(value?: string) {
  if (!value) return "";
  try {
    return new Date(value).toLocaleString(undefined, {
      month: "short",
      day: "numeric",
      year: "numeric",
    });
  } catch {
    return value;
  }
}

async function loadCategories() {
  try {
    categories.value = await frappeCall<Category[]>(
      "helpdesk.api.knowledge_base.get_categories"
    );
  } catch {
    categories.value = [];
  }
}

async function load() {
  const id = String(route.params.id || "");
  if (!id) return;
  loading.value = true;
  error.value = null;
  try {
    await loadCategories();
    article.value = await frappeCall<ArticleDoc>("helpdesk.api.knowledge_base.get_article", {
      name: id,
    });
    await frappeCall("helpdesk.api.knowledge_base.increment_views", { article: id });
  } catch (e) {
    article.value = null;
    error.value = e instanceof Error ? e.message : "Could not load article";
  } finally {
    loading.value = false;
  }
}

onMounted(load);
</script>

<template>
  <KbHubLayout
    :categories="categories"
    :active-category-id="article?.category_id"
    home-route="portal-kb"
    category-route="portal-kb-category"
    :loading-categories="loading && !categories.length"
  >
    <v-skeleton-loader v-if="loading" type="article" />

    <div v-else-if="article" class="gitlab-kb__panel">
      <nav class="gitlab-kb__breadcrumb" aria-label="Breadcrumb">
        <button
          type="button"
          class="gitlab-kb__crumb-link"
          @click="router.push({ name: 'portal-kb' })"
        >
          Knowledge base
        </button>
        <span>/</span>
        <button
          v-if="article.category_id"
          type="button"
          class="gitlab-kb__crumb-link"
          @click="router.push({ name: 'portal-kb-category', params: { id: article.category_id } })"
        >
          {{ article.category_name || "Category" }}
        </button>
        <span v-if="article.category_id">/</span>
        <span>{{ article.title }}</span>
      </nav>

      <h1 class="gitlab-kb__hero-title mb-2">{{ article.title }}</h1>
      <p class="gitlab-kb__article-meta mb-4">
        {{ article.category_name || "—" }}
        <span v-if="article.modified"> · Updated {{ formatDate(article.modified) }}</span>
      </p>

      <KbArticleContent :content="article.content" show-toc />
    </div>

    <v-alert v-else-if="error" type="error" variant="tonal" :text="error" />
  </KbHubLayout>
</template>
