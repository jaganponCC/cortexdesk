<script setup lang="ts">
import { onMounted, ref } from "vue";
import { frappeCall, frappeGetDoc, frappeSetValues } from "@/api/frappe";
import { useSessionStore } from "@/stores/session";

const session = useSessionStore();
const loading = ref(true);
const saving = ref(false);
const error = ref<string | null>(null);
const message = ref("");
const panel = ref<string | undefined>("general");

const defaultMedium = ref("");
const twilioEnabled = ref(false);
const twilioRecordCalls = ref(false);
const twilioAccountSid = ref("");
const twilioAuthToken = ref("");
const twilioAppName = ref("");
const twilioNumber = ref("");

const exotelEnabled = ref(false);
const exotelRecordCall = ref(false);
const exotelAccountSid = ref("");
const exotelApiKey = ref("");
const exotelApiToken = ref("");
const exotelSubdomain = ref("");
const exotelWebhookToken = ref("");
const exotelNumber = ref("");
const exotelMobile = ref("");

const mediumOptions = ["Twilio", "Exotel", "Manual"];

async function loadTelephonyAgent() {
  try {
    const agent = await frappeGetDoc<{
      default_medium?: string;
      twilio_number?: string;
      exotel_number?: string;
      mobile_no?: string;
    }>("TP Telephony Agent", session.user);
    defaultMedium.value = agent.default_medium || "";
    twilioNumber.value = agent.twilio_number || "";
    exotelNumber.value = agent.exotel_number || "";
    exotelMobile.value = agent.mobile_no || "";
  } catch {
    defaultMedium.value = "";
  }
}

async function ensureTelephonyAgent() {
  try {
    await frappeGetDoc("TP Telephony Agent", session.user);
  } catch {
    await frappeCall("frappe.client.insert", {
      doc: {
        doctype: "TP Telephony Agent",
        user: session.user,
      },
    });
  }
}

onMounted(async () => {
  loading.value = true;
  error.value = null;
  try {
    await ensureTelephonyAgent();
    const [twilio, exotel] = await Promise.all([
      frappeGetDoc<Record<string, unknown>>("TP Twilio Settings", "TP Twilio Settings").catch(
        () => ({})
      ),
      frappeGetDoc<Record<string, unknown>>("TP Exotel Settings", "TP Exotel Settings").catch(
        () => ({})
      ),
      loadTelephonyAgent(),
    ]);
    twilioEnabled.value = !!twilio.enabled;
    twilioRecordCalls.value = !!twilio.record_calls;
    twilioAccountSid.value = String(twilio.account_sid || "");
    twilioAuthToken.value = String(twilio.auth_token || "");
    twilioAppName.value = String(twilio.app_name || "");
    exotelEnabled.value = !!exotel.enabled;
    exotelRecordCall.value = !!exotel.record_call;
    exotelAccountSid.value = String(exotel.account_sid || "");
    exotelApiKey.value = String(exotel.api_key || "");
    exotelApiToken.value = String(exotel.api_token || "");
    exotelSubdomain.value = String(exotel.subdomain || "");
    exotelWebhookToken.value = String(exotel.webhook_verify_token || "");
  } catch (e) {
    error.value = e instanceof Error ? e.message : "Failed to load telephony settings";
  } finally {
    loading.value = false;
  }
});

async function save() {
  saving.value = true;
  message.value = "";
  error.value = null;
  try {
    await Promise.all([
      frappeSetValues("TP Twilio Settings", "TP Twilio Settings", {
        enabled: twilioEnabled.value ? 1 : 0,
        record_calls: twilioRecordCalls.value ? 1 : 0,
        account_sid: twilioAccountSid.value,
        auth_token: twilioAuthToken.value,
        app_name: twilioAppName.value,
      }),
      frappeSetValues("TP Exotel Settings", "TP Exotel Settings", {
        enabled: exotelEnabled.value ? 1 : 0,
        record_call: exotelRecordCall.value ? 1 : 0,
        account_sid: exotelAccountSid.value,
        api_key: exotelApiKey.value,
        api_token: exotelApiToken.value,
        subdomain: exotelSubdomain.value,
        webhook_verify_token: exotelWebhookToken.value,
      }),
      frappeSetValues("TP Telephony Agent", session.user, {
        default_medium: defaultMedium.value,
        twilio_number: twilioNumber.value,
        exotel_number: exotelNumber.value,
        mobile_no: exotelMobile.value,
      }),
    ]);
    message.value = "Telephony settings saved";
  } catch (e) {
    error.value = e instanceof Error ? e.message : "Save failed";
  } finally {
    saving.value = false;
  }
}
</script>

<template>
  <v-card variant="outlined">
    <v-card-title class="text-subtitle-1 font-weight-bold">Telephony</v-card-title>
    <v-skeleton-loader v-if="loading" type="article" />
    <template v-else>
      <v-alert v-if="error" type="error" variant="tonal" class="mx-4 mb-2">{{ error }}</v-alert>
      <v-alert v-if="message" type="success" variant="tonal" class="mx-4 mb-2">{{ message }}</v-alert>
      <v-expansion-panels v-model="panel" variant="accordion">
        <v-expansion-panel value="general" title="General">
          <v-expansion-panel-text>
            <v-select
              v-model="defaultMedium"
              :items="mediumOptions"
              label="Default calling medium"
              density="compact"
              data-testid="telephony-default-medium"
            />
          </v-expansion-panel-text>
        </v-expansion-panel>

        <v-expansion-panel value="twilio" title="Twilio">
          <v-expansion-panel-text>
            <v-switch v-model="twilioEnabled" label="Enabled" color="primary" data-testid="twilio-enabled" />
            <v-switch
              v-model="twilioRecordCalls"
              label="Record calls"
              color="primary"
              :disabled="!twilioEnabled"
            />
            <v-text-field
              v-model="twilioAccountSid"
              label="Account SID"
              density="compact"
              class="mb-2"
              :disabled="!twilioEnabled"
            />
            <v-text-field
              v-model="twilioAuthToken"
              label="Auth token"
              type="password"
              density="compact"
              class="mb-2"
              :disabled="!twilioEnabled"
            />
            <v-text-field
              v-model="twilioAppName"
              label="TwiML app name"
              density="compact"
              class="mb-2"
              :disabled="!twilioEnabled"
            />
            <v-text-field
              v-model="twilioNumber"
              label="Twilio number (your agent)"
              density="compact"
              :disabled="!twilioEnabled"
            />
          </v-expansion-panel-text>
        </v-expansion-panel>

        <v-expansion-panel value="exotel" title="Exotel">
          <v-expansion-panel-text>
            <v-switch v-model="exotelEnabled" label="Enabled" color="primary" data-testid="exotel-enabled" />
            <v-switch
              v-model="exotelRecordCall"
              label="Record calls"
              color="primary"
              :disabled="!exotelEnabled"
            />
            <v-text-field
              v-model="exotelAccountSid"
              label="Account SID"
              density="compact"
              class="mb-2"
              :disabled="!exotelEnabled"
            />
            <v-text-field
              v-model="exotelApiKey"
              label="API key"
              density="compact"
              class="mb-2"
              :disabled="!exotelEnabled"
            />
            <v-text-field
              v-model="exotelApiToken"
              label="API token"
              type="password"
              density="compact"
              class="mb-2"
              :disabled="!exotelEnabled"
            />
            <v-text-field
              v-model="exotelSubdomain"
              label="Subdomain"
              density="compact"
              class="mb-2"
              :disabled="!exotelEnabled"
            />
            <v-text-field
              v-model="exotelWebhookToken"
              label="Webhook verify token"
              density="compact"
              class="mb-2"
              :disabled="!exotelEnabled"
            />
            <v-text-field
              v-model="exotelNumber"
              label="Exotel number (your agent)"
              density="compact"
              class="mb-2"
              :disabled="!exotelEnabled"
            />
            <v-text-field
              v-model="exotelMobile"
              label="Mobile number"
              density="compact"
              :disabled="!exotelEnabled"
            />
          </v-expansion-panel-text>
        </v-expansion-panel>
      </v-expansion-panels>
      <v-card-actions>
        <v-btn color="primary" :loading="saving" data-testid="telephony-save" @click="save">Save</v-btn>
      </v-card-actions>
    </template>
  </v-card>
</template>
