<script setup lang="ts">
import { computed } from "vue";

export interface TicketTemplateField {
  fieldname: string;
  label: string;
  fieldtype: string;
  options?: string;
  required?: number | boolean;
  placeholder?: string;
}

const props = defineProps<{
  fields: TicketTemplateField[];
  modelValue: Record<string, string | number | boolean>;
}>();

const emit = defineEmits<{
  "update:modelValue": [value: Record<string, string | number | boolean>];
}>();

const values = computed({
  get: () => props.modelValue,
  set: (next) => emit("update:modelValue", next),
});

const visibleFields = computed(() =>
  props.fields.filter(
    (field) =>
      !["priority", "customer", "cc_organization", "cc_project", "status"].includes(
        field.fieldname
      )
  )
);

function selectItems(field: TicketTemplateField) {
  return (field.options || "")
    .split("\n")
    .map((row) => row.trim())
    .filter(Boolean);
}

function setValue(fieldname: string, value: string | number | boolean) {
  values.value = { ...values.value, [fieldname]: value };
}

function isRequired(field: TicketTemplateField) {
  return Boolean(field.required);
}
</script>

<template>
  <template v-for="field in visibleFields" :key="field.fieldname">
    <v-col cols="12" md="6">
      <v-checkbox
        v-if="field.fieldtype === 'Check'"
        :model-value="Boolean(values[field.fieldname])"
        :label="field.label"
        density="compact"
        hide-details
        @update:model-value="setValue(field.fieldname, $event)"
      />
      <v-select
        v-else-if="field.fieldtype === 'Select'"
        :model-value="String(values[field.fieldname] || '')"
        :items="selectItems(field)"
        :label="field.label"
        :placeholder="field.placeholder"
        :required="isRequired(field)"
        density="compact"
        clearable
        @update:model-value="setValue(field.fieldname, $event || '')"
      />
      <v-textarea
        v-else-if="field.fieldtype === 'Text' || field.fieldtype === 'Small Text'"
        :model-value="String(values[field.fieldname] || '')"
        :label="field.label"
        :placeholder="field.placeholder"
        :required="isRequired(field)"
        rows="3"
        variant="outlined"
        density="compact"
        @update:model-value="setValue(field.fieldname, $event)"
      />
      <v-text-field
        v-else
        :model-value="String(values[field.fieldname] || '')"
        :label="field.label"
        :placeholder="field.placeholder"
        :required="isRequired(field)"
        :type="field.fieldtype === 'Int' || field.fieldtype === 'Float' ? 'number' : 'text'"
        density="compact"
        @update:model-value="setValue(field.fieldname, $event)"
      />
    </v-col>
  </template>
</template>
