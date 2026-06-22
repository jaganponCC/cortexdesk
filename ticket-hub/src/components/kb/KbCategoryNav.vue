<script setup lang="ts">
import { computed } from "vue";
import { useRouter } from "vue-router";

export interface KbCategory {
  name: string;
  category_name?: string;
  article_count?: number;
}

const props = withDefaults(
  defineProps<{
    categories: KbCategory[];
    activeCategoryId?: string;
    homeRoute?: string;
    categoryRoute?: string;
  }>(),
  {
    homeRoute: "kb",
    categoryRoute: "kb-category",
  }
);

const router = useRouter();

const sortedCategories = computed(() =>
  [...props.categories].sort((a, b) =>
    (a.category_name || a.name).localeCompare(b.category_name || b.name)
  )
);

function goHome() {
  router.push({ name: props.homeRoute });
}

function goCategory(id: string) {
  router.push({ name: props.categoryRoute, params: { id } });
}
</script>

<template>
  <nav class="gitlab-kb__sidebar" aria-label="Knowledge base categories">
    <button
      type="button"
      class="gitlab-kb__nav-item"
      :class="{ 'gitlab-kb__nav-item--active': !activeCategoryId }"
      @click="goHome"
    >
      Overview
    </button>
    <div class="gitlab-kb__sidebar-title">Categories</div>
    <button
      v-for="cat in sortedCategories"
      :key="cat.name"
      type="button"
      class="gitlab-kb__nav-item"
      :class="{ 'gitlab-kb__nav-item--active': activeCategoryId === cat.name }"
      @click="goCategory(cat.name)"
    >
      {{ cat.category_name || cat.name }}
      <span class="gitlab-kb__nav-meta">{{ cat.article_count || 0 }} articles</span>
    </button>
  </nav>
</template>
