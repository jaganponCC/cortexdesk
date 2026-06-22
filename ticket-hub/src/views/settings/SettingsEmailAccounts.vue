<script setup lang="ts">
import { computed, onMounted, ref } from "vue";
import { frappeCall, frappeGetList } from "@/api/frappe";

interface EmailAccountRow {
  name: string;
  email_id: string;
  email_account_name?: string;
  service?: string;
  enable_incoming?: number;
  enable_outgoing?: number;
  default_incoming?: number;
  default_outgoing?: number;
}

const SERVICES = [
  { value: "GMail", label: "Gmail", info: "Use a Google App Password for IMAP/SMTP." },
  { value: "Outlook", label: "Outlook", info: "Use your Microsoft account app password." },
  { value: "Custom", label: "Custom", info: "Enter IMAP/SMTP server details manually." },
] as const;

const rows = ref<EmailAccountRow[]>([]);
const loading = ref(true);
const saving = ref(false);
const dialog = ref(false);
const error = ref<string | null>(null);
const message = ref("");

const form = ref({
  service: "GMail" as (typeof SERVICES)[number]["value"],
  email_id: "",
  email_account_name: "",
  password: "",
  awaiting_password: false,
  enable_incoming: true,
  enable_outgoing: true,
  default_incoming: true,
  default_outgoing: false,
  email_server: "",
  smtp_server: "",
  incoming_port: 993,
  smtp_port: 587,
});

const selectedService = computed(() =>
  SERVICES.find((s) => s.value === form.value.service)
);

async function load() {
  loading.value = true;
  error.value = null;
  try {
    rows.value = await frappeGetList<EmailAccountRow>("Email Account", {
      fields: [
        "name",
        "email_id",
        "email_account_name",
        "service",
        "enable_incoming",
        "enable_outgoing",
        "default_incoming",
        "default_outgoing",
      ],
      filters: [["email_id", "not like", "%example%"]],
      order_by: "modified desc",
      limit: 50,
    });
  } catch (e) {
    error.value = e instanceof Error ? e.message : "Failed to load email accounts";
    rows.value = [];
  } finally {
    loading.value = false;
  }
}

function openDialog() {
  form.value = {
    service: "GMail",
    email_id: "",
    email_account_name: "",
    password: "",
    awaiting_password: false,
    enable_incoming: true,
    enable_outgoing: true,
    default_incoming: true,
    default_outgoing: false,
    email_server: "",
    smtp_server: "",
    incoming_port: 993,
    smtp_port: 587,
  };
  dialog.value = true;
}

async function createAccount() {
  saving.value = true;
  error.value = null;
  message.value = "";
  try {
    const data: Record<string, unknown> = {
      service: form.value.service,
      email_id: form.value.email_id.trim(),
      email_account_name:
        form.value.email_account_name.trim() || form.value.email_id.trim(),
      enable_incoming: form.value.enable_incoming ? 1 : 0,
      enable_outgoing: form.value.enable_outgoing ? 1 : 0,
      default_incoming: form.value.default_incoming ? 1 : 0,
      default_outgoing: form.value.default_outgoing ? 1 : 0,
      password: form.value.password,
      awaiting_password: form.value.awaiting_password ? 1 : 0,
    };
    if (form.value.service === "Custom") {
      data.email_server = form.value.email_server;
      data.smtp_server = form.value.smtp_server;
      data.incoming_port = form.value.incoming_port;
      data.smtp_port = form.value.smtp_port;
    }
    await frappeCall<string>("helpdesk.api.settings.email.create_email_account", {
      data,
    });
    dialog.value = false;
    message.value = "Email account created";
    await load();
  } catch (e) {
    error.value = e instanceof Error ? e.message : "Failed to create email account";
  } finally {
    saving.value = false;
  }
}

onMounted(load);
</script>

<template>
  <v-card variant="outlined">
    <v-card-title class="d-flex align-center justify-space-between">
      <span class="text-subtitle-1 font-weight-bold">Email accounts</span>
      <v-btn color="primary" size="small" data-testid="email-account-new" @click="openDialog">
        New account
      </v-btn>
    </v-card-title>
    <v-card-text class="text-body-2 text-medium-emphasis">
      Incoming accounts append to HD Ticket (same wiring as Helpdesk desk settings).
    </v-card-text>
    <v-alert v-if="error" type="error" variant="tonal" class="mx-4 mb-2">{{ error }}</v-alert>
    <v-alert v-if="message" type="success" variant="tonal" class="mx-4 mb-2">{{ message }}</v-alert>
    <v-skeleton-loader v-if="loading" type="table" />
    <v-table v-else density="compact" data-testid="email-account-table">
      <thead>
        <tr>
          <th>Email</th>
          <th>Service</th>
          <th>Incoming</th>
          <th>Outgoing</th>
        </tr>
      </thead>
      <tbody>
        <tr v-if="!rows.length">
          <td colspan="4" class="text-medium-emphasis">No email accounts configured.</td>
        </tr>
        <tr v-for="row in rows" :key="row.name">
          <td>{{ row.email_account_name || row.email_id }}</td>
          <td>{{ row.service || "—" }}</td>
          <td>{{ row.enable_incoming ? "Yes" : "No" }}</td>
          <td>{{ row.enable_outgoing ? "Yes" : "No" }}</td>
        </tr>
      </tbody>
    </v-table>

    <v-dialog v-model="dialog" max-width="560">
      <v-card>
        <v-card-title>Add email account</v-card-title>
        <v-card-text>
          <v-select
            v-model="form.service"
            :items="SERVICES"
            item-title="label"
            item-value="value"
            label="Provider"
            density="compact"
            class="mb-2"
          />
          <v-alert v-if="selectedService" type="info" variant="tonal" density="compact" class="mb-2">
            {{ selectedService.info }}
          </v-alert>
          <v-text-field
            v-model="form.email_id"
            label="Email address"
            type="email"
            density="compact"
            class="mb-2"
            data-testid="email-account-email"
          />
          <v-text-field
            v-model="form.email_account_name"
            label="Account name (optional)"
            density="compact"
            class="mb-2"
          />
          <v-text-field
            v-model="form.password"
            label="Password / app password"
            type="password"
            density="compact"
            class="mb-2"
            data-testid="email-account-password"
          />
          <v-switch
            v-model="form.awaiting_password"
            label="Set password later (skip connection test)"
            color="primary"
            density="compact"
            class="mb-2"
          />
          <template v-if="form.service === 'Custom'">
            <v-text-field
              v-model="form.email_server"
              label="IMAP server"
              density="compact"
              class="mb-2"
            />
            <v-text-field
              v-model.number="form.incoming_port"
              label="IMAP port"
              type="number"
              density="compact"
              class="mb-2"
            />
            <v-text-field
              v-model="form.smtp_server"
              label="SMTP server"
              density="compact"
              class="mb-2"
            />
            <v-text-field
              v-model.number="form.smtp_port"
              label="SMTP port"
              type="number"
              density="compact"
              class="mb-2"
            />
          </template>
          <v-switch v-model="form.enable_incoming" label="Enable incoming" color="primary" />
          <v-switch v-model="form.enable_outgoing" label="Enable outgoing" color="primary" />
          <v-switch v-model="form.default_incoming" label="Default incoming" color="primary" />
          <v-switch v-model="form.default_outgoing" label="Default outgoing" color="primary" />
        </v-card-text>
        <v-card-actions>
          <v-spacer />
          <v-btn variant="text" @click="dialog = false">Cancel</v-btn>
          <v-btn
            color="primary"
            :loading="saving"
            data-testid="email-account-save"
            @click="createAccount"
          >
            Create
          </v-btn>
        </v-card-actions>
      </v-card>
    </v-dialog>
  </v-card>
</template>
