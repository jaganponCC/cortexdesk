<script setup lang="ts">
import { storeToRefs } from "pinia";
import { useToastStore } from "@/stores/toast";

const toast = useToastStore();
const { current, visible } = storeToRefs(toast);
</script>

<template>
  <v-snackbar
    v-if="current"
    :model-value="visible"
    :color="current.color"
    :timeout="current.timeout"
    location="top"
    multi-line
    @update:model-value="(value) => !value && toast.dismiss()"
  >
    {{ current.text }}
    <template #actions>
      <v-btn variant="text" size="small" @click="toast.dismiss">Close</v-btn>
    </template>
  </v-snackbar>
</template>
