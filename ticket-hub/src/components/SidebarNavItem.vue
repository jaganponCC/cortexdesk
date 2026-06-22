<script setup lang="ts">
import { computed } from "vue";
import { useRoute } from "vue-router";

const props = defineProps<{
  title: string;
  icon: string;
  to?: string;
  href?: string;
  matchDetail?: boolean;
}>();

const route = useRoute();

const isActive = computed(() => {
  if (!props.to) return false;
  if (props.to === "/") {
    return (
      route.path === "/" ||
      (!!props.matchDetail &&
        (route.name === "ticket-detail" || route.name === "ticket-create"))
    );
  }
  if (props.to === "/settings") {
    return route.path.startsWith("/settings");
  }
  return route.path === props.to || route.path.startsWith(`${props.to}/`);
});

function openExternal() {
  if (props.href) window.location.assign(props.href);
}
</script>

<template>
  <v-list-item
    v-if="to"
    :to="to"
    :active="isActive"
    :prepend-icon="icon"
    :title="title"
    rounded="lg"
    role="link"
  />

  <v-list-item
    v-else
    :prepend-icon="icon"
    :title="title"
    rounded="lg"
    role="link"
    tabindex="0"
    @click="openExternal"
    @keydown.enter.prevent="openExternal"
  />
</template>
