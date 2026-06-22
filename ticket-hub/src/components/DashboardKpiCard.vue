<script setup lang="ts">
defineProps<{
  title: string;
  value: number | string;
}>();
</script>

<template>
  <div class="ar-stat-card h-100">
    <div class="ar-stat-card__label">{{ title }}</div>
    <div class="ar-stat-card__value">{{ value }}</div>
  </div>
</template>
