<script setup lang="ts">
import { computed, onMounted, ref, watch } from "vue";
import { useRoute, useRouter } from "vue-router";
import KbHubLayout from "@/components/kb/KbHubLayout.vue";
import KbSearchPanel from "@/components/kb/KbSearchPanel.vue";
import { frappeCall } from "@/api/frappe";
import { useOrgAccess } from "@/composables/useOrgAccess";

interface Category {
  name: string;
  category_name?: string;
  article_count?: number;
}

interface CategoryArticle {
  name: string;
  title: string;
  status?: string;
  modified?: string;
  content?: string;
  author?: { name?: string };
}

interface RecentArticle {
  name: string;
  title: string;
  modified?: string;
  status?: string;
  category_id?: string;
  category_name?: string;
}

const route = useRoute();
const router = useRouter();
const access = useOrgAccess();
const categories = ref<Category[]>([]);
const articles = ref<CategoryArticle[]>([]);
const recentArticles = ref<RecentArticle[]>([]);
const categoryTitle = ref("");
const generalCategoryId = ref<string | null>(null);
const loading = ref(false);
const error = ref<string | null>(null);
const newCategory = ref("");
const deleteCategoryTarget = ref<Category | null>(null);
const deleteArticleTarget = ref<CategoryArticle | null>(null);
const deleting = ref(false);

const categoryId = computed(() =>
  route.name === "kb-category" ? String(route.params.id || "") : ""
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

async function loadGeneralCategory() {
  try {
    generalCategoryId.value = await frappeCall<string>(
      "helpdesk.api.knowledge_base.get_general_category"
    );
  } catch {
    generalCategoryId.value = null;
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

async function loadRecentArticles() {
  try {
    recentArticles.value = await frappeCall<RecentArticle[]>(
      "helpdesk.api.knowledge_base.get_recent_articles",
      { limit: 8 }
    );
  } catch {
    recentArticles.value = [];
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
    } else {
      await loadRecentArticles();
    }
  } finally {
    loading.value = false;
  }
}

async function createCategory() {
  if (!newCategory.value.trim()) return;
  error.value = null;
  try {
    const res = await frappeCall<{ article?: string }>(
      "helpdesk.api.knowledge_base.create_category",
      { title: newCategory.value.trim() }
    );
    newCategory.value = "";
    await refresh();
    if (res.article) {
      router.push({ name: "kb-article", params: { id: res.article } });
    }
  } catch (e) {
    error.value = e instanceof Error ? e.message : "Could not create category";
  }
}

async function createArticle() {
  if (!categoryId.value) return;
  error.value = null;
  try {
    const res = await frappeCall<{ name: string }>(
      "helpdesk.api.knowledge_base.create_article",
      { category: categoryId.value }
    );
    router.push({ name: "kb-article", params: { id: res.name }, query: { edit: "1" } });
  } catch (e) {
    error.value = e instanceof Error ? e.message : "Could not create article";
  }
}

function canDeleteCurrentCategory() {
  if (!categoryId.value) return false;
  return (
    access.canManageKnowledgeBase.value &&
    categoryId.value !== generalCategoryId.value &&
    categoryTitle.value.trim().toLowerCase() !== "general"
  );
}

async function executeDeleteCategory() {
  if (!deleteCategoryTarget.value) return;
  deleting.value = true;
  error.value = null;
  const deletedId = deleteCategoryTarget.value.name;
  try {
    await frappeCall("helpdesk.api.knowledge_base.delete_category", {
      category: deletedId,
    });
    deleteCategoryTarget.value = null;
    if (isCategoryView.value && categoryId.value === deletedId) {
      await router.push({ name: "kb" });
      return;
    }
    await refresh();
  } catch (e) {
    error.value = e instanceof Error ? e.message : "Could not delete category";
  } finally {
    deleting.value = false;
  }
}

async function executeDeleteArticle() {
  if (!deleteArticleTarget.value) return;
  deleting.value = true;
  error.value = null;
  try {
    await frappeCall("helpdesk.api.knowledge_base.delete_articles", {
      articles: [deleteArticleTarget.value.name],
    });
    deleteArticleTarget.value = null;
    await loadCategoryArticles();
  } catch (e) {
    error.value = e instanceof Error ? e.message : "Could not delete article";
  } finally {
    deleting.value = false;
  }
}

function statusColor(status?: string) {
  if (status === "Published") return "success";
  if (status === "Archived") return "secondary";
  return "warning";
}

onMounted(async () => {
  await loadGeneralCategory();
  await refresh();
});
watch(categoryId, refresh);
</script>

<template>
  <KbHubLayout
    :categories="categories"
    :active-category-id="categoryId"
    :loading-categories="loading && !categories.length"
  >
    <div v-if="!isCategoryView" class="gitlab-kb__hero" data-testid="kb-home">
      <h1 class="gitlab-kb__hero-title">Knowledge base</h1>
      <KbSearchPanel />
      <div v-if="access.canManageKnowledgeBase" class="gitlab-kb__admin-row">
        <v-text-field
          v-model="newCategory"
          label="New category"
          density="compact"
          hide-details
          data-testid="kb-category-name-input"
        />
        <v-btn
          color="primary"
          size="small"
          data-testid="kb-add-category"
          @click="createCategory"
        >
          Add category
        </v-btn>
      </div>
    </div>

    <div v-else class="gitlab-kb__panel">
      <nav class="gitlab-kb__breadcrumb" aria-label="Breadcrumb">
        <button type="button" class="gitlab-kb__crumb-link" @click="router.push({ name: 'kb' })">
          Knowledge base
        </button>
        <span>/</span>
        <span>{{ categoryTitle }}</span>
      </nav>
      <div class="gitlab-kb__panel-header">
        <h2 class="gitlab-kb__panel-title mb-0">{{ categoryTitle }}</h2>
        <div class="gitlab-kb__toolbar">
          <v-btn
            v-if="canDeleteCurrentCategory()"
            color="error"
            size="small"
            variant="tonal"
            prepend-icon="mdi-delete-outline"
            data-testid="kb-delete-category"
            @click="
              deleteCategoryTarget = {
                name: categoryId,
                category_name: categoryTitle,
              }
            "
          >
            Delete category
          </v-btn>
          <v-btn
            color="primary"
            size="small"
            variant="flat"
            prepend-icon="mdi-plus"
            data-testid="kb-new-article"
            @click="createArticle"
          >
            New article
          </v-btn>
        </div>
      </div>
    </div>

    <v-alert v-if="error" type="error" variant="tonal" :text="error" class="mb-4" />

    <v-skeleton-loader v-if="loading" type="list-item@4" />

    <template v-else-if="isCategoryView">
      <div class="gitlab-kb__panel">
        <div
          v-for="article in articles"
          :key="article.name"
          class="gitlab-kb__article-row"
          @click="router.push({ name: 'kb-article', params: { id: article.name } })"
        >
          <div>
            <p class="gitlab-kb__article-title">{{ article.title }}</p>
            <p class="gitlab-kb__article-meta">
              {{ article.content || formatDate(article.modified) }}
            </p>
          </div>
          <div class="gitlab-kb__row-actions">
            <v-chip size="x-small" :color="statusColor(article.status)" variant="tonal">
              {{ article.status || "Draft" }}
            </v-chip>
            <v-btn
              v-if="access.canManageKnowledgeBase"
              icon="mdi-delete-outline"
              size="small"
              variant="text"
              color="error"
              aria-label="Delete article"
              @click.stop="deleteArticleTarget = article"
            />
          </div>
        </div>
        <p v-if="!articles.length" class="text-body-2 text-medium-emphasis mb-0">
          No articles in this category yet.
        </p>
      </div>
    </template>

    <template v-else>
      <div class="gitlab-kb__panel">
        <h2 class="gitlab-kb__panel-title">Categories</h2>
        <div class="gitlab-kb__category-grid">
          <button
            v-for="cat in categories"
            :key="cat.name"
            type="button"
            class="gitlab-kb__category-card"
            @click="router.push({ name: 'kb-category', params: { id: cat.name } })"
          >
            <p class="gitlab-kb__category-name">{{ cat.category_name || cat.name }}</p>
            <p class="gitlab-kb__category-count">{{ cat.article_count || 0 }} articles</p>
          </button>
        </div>
        <p v-if="!categories.length" class="text-body-2 text-medium-emphasis mt-3 mb-0">
          No categories yet.
        </p>
      </div>

      <div v-if="recentArticles.length" class="gitlab-kb__panel">
        <h2 class="gitlab-kb__panel-title">Recently updated</h2>
        <div
          v-for="article in recentArticles"
          :key="article.name"
          class="gitlab-kb__article-row"
          @click="router.push({ name: 'kb-article', params: { id: article.name } })"
        >
          <div>
            <p class="gitlab-kb__article-title">{{ article.title }}</p>
            <p class="gitlab-kb__article-meta">
              {{ article.category_name || "—" }} · {{ formatDate(article.modified) }}
            </p>
          </div>
          <v-chip size="x-small" :color="statusColor(article.status)" variant="tonal">
            {{ article.status || "Draft" }}
          </v-chip>
        </div>
      </div>
    </template>

    <v-dialog
      :model-value="!!deleteCategoryTarget"
      max-width="440"
      @update:model-value="(v) => !v && (deleteCategoryTarget = null)"
    >
      <v-card>
        <v-card-title>Delete category?</v-card-title>
        <v-card-text>
          Articles in
          <strong>{{ deleteCategoryTarget?.category_name || deleteCategoryTarget?.name }}</strong>
          will be moved to the General category before it is removed.
        </v-card-text>
        <v-card-actions>
          <v-spacer />
          <v-btn variant="text" @click="deleteCategoryTarget = null">Cancel</v-btn>
          <v-btn color="error" variant="flat" :loading="deleting" @click="executeDeleteCategory">
            Delete
          </v-btn>
        </v-card-actions>
      </v-card>
    </v-dialog>

    <v-dialog
      :model-value="!!deleteArticleTarget"
      max-width="440"
      @update:model-value="(v) => !v && (deleteArticleTarget = null)"
    >
      <v-card>
        <v-card-title>Delete article?</v-card-title>
        <v-card-text>
          This permanently removes
          <strong>{{ deleteArticleTarget?.title }}</strong
          >. Each category must keep at least one article — delete the category instead if this
          is the last article.
        </v-card-text>
        <v-card-actions>
          <v-spacer />
          <v-btn variant="text" @click="deleteArticleTarget = null">Cancel</v-btn>
          <v-btn color="error" variant="flat" :loading="deleting" @click="executeDeleteArticle">
            Delete
          </v-btn>
        </v-card-actions>
      </v-card>
    </v-dialog>
  </KbHubLayout>
</template>
