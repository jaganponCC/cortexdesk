<template>
  <div class="gitlab-kb-desk flex w-full max-w-none items-start gap-6">
    <div class="gitlab-kb-desk__main min-w-0 flex-1">
      <slot />
    </div>
    <aside
      v-if="categories?.length"
      class="gitlab-kb-desk__sidebar ms-auto w-56 shrink-0 rounded-lg border border-outline-gray-2 bg-surface-white py-2"
      aria-label="Knowledge base categories"
    >
      <button
        type="button"
        class="gitlab-kb-desk__nav w-full text-left px-4 py-2 text-sm text-ink-gray-8 hover:bg-surface-gray-1"
        @click="$emit('home')"
      >
        {{ __("Overview") }}
      </button>
      <p class="px-4 pt-2 pb-1 text-p-xs font-medium uppercase text-ink-gray-5">
        {{ __("Categories") }}
      </p>
      <button
        v-for="cat in categories"
        :key="cat.name"
        type="button"
        class="gitlab-kb-desk__nav w-full text-left px-4 py-2 text-sm hover:bg-surface-gray-1"
        :class="
          activeCategoryId === cat.name
            ? 'border-r-2 border-ink-gray-8 bg-surface-gray-1 font-medium text-ink-gray-9'
            : 'text-ink-gray-7 border-r-2 border-transparent'
        "
        @click="$emit('select', cat.name)"
      >
        <span class="block truncate">{{ cat.category_name || cat.name }}</span>
        <span class="text-p-xs text-ink-gray-5">
          {{ cat.article_count || 0 }} {{ __("articles") }}
        </span>
      </button>
    </aside>
  </div>
</template>

<script setup lang="ts">
import { __ } from "@/translation";

defineProps<{
  categories: { name: string; category_name?: string; article_count?: number }[];
  activeCategoryId?: string;
}>();

defineEmits<{ home: []; select: [categoryId: string] }>();
</script>

<style scoped>
.gitlab-kb-desk__nav {
  transition: background 0.15s;
}
</style>
