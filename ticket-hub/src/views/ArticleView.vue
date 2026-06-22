<script setup lang="ts">
import { computed, onMounted, ref, watch } from "vue";
import { useRoute, useRouter } from "vue-router";
import ArticleRichTextEditor from "@/components/ArticleRichTextEditor.vue";
import KbArticleContent from "@/components/kb/KbArticleContent.vue";
import KbArticleVersionPanel from "@/components/kb/KbArticleVersionPanel.vue";
import KbHubLayout from "@/components/kb/KbHubLayout.vue";
import { frappeCall } from "@/api/frappe";
import { useOrgAccess } from "@/composables/useOrgAccess";

interface ArticleDoc {
  name: string;
  title: string;
  content: string;
  status: string;
  category_name?: string;
  category_id?: string;
  modified?: string;
  author?: { name?: string; fullname?: string };
}

interface Category {
  name: string;
  category_name?: string;
  article_count?: number;
}

const route = useRoute();
const router = useRouter();
const access = useOrgAccess();
const article = ref<ArticleDoc | null>(null);
const categories = ref<Category[]>([]);
const loading = ref(false);
const saving = ref(false);
const deleting = ref(false);
const error = ref<string | null>(null);
const saved = ref(false);
const showDeleteDialog = ref(false);
const editing = ref(false);
const versionKey = ref(0);

const statusOptions = ["Draft", "Published", "Archived"];

const canEdit = computed(() => access.canManageKnowledgeBase.value);

function formatDate(value?: string) {
  if (!value) return "";
  try {
    return new Date(value).toLocaleString(undefined, {
      month: "short",
      day: "numeric",
      year: "numeric",
      hour: "numeric",
      minute: "2-digit",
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

async function createFromCategory(categoryId: string) {
  loading.value = true;
  error.value = null;
  try {
    const res = await frappeCall<{ name: string }>(
      "helpdesk.api.knowledge_base.create_article",
      { category: categoryId }
    );
    await router.replace({ name: "kb-article", params: { id: res.name }, query: { edit: "1" } });
    await load(res.name);
  } catch (e) {
    error.value = e instanceof Error ? e.message : "Could not create article";
  } finally {
    loading.value = false;
  }
}

async function load(id: string) {
  loading.value = true;
  error.value = null;
  saved.value = false;
  try {
    article.value = await frappeCall<ArticleDoc>(
      "helpdesk.api.knowledge_base.get_article",
      { name: id }
    );
    if (route.query.edit === "1" || article.value.status === "Draft") {
      editing.value = canEdit.value;
    } else {
      editing.value = false;
    }
  } catch (e) {
    article.value = null;
    error.value = e instanceof Error ? e.message : "Could not load article";
  } finally {
    loading.value = false;
  }
}

async function bootstrap() {
  const id = String(route.params.id || "");
  if (!id) return;
  await loadCategories();
  if (route.name === "kb-new-article") {
    await createFromCategory(id);
    return;
  }
  await load(id);
}

async function save() {
  if (!article.value?.name) return;
  saving.value = true;
  error.value = null;
  saved.value = false;
  try {
    await frappeCall("helpdesk.api.knowledge_base.save_article", {
      name: article.value.name,
      doc: {
        title: article.value.title,
        content: article.value.content,
        status: article.value.status,
      },
    });
    versionKey.value += 1;
    await load(article.value.name);
    saved.value = true;
  } catch (e) {
    error.value = e instanceof Error ? e.message : "Could not save article";
  } finally {
    saving.value = false;
  }
}

async function togglePublish() {
  if (!article.value) return;
  article.value.status =
    article.value.status === "Published" ? "Draft" : "Published";
  await save();
}

async function deleteArticle() {
  if (!article.value?.name) return;
  deleting.value = true;
  error.value = null;
  try {
    await frappeCall("helpdesk.api.knowledge_base.delete_articles", {
      articles: [article.value.name],
    });
    showDeleteDialog.value = false;
    await router.push(backTarget.value);
  } catch (e) {
    error.value = e instanceof Error ? e.message : "Could not delete article";
  } finally {
    deleting.value = false;
  }
}

const backTarget = computed(() => {
  const categoryId = article.value?.category_id;
  if (categoryId) {
    return { name: "kb-category" as const, params: { id: categoryId } };
  }
  return { name: "kb" as const };
});

function startEditing() {
  editing.value = true;
  router.replace({ query: { ...route.query, edit: "1" } });
}

function stopEditing() {
  editing.value = false;
  const query = { ...route.query };
  delete query.edit;
  router.replace({ query });
}

onMounted(bootstrap);
watch(() => route.params.id, () => bootstrap());
</script>

<template>
  <KbHubLayout
    :categories="categories"
    :active-category-id="article?.category_id"
    :loading-categories="loading && !categories.length"
  >
    <v-alert v-if="error" type="error" variant="tonal" :text="error" class="mb-4" />
    <v-alert
      v-if="saved"
      type="success"
      variant="tonal"
      text="Article saved."
      class="mb-4"
    />

    <v-skeleton-loader v-if="loading && !article" type="article" />

    <div v-else-if="article" class="gitlab-kb__panel">
      <nav class="gitlab-kb__breadcrumb" aria-label="Breadcrumb">
        <button type="button" class="gitlab-kb__crumb-link" @click="router.push({ name: 'kb' })">
          Knowledge base
        </button>
        <span>/</span>
        <button
          v-if="article.category_id"
          type="button"
          class="gitlab-kb__crumb-link"
          @click="router.push({ name: 'kb-category', params: { id: article.category_id } })"
        >
          {{ article.category_name || "Category" }}
        </button>
        <span v-if="article.category_id">/</span>
        <span>{{ article.title || "Untitled" }}</span>
      </nav>

      <div class="d-flex flex-wrap align-start justify-space-between gap-3 mb-4">
        <div class="flex-grow-1" style="min-width: 240px">
          <v-text-field
            v-if="editing"
            v-model="article.title"
            label="Title"
            density="compact"
            hide-details
            data-testid="kb-article-title"
          />
          <h1 v-else class="gitlab-kb__hero-title mb-1">{{ article.title }}</h1>
          <p v-if="!editing" class="gitlab-kb__article-meta mb-0">
            {{ article.category_name || "—" }}
            <span v-if="article.modified"> · Updated {{ formatDate(article.modified) }}</span>
            <span v-if="article.author?.name || article.author?.fullname">
              · {{ article.author?.name || article.author?.fullname }}
            </span>
          </p>
        </div>
        <div class="gitlab-kb__toolbar">
          <v-btn
            v-if="canEdit && !editing"
            size="small"
            variant="tonal"
            prepend-icon="mdi-pencil-outline"
            data-testid="kb-article-edit"
            @click="startEditing"
          >
            Edit
          </v-btn>
          <v-btn
            v-if="canEdit && editing"
            size="small"
            variant="text"
            @click="stopEditing"
          >
            View
          </v-btn>
          <v-btn
            v-if="canEdit && editing"
            color="primary"
            size="small"
            variant="flat"
            :loading="saving"
            data-testid="kb-article-save"
            @click="save"
          >
            Save
          </v-btn>
          <v-btn
            v-if="canEdit"
            size="small"
            variant="tonal"
            :prepend-icon="article.status === 'Published' ? 'mdi-eye-off-outline' : 'mdi-earth'"
            :loading="saving"
            data-testid="kb-article-publish"
            @click="togglePublish"
          >
            {{ article.status === "Published" ? "Unpublish" : "Publish" }}
          </v-btn>
          <v-btn
            v-if="canEdit"
            size="small"
            variant="tonal"
            color="error"
            prepend-icon="mdi-delete-outline"
            :loading="deleting"
            data-testid="kb-article-delete"
            @click="showDeleteDialog = true"
          >
            Delete
          </v-btn>
        </div>
      </div>

      <v-chip
        size="small"
        class="mb-4"
        :color="article.status === 'Published' ? 'success' : 'warning'"
        variant="tonal"
      >
        {{ article.status }}
      </v-chip>

      <template v-if="editing && canEdit">
        <v-select
          v-model="article.status"
          :items="statusOptions"
          label="Status"
          density="compact"
          class="mb-4"
          style="max-width: 200px"
        />
        <ArticleRichTextEditor
          v-model="article.content"
          :article-id="article.name"
          label="Content"
          min-height="360px"
          :disabled="saving"
        />
      </template>
      <KbArticleContent v-else :content="article.content" show-toc />

      <KbArticleVersionPanel
        v-if="canEdit && article.name"
        :key="`${article.name}-${versionKey}`"
        :article-id="article.name"
      />
    </div>

    <v-dialog v-model="showDeleteDialog" max-width="440">
      <v-card>
        <v-card-title>Delete article?</v-card-title>
        <v-card-text>
          This permanently removes <strong>{{ article?.title }}</strong>. Each category must keep at
          least one article — delete the category instead if this is the last article.
        </v-card-text>
        <v-card-actions>
          <v-spacer />
          <v-btn variant="text" @click="showDeleteDialog = false">Cancel</v-btn>
          <v-btn color="error" variant="flat" :loading="deleting" @click="deleteArticle">
            Delete
          </v-btn>
        </v-card-actions>
      </v-card>
    </v-dialog>
  </KbHubLayout>
</template>
