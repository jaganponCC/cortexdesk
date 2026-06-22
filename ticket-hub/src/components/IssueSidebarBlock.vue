<script setup lang="ts">
defineProps<{
  title: string;
  compact?: boolean;
}>();
</script>

<template>
  <section class="issue-sidebar-block" :aria-label="title">
    <header class="issue-sidebar-block__header">
      <h3 class="issue-sidebar-block__title">{{ title }}</h3>
      <div v-if="$slots.actions" class="issue-sidebar-block__actions">
        <slot name="actions" />
      </div>
    </header>
    <div
      class="issue-sidebar-block__body"
      :class="{ 'issue-sidebar-block__body--compact': compact }"
    >
      <slot />
    </div>
  </section>
</template>
