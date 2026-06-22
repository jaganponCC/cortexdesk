<script setup lang="ts">
import { onMounted, reactive, ref } from "vue";
import {
  frappeGetDoc,
  frappeGetList,
  frappeInsert,
  frappeSetValues,
  frappeCall,
} from "@/api/frappe";
import { useToastStore } from "@/stores/toast";
import IconActionButton from "@/components/IconActionButton.vue";
import { emailRule, requiredRule, validateFormRef } from "@/utils/formRules";

export interface CrudField {
  key: string;
  label: string;
  type?: "text" | "textarea" | "select" | "checkbox" | "number" | "link" | "email";
  options?: string[];
  list?: boolean;
  required?: boolean;
}

const props = defineProps<{
  doctype: string;
  title: string;
  fields: CrudField[];
  filters?: Record<string, unknown> | unknown[][];
  orderBy?: string;
  deskPath?: string;
}>();

const rows = ref<Record<string, unknown>[]>([]);
const loading = ref(false);
const saving = ref(false);
const error = ref<string | null>(null);
const dialog = ref(false);
const editing = ref<string | null>(null);
const form = reactive<Record<string, unknown>>({});
const formRef = ref<{ validate: () => Promise<{ valid: boolean }> } | null>(null);
const toast = useToastStore();

const listFields = () => {
  const keys = props.fields.filter((f) => f.list !== false).map((f) => f.key);
  return ["name", ...new Set(keys)];
};

function resetForm(doc?: Record<string, unknown>) {
  for (const f of props.fields) {
    if (f.type === "checkbox") form[f.key] = !!doc?.[f.key];
    else form[f.key] = doc?.[f.key] ?? (f.type === "number" ? 0 : "");
  }
}

async function fetch() {
  loading.value = true;
  error.value = null;
  try {
    rows.value = await frappeGetList<Record<string, unknown>>(props.doctype, {
      fields: listFields(),
      filters: props.filters,
      limit: 200,
      order_by: props.orderBy || "modified desc",
    });
  } catch (e) {
    error.value = e instanceof Error ? e.message : "Load failed";
    rows.value = [];
  } finally {
    loading.value = false;
  }
}

function openCreate() {
  editing.value = null;
  resetForm();
  dialog.value = true;
}

async function openEdit(name: string) {
  editing.value = name;
  const doc = await frappeGetDoc<Record<string, unknown>>(props.doctype, name);
  resetForm(doc);
  dialog.value = true;
}

function fieldRules(field: CrudField) {
  if (!field.required) return [];
  if (field.type === "email") return [emailRule(field.label)];
  return [requiredRule(field.label)];
}

async function save() {
  if (!(await validateFormRef(formRef.value))) {
    toast.error("Please fix the highlighted fields");
    return;
  }

  saving.value = true;
  error.value = null;
  const payload: Record<string, unknown> = {};
  for (const f of props.fields) {
    let v = form[f.key];
    if (f.type === "checkbox") v = v ? 1 : 0;
    payload[f.key] = v;
  }
  try {
    if (editing.value) {
      await frappeSetValues(props.doctype, editing.value, payload);
      toast.success(`${props.title} updated`);
    } else {
      const created = await frappeInsert<{ name: string }>({
        doctype: props.doctype,
        ...payload,
      });
      toast.success(`${props.title} created${created?.name ? `: ${created.name}` : ""}`);
    }
    dialog.value = false;
    await fetch();
  } catch (e) {
    error.value = e instanceof Error ? e.message : "Save failed";
    toast.error(error.value);
  } finally {
    saving.value = false;
  }
}

async function remove(name: string) {
  if (!confirm(`Delete ${name}?`)) return;
  saving.value = true;
  try {
    await frappeCall("frappe.client.delete", { doctype: props.doctype, name });
    toast.success(`${props.title} deleted`);
    await fetch();
  } catch (e) {
    error.value = e instanceof Error ? e.message : "Delete failed";
    toast.error(error.value);
  } finally {
    saving.value = false;
  }
}

onMounted(fetch);
</script>

<template>
  <v-card variant="outlined">
    <v-card-title class="d-flex align-center justify-space-between flex-wrap gap-2">
      <span class="text-subtitle-1 font-weight-bold">{{ title }}</span>
      <div class="d-flex gap-2">
        <v-btn
          v-if="deskPath"
          size="small"
          variant="tonal"
          :href="deskPath"
          target="_blank"
          prepend-icon="mdi-open-in-new"
        >
          Open in Helpdesk
        </v-btn>
        <v-btn size="small" color="primary" prepend-icon="mdi-plus" @click="openCreate">
          New
        </v-btn>
      </div>
    </v-card-title>

    <SearchableDataTable
      :column-storage-key="`crud:${doctype}`"
      :items="rows"
      :loading="loading"
      density="compact"
      :headers="[
        ...fields.filter((f) => f.list !== false).map((f) => ({
          title: f.label,
          key: f.key,
        })),
        { title: 'Actions', key: 'actions', sortable: false },
      ]"
    >
      <template #item.actions="{ item }">
        <div class="d-flex align-center gap-1">
          <IconActionButton
            label="Edit"
            icon="mdi-pencil-outline"
            @click="openEdit(String(item.name))"
          />
          <IconActionButton
            label="Delete"
            icon="mdi-delete-outline"
            color="error"
            @click="remove(String(item.name))"
          />
        </div>
      </template>
    </SearchableDataTable>

    <v-alert v-if="error" type="error" variant="tonal" :text="error" class="ma-4" />
  </v-card>

  <v-dialog v-model="dialog" max-width="560" persistent>
    <v-card>
      <v-card-title>{{ editing ? "Edit" : "New" }} {{ title }}</v-card-title>
      <v-card-text>
        <v-form ref="formRef" @submit.prevent="save">
          <template v-for="field in fields" :key="field.key">
            <v-switch
              v-if="field.type === 'checkbox'"
              v-model="form[field.key]"
              :label="field.label"
              color="primary"
              density="compact"
              class="mb-2"
            />
            <v-select
              v-else-if="field.type === 'select'"
              v-model="form[field.key]"
              :items="field.options || []"
              :label="field.label"
              density="compact"
              class="mb-2"
              :rules="fieldRules(field)"
            />
            <v-textarea
              v-else-if="field.type === 'textarea'"
              v-model="form[field.key]"
              :label="field.label"
              rows="4"
              density="compact"
              class="mb-2"
              :rules="fieldRules(field)"
            />
            <v-text-field
              v-else
              v-model="form[field.key]"
              :label="field.label"
              :type="field.type === 'number' ? 'number' : field.type === 'email' ? 'email' : 'text'"
              density="compact"
              class="mb-2"
              :rules="fieldRules(field)"
            />
          </template>
        </v-form>
      </v-card-text>
      <v-card-actions>
        <v-spacer />
        <v-btn variant="text" @click="dialog = false">Cancel</v-btn>
        <v-btn color="primary" :loading="saving" @click="save">Save</v-btn>
      </v-card-actions>
    </v-card>
  </v-dialog>
</template>
