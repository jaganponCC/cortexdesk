<script setup lang="ts">
import { computed, onMounted, ref, watch } from "vue";
import { useRoute, useRouter } from "vue-router";
import KbHubLayout from "@/components/kb/KbHubLayout.vue";
import KbSearchPanel from "@/components/kb/KbSearchPanel.vue";
import { frappeCall } from "@/api/frappe";

interface Category {
  name: string;
  category_name?: string;
  article_count?: number;
}

interface CategoryArticle {
  name: string;
  title: string;
  modified?: string;
  content?: string;
}

const route = useRoute();
const router = useRouter();
const categories = ref<Category[]>([]);
const articles = ref<CategoryArticle[]>([]);
const categoryTitle = ref("");
const loading = ref(false);
const error = ref<string | null>(null);

const categoryId = computed(() =>
  route.name === "portal-kb-category" ? String(route.params.id || "") : ""
);

const isCategoryView = computed(() => Boolean(categoryId.value));

function formatDate(value?: string) {
  if (!value) return "";
  try {
    return new Date(value).toLocaleDateString(undefined, {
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
  } catch (e) {
    error.value = e instanceof Error ? e.message : "Failed to load categories";
    categories.value = [];
  }
}

async function loadCategoryArticles() {
  if (!categoryId.value) return;
  try {
    const [title, rows] = await Promise.all([
      frappeCall<string>("helpdesk.api.knowledge_base.get_category_title", {
        category: categoryId.value,
      }),
      frappeCall<CategoryArticle[]>(
        "helpdesk.api.knowledge_base.get_category_articles",
        { category: categoryId.value }
      ),
    ]);
    categoryTitle.value = title || categoryId.value;
    articles.value = rows;
  } catch (e) {
    error.value = e instanceof Error ? e.message : "Failed to load articles";
    articles.value = [];
  }
}

async function refresh() {
  loading.value = true;
  error.value = null;
  try {
    await loadCategories();
    if (isCategoryView.value) {
      await loadCategoryArticles();
    }
  } finally {
    loading.value = false;
  }
}

watch(categoryId, () => refresh(), { immediate: false });
onMounted(refresh);
</script>

<template>
  <KbHubLayout
    :categories="categories"
    :active-category-id="categoryId"
    home-route="portal-kb"
    category-route="portal-kb-category"
    :loading-categories="loading && !categories.length"
  >
    <div v-if="!isCategoryView" class="gitlab-kb__hero">
      <h1 class="gitlab-kb__hero-title">Help articles</h1>
      <KbSearchPanel article-route="portal-kb-article" />
    </div>

    <div v-else class="gitlab-kb__panel">
      <nav class="gitlab-kb__breadcrumb" aria-label="Breadcrumb">
        <button
          type="button"
          class="gitlab-kb__crumb-link"
          @click="router.push({ name: 'portal-kb' })"
        >
          Knowledge base
        </button>
        <span>/</span>
        <span>{{ categoryTitle }}</span>
      </nav>
      <h2 class="gitlab-kb__panel-title">{{ categoryTitle }}</h2>
    </div>

    <v-alert v-if="error" type="error" variant="tonal" :text="error" class="mb-4" />
    <v-skeleton-loader v-if="loading" type="list-item@4" />

    <div v-else-if="isCategoryView" class="gitlab-kb__panel">
      <div
        v-for="article in articles"
        :key="article.name"
        class="gitlab-kb__article-row"
        @click="router.push({ name: 'portal-kb-article', params: { id: article.name } })"
      >
        <div>
          <p class="gitlab-kb__article-title">{{ article.title }}</p>
          <p class="gitlab-kb__article-meta">{{ article.content || formatDate(article.modified) }}</p>
        </div>
      </div>
      <p v-if="!articles.length" class="text-body-2 text-medium-emphasis mb-0">
        No published articles in this category yet.
      </p>
    </div>

    <div v-else class="gitlab-kb__panel">
      <h2 class="gitlab-kb__panel-title">Categories</h2>
      <div class="gitlab-kb__category-grid">
        <button
          v-for="cat in categories"
          :key="cat.name"
          type="button"
          class="gitlab-kb__category-card"
          @click="router.push({ name: 'portal-kb-category', params: { id: cat.name } })"
        >
          <p class="gitlab-kb__category-name">{{ cat.category_name || cat.name }}</p>
          <p class="gitlab-kb__category-count">{{ cat.article_count || 0 }} articles</p>
        </button>
      </div>
      <p v-if="!categories.length" class="text-body-2 text-medium-emphasis mt-3 mb-0">
        No published articles yet.
      </p>
    </div>
  </KbHubLayout>
</template>
