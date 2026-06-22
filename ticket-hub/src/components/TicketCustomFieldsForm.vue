<script setup lang="ts">
import { computed } from "vue";
import type {
  CustomFieldValues,
  TicketFormFieldSchema,
} from "@/stores/ticketFormFields";

const props = defineProps<{
  fields: TicketFormFieldSchema[];
  modelValue: CustomFieldValues;
  readonly?: boolean;
  density?: "default" | "comfortable" | "compact";
}>();

const emit = defineEmits<{
  "update:modelValue": [value: CustomFieldValues];
}>();

const values = computed({
  get: () => props.modelValue,
  set: (next) => emit("update:modelValue", next),
});

function setValue(fieldname: string, value: string | string[]) {
  values.value = { ...values.value, [fieldname]: value };
}

function multiValue(fieldname: string): string[] {
  const raw = values.value[fieldname];
  return Array.isArray(raw) ? raw : [];
}
</script>

<template>
  <template v-for="field in fields" :key="field.fieldname">
    <v-col cols="12" md="6">
      <v-text-field
        v-if="field.fieldtype === 'Text'"
        :model-value="String(values[field.fieldname] || '')"
        :label="field.label"
        :required="field.mandatory"
        :readonly="readonly"
        :density="density || 'compact'"
        @update:model-value="setValue(field.fieldname, $event)"
      />
      <v-select
        v-else-if="field.fieldtype === 'Dropdown'"
        :model-value="String(values[field.fieldname] || '')"
        :items="field.options"
        :label="field.label"
        :required="field.mandatory"
        :readonly="readonly"
        :density="density || 'compact'"
        clearable
        @update:model-value="setValue(field.fieldname, $event || '')"
      />
      <v-select
        v-else
        :model-value="multiValue(field.fieldname)"
        :items="field.options"
        :label="field.label"
        :required="field.mandatory"
        :readonly="readonly"
        :density="density || 'compact'"
        multiple
        chips
        closable-chips
        @update:model-value="setValue(field.fieldname, $event)"
      />
    </v-col>
  </template>
</template>
