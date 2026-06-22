<script setup lang="ts">
import KbCategoryNav, { type KbCategory } from "./KbCategoryNav.vue";

defineProps<{
  categories: KbCategory[];
  activeCategoryId?: string;
  loadingCategories?: boolean;
  homeRoute?: string;
  categoryRoute?: string;
}>();
</script>

<template>
  <div class="gitlab-kb">
    <v-skeleton-loader v-if="loadingCategories" type="list-item@6" />
    <div v-else class="gitlab-kb__shell">
      <div class="gitlab-kb__main">
        <slot />
      </div>
      <KbCategoryNav
        :categories="categories"
        :active-category-id="activeCategoryId"
        :home-route="homeRoute"
        :category-route="categoryRoute"
      />
    </div>
  </div>
</template>
