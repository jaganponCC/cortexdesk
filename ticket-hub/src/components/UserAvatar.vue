<script setup lang="ts">
import { computed } from "vue";

const props = withDefaults(
  defineProps<{
    image?: string | null;
    name?: string | null;
    email?: string | null;
    size?: number | string;
  }>(),
  {
    image: "",
    name: "",
    email: "",
    size: 40,
  }
);

const initials = computed(() => {
  const source = (props.name || props.email || "?").trim();
  const parts = source.split(/\s+/).filter(Boolean);
  if (parts.length >= 2) {
    return `${parts[0][0] || ""}${parts[1][0] || ""}`.toUpperCase();
  }
  return source.slice(0, 2).toUpperCase();
});

const hasImage = computed(() => Boolean(props.image));
</script>

<template>
  <v-avatar :size="size" class="ar-avatar" color="transparent">
    <v-img v-if="hasImage" :src="image || undefined" :alt="name || email || 'User avatar'" cover />
    <span v-else class="text-caption font-weight-medium">{{ initials }}</span>
  </v-avatar>
</template>
