<template>
  <SettingsLayoutBase
    :description="
      __(
        'Automatically notify authority contacts before a ticket breaches its first-response SLA deadline.'
      )
    "
  >
    <template #title>
      <div class="flex items-center gap-2">
        <h1 class="text-lg font-semibold text-ink-gray-8">
          {{ __("SLA Escalation") }}
        </h1>
        <UnsavedBadge :show="isDirty" />
      </div>
    </template>
    <template #header-actions>
      <Transition name="fade">
        <Button
          v-if="isDirty"
          data-testid="sla-escalation-save"
          :label="__('Save')"
          variant="solid"
          :loading="saveResource.loading"
          @click="save"
        />
      </Transition>
    </template>
    <template #content>
      <div
        v-if="loadResource.loading && !loadResource.data"
        class="flex items-center justify-center py-16"
      >
        <LoadingIndicator class="w-4" />
      </div>
      <div v-else class="flex flex-col gap-8 max-w-2xl">
        <div class="flex items-center justify-between">
          <div class="flex flex-col gap-1">
            <span class="text-base font-medium text-ink-gray-8">{{
              __("Enable SLA escalation emails")
            }}</span>
            <span class="text-p-sm text-ink-gray-6">{{
              __(
                "When enabled, authority recipients receive a warning before an open ticket hits its response SLA deadline without a first reply."
              )
            }}</span>
          </div>
          <Switch v-model="form.enabled" data-testid="sla-escalation-enable" />
        </div>

        <div class="flex flex-col gap-2">
          <span class="text-sm text-ink-gray-6">{{
            __("Lead time before deadline")
          }}</span>
          <div class="flex items-center gap-3">
            <FormControl
              v-model="form.leadHours"
              data-testid="sla-escalation-lead-hours"
              type="number"
              class="w-24"
              :disabled="!form.enabled"
              min="0"
              step="0.25"
            />
            <span class="text-sm text-ink-gray-7">{{ __("hours") }}</span>
            <span class="text-sm text-ink-gray-5">({{ leadMinutesLabel }})</span>
          </div>
          <p class="text-p-xs text-ink-gray-5">
            {{
              __(
                "Example: 2 hours means the email is sent when the current time reaches 2 hours before the ticket's response_by deadline."
              )
            }}
          </p>
        </div>

        <div class="flex flex-col gap-3">
          <div class="flex items-center justify-between">
            <span class="text-base font-medium text-ink-gray-8">{{
              __("Authority recipients")
            }}</span>
            <Button
              data-testid="sla-escalation-add-recipient"
              :label="__('Add recipient')"
              variant="subtle"
              :disabled="!form.enabled"
              @click="addRecipient"
            >
              <template #prefix>
                <LucidePlus class="size-4" />
              </template>
            </Button>
          </div>
          <div
            v-if="!form.recipients.length"
            class="rounded-lg border border-dashed border-outline-gray-2 p-6 text-center text-sm text-ink-gray-5"
          >
            {{ __("No recipients configured") }}
          </div>
          <div
            v-for="(row, index) in form.recipients"
            :key="index"
            class="grid grid-cols-1 gap-3 sm:grid-cols-[1fr_1fr_auto]"
          >
            <FormControl
              v-model="row.email"
              :data-testid="`sla-escalation-recipient-email-${index}`"
              type="email"
              :placeholder="__('Email')"
              :disabled="!form.enabled"
            />
            <FormControl
              v-model="row.recipient_name"
              :data-testid="`sla-escalation-recipient-name-${index}`"
              type="text"
              :placeholder="__('Name (optional)')"
              :disabled="!form.enabled"
            />
            <Button
              variant="ghost"
              theme="gray"
              :data-testid="`sla-escalation-recipient-remove-${index}`"
              :disabled="!form.enabled"
              @click="removeRecipient(index)"
            >
              <LucideTrash2 class="size-4" />
            </Button>
          </div>
        </div>
      </div>
    </template>
  </SettingsLayoutBase>
</template>

<script setup lang="ts">
import SettingsLayoutBase from "@/components/layouts/SettingsLayoutBase.vue";
import UnsavedBadge from "@/components/UnsavedBadge.vue";
import { __ } from "@/translation";
import {
  Button,
  createResource,
  FormControl,
  LoadingIndicator,
  Switch,
  toast,
} from "frappe-ui";
import { computed, reactive, ref, watch } from "vue";
import LucidePlus from "~icons/lucide/plus";
import LucideTrash2 from "~icons/lucide/trash-2";
import { disableSettingModalOutsideClick } from "../settingsModal";

interface RecipientRow {
  email: string;
  recipient_name: string;
}

const form = reactive({
  enabled: false,
  leadHours: 2,
  recipients: [] as RecipientRow[],
});

const initialSnapshot = ref("");

const loadResource = createResource({
  url: "helpdesk.api.settings.sla_escalation.get_settings",
  auto: true,
  onSuccess(data: {
    enable_sla_escalation: boolean;
    sla_escalation_lead_time_minutes: number;
    recipients: RecipientRow[];
  }) {
    applyServerData(data);
    initialSnapshot.value = snapshot();
  },
});

const saveResource = createResource({
  url: "helpdesk.api.settings.sla_escalation.update_settings",
  auto: false,
  makeParams: () => ({
    enable_sla_escalation: form.enabled ? 1 : 0,
    sla_escalation_lead_time_minutes: Math.round(form.leadHours * 60),
    recipients: form.recipients.filter((r) => r.email?.trim()),
  }),
  onSuccess(data) {
    applyServerData(data);
    initialSnapshot.value = snapshot();
    toast.success(__("SLA escalation settings saved"));
  },
});

function applyServerData(data: {
  enable_sla_escalation: boolean;
  sla_escalation_lead_time_minutes: number;
  recipients: RecipientRow[];
}) {
  form.enabled = Boolean(data.enable_sla_escalation);
  form.leadHours = (data.sla_escalation_lead_time_minutes || 120) / 60;
  form.recipients = (data.recipients || []).map((r) => ({
    email: r.email || "",
    recipient_name: r.recipient_name || "",
  }));
}

function snapshot() {
  return JSON.stringify({
    enabled: form.enabled,
    leadHours: form.leadHours,
    recipients: form.recipients,
  });
}

const isDirty = computed(
  () => !!initialSnapshot.value && snapshot() !== initialSnapshot.value
);

const leadMinutesLabel = computed(() =>
  __("{0} minutes", [String(Math.round(form.leadHours * 60))])
);

function addRecipient() {
  form.recipients.push({ email: "", recipient_name: "" });
}

function removeRecipient(index: number) {
  form.recipients.splice(index, 1);
}

async function save() {
  if (form.enabled) {
    const valid = form.recipients.some((r) => r.email?.trim().includes("@"));
    if (!valid) {
      toast.error(__("Add at least one valid recipient email"));
      return;
    }
    if (form.leadHours < 0) {
      toast.error(__("Lead time cannot be negative"));
      return;
    }
  }
  await saveResource.submit();
}

watch(isDirty, (dirty) => {
  disableSettingModalOutsideClick.value = dirty;
});
</script>
