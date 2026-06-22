<script setup lang="ts">
defineProps<{
  modelValue: boolean;
  title?: string;
  message?: string;
}>();

defineEmits<{
  "update:modelValue": [value: boolean];
  confirm: [];
  cancel: [];
}>();
</script>

<template>
  <v-dialog
    :model-value="modelValue"
    max-width="420"
    persistent
    @update:model-value="$emit('update:modelValue', $event)"
  >
    <v-card>
      <v-card-title>{{ title || "Discard changes?" }}</v-card-title>
      <v-card-text>
        {{ message || "Are you sure you want to discard your changes?" }}
      </v-card-text>
      <v-card-actions>
        <v-spacer />
        <v-btn variant="text" @click="$emit('cancel')">Keep editing</v-btn>
        <v-btn color="error" variant="tonal" @click="$emit('confirm')">Discard</v-btn>
      </v-card-actions>
    </v-card>
  </v-dialog>
</template>
