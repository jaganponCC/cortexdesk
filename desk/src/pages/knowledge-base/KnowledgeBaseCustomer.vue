<template>
  <div class="p-5 pb-10 px-6 md:px-10 w-full overflow-scroll">
    <LayoutHeader>
      <template #left-header>
        <div class="text-lg font-medium text-ink-gray-9">{{ __("Knowledge Base") }}</div>
      </template>
    </LayoutHeader>

    <div class="w-full max-w-none pt-4 flex flex-col gap-4">
      <SearchPopover
        :popoverClass="['max-w-[310px] md:max-w-[856px] !top-1 md:min-w-[856px]']"
        v-model="query"
        :placeholder="__('Search knowledge base…')"
        size="md"
        data-testid="desk-kb-search"
      />

      <KbCustomerShell
        :categories="categories.data || []"
        :active-category-id="activeCategoryId"
        @home="goHome"
        @select="goCategory"
      >
        <section class="rounded-lg border border-outline-gray-2 bg-surface-white p-4">
          <p class="text-lg font-medium text-ink-gray-9 mb-3">{{ __("Categories") }}</p>
          <CategoryFolderContainer />
        </section>
      </KbCustomerShell>
    </div>
  </div>
</template>

<script setup lang="ts">
import { onMounted, ref } from "vue";
import { usePageMeta } from "frappe-ui";
import { useRouter } from "vue-router";

import { LayoutHeader } from "@/components";
import CategoryFolderContainer from "@/components/knowledge-base/CategoryFolderContainer.vue";
import KbCustomerShell from "@/components/knowledge-base/KbCustomerShell.vue";
import SearchPopover from "@/components/SearchPopover.vue";
import { categories } from "@/stores/knowledgeBase";
import { capture } from "@/telemetry";
import { __ } from "@/translation";

const query = ref("");
const router = useRouter();
const activeCategoryId = ref<string | undefined>();

onMounted(() => {
  capture("kb_customer_page_viewed");
  categories.fetch();
});

function goHome() {
  activeCategoryId.value = undefined;
  router.push({ name: "CustomerKnowledgeBase" });
}

function goCategory(categoryId: string) {
  activeCategoryId.value = categoryId;
  router.push({ name: "Articles", params: { categoryId } });
}

usePageMeta(() => ({
  title: "Knowledge Base",
}));
</script>
