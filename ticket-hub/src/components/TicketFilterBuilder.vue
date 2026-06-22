<script setup lang="ts">
import { computed, onMounted, ref, watch } from "vue";
import { frappeCall } from "@/api/frappe";
import { useTicketFiltersStore, type FilterRow } from "@/stores/ticketFilters";

const props = defineProps<{
  modelValue: boolean;
}>();

const emit = defineEmits<{
  "update:modelValue": [value: boolean];
  applied: [];
}>();

const filters = useTicketFiltersStore();
const fields = ref<{ title: string; value: string; fieldtype?: string }[]>([]);
const localRows = ref<FilterRow[]>([{ field: "status", operator: "=", value: "" }]);
const loadingFields = ref(false);

const operators = [
  { title: "equals", value: "=" },
  { title: "not equals", value: "!=" },
  { title: "contains", value: "like" },
  { title: "in list", value: "in" },
  { title: "greater than", value: ">" },
  { title: "less than", value: "<" },
  { title: "is set", value: "is set" },
  { title: "is not set", value: "is not set" },
];

const open = computed({
  get: () => props.modelValue,
  set: (value: boolean) => emit("update:modelValue", value),
});

watch(
  () => props.modelValue,
  (visible) => {
    if (visible) {
      localRows.value = filters.rows.length
        ? filters.rows.map((row) => ({ ...row }))
        : [{ field: "status", operator: "=", value: "" }];
    }
  }
);

onMounted(async () => {
  loadingFields.value = true;
  try {
    const result = await frappeCall<
      { fieldname: string; label: string; fieldtype?: string }[]
    >("helpdesk.api.doc.get_filterable_fields", { doctype: "HD Ticket" });
    fields.value = (result || []).map((field) => ({
      title: field.label || field.fieldname,
      value: field.fieldname,
      fieldtype: field.fieldtype,
    }));
  } finally {
    loadingFields.value = false;
  }
});

function addRow() {
  localRows.value.push({ field: "", operator: "=", value: "" });
}

function removeRow(index: number) {
  localRows.value.splice(index, 1);
  if (!localRows.value.length) addRow();
}

async function apply() {
  await filters.applyRows(localRows.value);
  emit("applied");
  open.value = false;
}

async function clearAll() {
  filters.clear();
  localRows.value = [{ field: "status", operator: "=", value: "" }];
  emit("applied");
  open.value = false;
}
</script>

<template>
  <v-dialog v-model="open" max-width="720">
    <v-card>
      <v-card-title>Advanced filters</v-card-title>
      <v-card-text>
        <v-skeleton-loader v-if="loadingFields" type="list-item@3" />
        <div v-else class="d-flex flex-column ga-3">
          <div
            v-for="(row, index) in localRows"
            :key="`filter-${index}`"
            class="d-flex flex-wrap align-center ga-2"
          >
            <v-select
              v-model="row.field"
              :items="fields"
              item-title="title"
              item-value="value"
              label="Field"
              density="compact"
              variant="outlined"
              hide-details
              style="min-width: 160px; flex: 1"
            />
            <v-select
              v-model="row.operator"
              :items="operators"
              item-title="title"
              item-value="value"
              label="Operator"
              density="compact"
              variant="outlined"
              hide-details
              style="min-width: 140px"
            />
            <v-text-field
              v-if="row.operator !== 'is set' && row.operator !== 'is not set'"
              v-model="row.value"
              :label="row.operator === 'in' ? 'Values (comma-separated)' : 'Value'"
              density="compact"
              variant="outlined"
              hide-details
              style="min-width: 180px; flex: 1"
            />
            <v-btn
              icon="mdi-close"
              variant="text"
              size="small"
              aria-label="Remove filter row"
              @click="removeRow(index)"
            />
          </div>
          <v-btn variant="text" prepend-icon="mdi-plus" size="small" @click="addRow">
            Add filter
          </v-btn>
        </div>
      </v-card-text>
      <v-card-actions>
        <v-btn variant="text" @click="clearAll">Clear all</v-btn>
        <v-spacer />
        <v-btn variant="text" @click="open = false">Cancel</v-btn>
        <v-btn color="primary" variant="tonal" @click="apply">Apply filters</v-btn>
      </v-card-actions>
    </v-card>
  </v-dialog>
</template>
