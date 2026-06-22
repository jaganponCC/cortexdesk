<script setup lang="ts">
import { computed, onMounted, reactive, ref } from "vue";
import { useMemberRolesStore, type MemberRoleForm } from "@/stores/memberRoles";
import IconActionButton from "@/components/IconActionButton.vue";

const roles = useMemberRolesStore();
const dialog = ref(false);
const editingName = ref<string | null>(null);
const form = reactive<MemberRoleForm>(roles.emptyForm());
const formError = ref<string | null>(null);
const saved = ref(false);
const deleteTarget = ref<string | null>(null);

const tierItems = [
  { title: "Admin (full org management)", value: "Agent" },
  { title: "Technician (agent access)", value: "Developer" },
  { title: "User (portal customer)", value: "Customer" },
];

const tierLabel = computed(() => {
  const map: Record<string, string> = {
    Agent: "Admin",
    Developer: "Technician",
    Customer: "User",
  };
  return (tier: string) => map[tier] || tier;
});

onMounted(() => roles.fetchForSettings());

function resetForm(source: MemberRoleForm) {
  Object.assign(form, source);
}

async function openCreate() {
  editingName.value = null;
  resetForm(roles.emptyForm());
  formError.value = null;
  saved.value = false;
  dialog.value = true;
}

async function openEdit(name: string) {
  const row = roles.rows.find((r) => r.name === name);
  if (!row) return;
  editingName.value = name;
  formError.value = null;
  saved.value = false;
  resetForm(roles.toForm(row));
  dialog.value = true;
}

async function save() {
  formError.value = null;
  saved.value = false;
  if (!form.role_name.trim()) {
    formError.value = "Role name is required";
    return;
  }
  try {
    if (editingName.value) {
      await roles.saveExisting(editingName.value, form);
    } else {
      await roles.create(form);
    }
    saved.value = true;
    dialog.value = false;
  } catch {
    formError.value = roles.error;
  }
}

async function executeDelete() {
  if (!deleteTarget.value) return;
  formError.value = null;
  try {
    await roles.remove(deleteTarget.value);
    deleteTarget.value = null;
    saved.value = true;
  } catch {
    formError.value = roles.error;
  }
}
</script>

<template>
  <v-card variant="outlined">
    <v-card-title class="d-flex align-center justify-space-between flex-wrap gap-2">
      <div>
        <span class="text-subtitle-1 font-weight-bold">Member roles</span>
        <p class="text-caption text-medium-emphasis mb-0">
          Custom role names for your organisation. Each role maps to an Admin, Technician, or User
          permission tier.
        </p>
      </div>
      <v-btn color="primary" size="small" prepend-icon="mdi-plus" @click="openCreate">
        New role
      </v-btn>
    </v-card-title>

    <SearchableDataTable
      :headers="[
        { title: 'Role', key: 'role_name' },
        { title: 'Permission tier', key: 'permission_tier' },
        { title: 'Order', key: 'sort_order' },
        { title: 'Active', key: 'active' },
        { title: '', key: 'actions', sortable: false },
      ]"
      :items="roles.rows"
      :loading="roles.loading"
      density="compact"
      item-value="name"
    >
      <template #item.permission_tier="{ item }">
        {{ tierLabel(item.permission_tier) }}
      </template>
      <template #item.active="{ item }">
        {{ item.active ? "Yes" : "No" }}
      </template>
      <template #item.actions="{ item }">
        <div class="d-flex align-center gap-1">
          <IconActionButton
            label="Edit"
            icon="mdi-pencil-outline"
            @click="openEdit(item.name)"
          />
          <IconActionButton
            v-if="!item.is_system"
            label="Delete"
            icon="mdi-delete-outline"
            color="error"
            @click="deleteTarget = item.name"
          />
        </div>
      </template>
    </SearchableDataTable>

    <v-alert v-if="saved" type="success" variant="tonal" class="ma-4" text="Saved." />
    <v-alert
      v-if="formError"
      type="error"
      variant="tonal"
      class="ma-4"
      :text="formError"
    />
  </v-card>

  <v-dialog v-model="dialog" max-width="480">
    <v-card>
      <v-card-title>{{ editingName ? "Edit role" : "New role" }}</v-card-title>
      <v-card-text>
        <v-text-field v-model="form.role_name" label="Role name" density="compact" />
        <v-select
          v-model="form.permission_tier"
          :items="tierItems"
          item-title="title"
          item-value="value"
          label="Permission tier"
          density="compact"
          :disabled="!!editingName && roles.rows.find((r) => r.name === editingName)?.is_system"
        />
        <v-text-field
          v-model.number="form.sort_order"
          label="Sort order"
          type="number"
          density="compact"
        />
        <v-checkbox v-model="form.active" label="Active" density="compact" hide-details />
      </v-card-text>
      <v-card-actions>
        <v-spacer />
        <v-btn variant="text" @click="dialog = false">Cancel</v-btn>
        <v-btn color="primary" @click="save">Save</v-btn>
      </v-card-actions>
    </v-card>
  </v-dialog>

  <v-dialog :model-value="!!deleteTarget" max-width="400" @update:model-value="(v) => !v && (deleteTarget = null)">
    <v-card>
      <v-card-title>Delete role?</v-card-title>
      <v-card-text>This cannot be undone if the role is not assigned to any members.</v-card-text>
      <v-card-actions>
        <v-spacer />
        <v-btn variant="text" @click="deleteTarget = null">Cancel</v-btn>
        <v-btn color="error" variant="tonal" @click="executeDelete">Delete</v-btn>
      </v-card-actions>
    </v-card>
  </v-dialog>
</template>
