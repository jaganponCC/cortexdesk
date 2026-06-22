<script setup lang="ts">
import { computed } from "vue";
import { useRoute } from "vue-router";
import { getSettingsHelp } from "@/utils/settingsHelp";

const route = useRoute();
const help = computed(() => getSettingsHelp(route.path));
</script>

<template>
  <v-alert
    v-if="help"
    type="info"
    variant="tonal"
    class="mb-4 settings-page-intro ar-info-banner"
  >
    <div class="font-weight-medium mb-1">{{ help.title }}</div>
    <div class="text-body-2">{{ help.summary }}</div>
    <div v-if="help.example" class="text-body-2 mt-2">
      <span class="font-italic">Example:</span> {{ help.example }}
    </div>
  </v-alert>
</template>
