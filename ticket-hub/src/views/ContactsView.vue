<script setup lang="ts">
import { onMounted, ref } from "vue";
import { frappeGetList, frappeInsert } from "@/api/frappe";
import { useWorkspaceStore } from "@/stores/workspace";

interface ContactRow {
  name: string;
  full_name?: string;
  email_id?: string;
  mobile_no?: string;
}

const ws = useWorkspaceStore();
const rows = ref<ContactRow[]>([]);
const loading = ref(false);
const dialog = ref(false);
const form = ref({ first_name: "", email_id: "", mobile_no: "" });

async function fetch() {
  loading.value = true;
  try {
    rows.value = await frappeGetList<ContactRow>("Contact", {
      fields: ["name", "full_name", "email_id", "mobile_no"],
      limit: 200,
      order_by: "modified desc",
    });
  } finally {
    loading.value = false;
  }
}

async function create() {
  await frappeInsert({
    doctype: "Contact",
    first_name: form.value.first_name,
    email_ids: [{ email_id: form.value.email_id, is_primary: 1 }],
    mobile_no: form.value.mobile_no,
  });
  dialog.value = false;
  form.value = { first_name: "", email_id: "", mobile_no: "" };
  await fetch();
}

onMounted(async () => {
  await ws.fetchContext();
  await fetch();
});
</script>

<template>
  <v-card>
    <v-card-title class="d-flex justify-space-between align-center">
      <span class="text-h6 font-weight-bold">Contacts</span>
      <v-btn color="primary" size="small" prepend-icon="mdi-plus" @click="dialog = true">
        New contact
      </v-btn>
    </v-card-title>
    <SearchableDataTable
      :items="rows"
      :loading="loading"
      density="compact"
      :headers="[
        { title: 'Name', key: 'full_name' },
        { title: 'Email', key: 'email_id' },
        { title: 'Mobile', key: 'mobile_no' },
        { title: 'ID', key: 'name' },
      ]"
    >
      <template #no-data>
        <div class="text-center pa-8 text-medium-emphasis">No contacts found.</div>
      </template>
    </SearchableDataTable>
  </v-card>

  <v-dialog v-model="dialog" max-width="480">
    <v-card>
      <v-card-title>New contact</v-card-title>
      <v-card-text>
        <v-text-field v-model="form.first_name" label="First name" density="compact" />
        <v-text-field v-model="form.email_id" label="Email" density="compact" />
        <v-text-field v-model="form.mobile_no" label="Mobile" density="compact" />
      </v-card-text>
      <v-card-actions>
        <v-spacer />
        <v-btn variant="text" @click="dialog = false">Cancel</v-btn>
        <v-btn color="primary" @click="create">Create</v-btn>
      </v-card-actions>
    </v-card>
  </v-dialog>
</template>
