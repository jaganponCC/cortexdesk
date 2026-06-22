<script setup lang="ts">
defineOptions({ inheritAttrs: false });

withDefaults(
  defineProps<{
    label: string;
    icon: string;
    color?: string;
    variant?: "text" | "tonal" | "outlined" | "flat" | "plain";
    disabled?: boolean;
    loading?: boolean;
  }>(),
  {
    color: undefined,
    variant: "text",
    disabled: false,
    loading: false,
  }
);

defineEmits<{ click: [event: MouseEvent] }>();
</script>

<template>
  <v-tooltip :text="label" location="top">
    <template #activator="{ props: tooltipProps }">
      <v-btn
        v-bind="{ ...tooltipProps, ...$attrs }"
        :icon="icon"
        size="small"
        :variant="variant"
        :color="color"
        :disabled="disabled"
        :loading="loading"
        :aria-label="label"
        @click="$emit('click', $event)"
      />
    </template>
  </v-tooltip>
</template>
