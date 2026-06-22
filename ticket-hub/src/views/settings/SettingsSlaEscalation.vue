<script setup lang="ts">
import { onMounted, ref } from "vue";
import { frappeCall } from "@/api/frappe";

interface RecipientRow {
  email: string;
  recipient_name: string;
}

const enabled = ref(false);
const leadHours = ref(2);
const recipients = ref<RecipientRow[]>([]);
const loading = ref(true);
const saving = ref(false);
const error = ref<string | null>(null);
const message = ref("");

onMounted(async () => {
  loading.value = true;
  try {
    const s = await frappeCall<{
      enable_sla_escalation?: boolean;
      sla_escalation_lead_time_minutes?: number;
      recipients?: RecipientRow[];
    }>("helpdesk.api.settings.sla_escalation.get_settings");
    enabled.value = !!s.enable_sla_escalation;
    leadHours.value = (s.sla_escalation_lead_time_minutes || 120) / 60;
    recipients.value = s.recipients?.length
      ? s.recipients.map((r) => ({
          email: r.email || "",
          recipient_name: r.recipient_name || "",
        }))
      : [{ email: "", recipient_name: "" }];
  } catch (e) {
    error.value = e instanceof Error ? e.message : "Failed to load SLA escalation settings";
  } finally {
    loading.value = false;
  }
});

function addRecipient() {
  recipients.value.push({ email: "", recipient_name: "" });
}

function removeRecipient(index: number) {
  recipients.value.splice(index, 1);
  if (!recipients.value.length) {
    recipients.value.push({ email: "", recipient_name: "" });
  }
}

async function save() {
  saving.value = true;
  error.value = null;
  message.value = "";
  try {
    await frappeCall("helpdesk.api.settings.sla_escalation.update_settings", {
      enable_sla_escalation: enabled.value,
      sla_escalation_lead_time_minutes: Math.round(leadHours.value * 60),
      recipients: recipients.value.filter((r) => r.email.trim()),
    });
    message.value = "SLA escalation settings saved";
  } catch (e) {
    error.value = e instanceof Error ? e.message : "Failed to save";
  } finally {
    saving.value = false;
  }
}
</script>

<template>
  <v-card variant="outlined">
    <v-card-title class="text-subtitle-1 font-weight-bold">SLA escalation</v-card-title>
    <v-skeleton-loader v-if="loading" type="article" />
    <template v-else>
      <v-alert v-if="error" type="error" variant="tonal" class="mx-4 mb-2">{{ error }}</v-alert>
      <v-alert v-if="message" type="success" variant="tonal" class="mx-4 mb-2">{{ message }}</v-alert>
      <v-card-text>
        <v-switch
          v-model="enabled"
          label="Enable SLA escalation emails"
          color="primary"
          class="mb-2"
          data-testid="sla-escalation-enable"
        />
        <v-text-field
          v-model.number="leadHours"
          label="Lead time before deadline (hours)"
          type="number"
          min="0"
          step="0.25"
          density="compact"
          class="mb-4"
          data-testid="sla-escalation-lead-hours"
          :disabled="!enabled"
        />
        <div class="d-flex align-center justify-space-between mb-2">
          <span class="text-body-2 font-weight-medium">Authority recipients</span>
          <v-btn
            size="small"
            variant="tonal"
            :disabled="!enabled"
            data-testid="sla-escalation-add-recipient"
            @click="addRecipient"
          >
            Add recipient
          </v-btn>
        </div>
        <div
          v-for="(row, index) in recipients"
          :key="index"
          class="d-flex ga-2 mb-2 align-start flex-wrap"
        >
          <v-text-field
            v-model="row.email"
            label="Email"
            type="email"
            density="compact"
            class="flex-grow-1"
            :disabled="!enabled"
            :data-testid="`sla-escalation-recipient-email-${index}`"
          />
          <v-text-field
            v-model="row.recipient_name"
            label="Name (optional)"
            density="compact"
            class="flex-grow-1"
            :disabled="!enabled"
          />
          <v-btn
            icon="mdi-delete-outline"
            variant="text"
            :disabled="!enabled"
            @click="removeRecipient(index)"
          />
        </div>
      </v-card-text>
      <v-card-actions>
        <v-btn color="primary" :loading="saving" data-testid="sla-escalation-save" @click="save">
          Save
        </v-btn>
      </v-card-actions>
    </template>
  </v-card>
</template>
