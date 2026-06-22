<script setup lang="ts">
import { computed } from "vue";

export interface TocEntry {
  id: string;
  text: string;
  level: 2 | 3;
}

const props = defineProps<{
  content: string;
  showToc?: boolean;
}>();

const toc = computed(() => {
  if (!props.showToc || !props.content) return [] as TocEntry[];
  const doc = new DOMParser().parseFromString(props.content, "text/html");
  const entries: TocEntry[] = [];
  doc.querySelectorAll("h2, h3").forEach((node, index) => {
    const level = node.tagName === "H2" ? 2 : 3;
    const text = (node.textContent || "").trim();
    if (!text) return;
    const id = `kb-section-${index}`;
    node.id = id;
    entries.push({ id, text, level });
  });
  return entries;
});

const renderedHtml = computed(() => {
  if (!props.content) return "";
  if (!props.showToc) return props.content;
  const doc = new DOMParser().parseFromString(props.content, "text/html");
  doc.querySelectorAll("h2, h3").forEach((node, index) => {
    if (!node.id) node.id = `kb-section-${index}`;
  });
  return doc.body.innerHTML;
});

function scrollTo(id: string) {
  document.getElementById(id)?.scrollIntoView({ behavior: "smooth", block: "start" });
}
</script>

<template>
  <div class="gitlab-kb__article-layout">
    <div class="gitlab-kb__content" v-html="renderedHtml" />
    <aside v-if="showToc && toc.length" class="gitlab-kb__toc" aria-label="On this page">
      <div class="gitlab-kb__toc-title">On this page</div>
      <button
        v-for="entry in toc"
        :key="entry.id"
        type="button"
        class="gitlab-kb__toc-link"
        :class="{ 'gitlab-kb__toc-link--h3': entry.level === 3 }"
        @click="scrollTo(entry.id)"
      >
        {{ entry.text }}
      </button>
    </aside>
  </div>
</template>
