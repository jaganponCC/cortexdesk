<template>
  <SettingsLayoutBase
    :title="isNew ? __('New ticket status') : __('Edit ticket status')"
    :description="__('Map each status to an SLA category (Open, Paused, or Resolved).')"
  >
    <template #header-actions>
      <div class="flex gap-2">
        <Button :label="__('Back')" variant="subtle" @click="emit('update:step', 'list')" />
        <Button
          :label="__('Save')"
          variant="solid"
          theme="gray"
          :loading="saving"
          @click="save"
        />
      </div>
    </template>
    <template #content>
      <div v-if="loading" class="flex justify-center py-16">
        <LoadingIndicator class="w-4" />
      </div>
      <div v-else class="flex flex-col gap-4 max-w-md">
        <FormControl
          v-model="form.label_agent"
          :label="__('Label (admin view)')"
          :disabled="form.label_agent === 'Closed' && !isNew"
          required
        />
        <div class="flex items-center justify-between">
          <span class="text-sm text-ink-gray-7">{{ __("Enabled") }}</span>
          <Switch
            v-model="form.enabled"
            :disabled="form.label_agent === 'Closed'"
          />
        </div>
        <FormControl
          v-model="form.order"
          type="number"
          :label="__('Order')"
        />
        <div class="flex flex-col gap-1.5">
          <FormLabel :label="__('Category')" />
          <SelectDropdown
            v-model="form.category"
            :options="categoryOptions"
            target-class="w-full"
            :disabled="form.label_agent === 'Closed' && !isNew"
          />
        </div>
        <div class="flex flex-col gap-1.5">
          <FormLabel :label="__('Color')" />
          <SelectDropdown
            v-model="form.color"
            :options="colorOptions"
            target-class="w-full"
          />
        </div>
        <div class="flex items-center justify-between">
          <span class="text-sm text-ink-gray-7">{{
            __("Show end users a different view")
          }}</span>
          <Switch
            v-model="form.different_view"
            :disabled="form.label_agent === 'Closed'"
          />
        </div>
        <FormControl
          v-if="form.different_view"
          v-model="form.label_customer"
          :label="__('Label (customer view)')"
          required
        />
      </div>
    </template>
  </SettingsLayoutBase>
</template>

<script setup lang="ts">
import SelectDropdown from "@/components/SelectDropdown.vue";
import SettingsLayoutBase from "@/components/layouts/SettingsLayoutBase.vue";
import { __ } from "@/translation";
import {
  Button,
  createDocumentResource,
  createResource,
  FormControl,
  FormLabel,
  LoadingIndicator,
  Switch,
  toast,
} from "frappe-ui";
import { computed, reactive, ref, watch } from "vue";
import { useTicketStatusStore } from "@/stores/ticketStatus";

const props = defineProps<{ statusName: string }>();
const emit = defineEmits<{ (e: "update:step", step: "list"): void }>();

const { statuses } = useTicketStatusStore();
const isNew = computed(() => !props.statusName);
const saving = ref(false);
const loading = ref(!isNew.value);

const form = reactive({
  label_agent: "",
  label_customer: "",
  category: "Open",
  color: "Gray",
  order: 0,
  enabled: true,
  different_view: false,
});

const categoryOptions = [
  { label: __("Open"), value: "Open" },
  { label: __("Paused"), value: "Paused" },
  { label: __("Resolved"), value: "Resolved" },
];

const colorOptions = [
  "Black",
  "Gray",
  "Blue",
  "Green",
  "Red",
  "Pink",
  "Orange",
  "Amber",
  "Yellow",
  "Cyan",
  "Teal",
  "Violet",
  "purple",
].map((c) => ({ label: c, value: c }));

const statusDoc = !isNew.value
  ? createDocumentResource({
      doctype: "HD Ticket Status",
      name: props.statusName,
      auto: true,
      onSuccess(doc) {
        form.label_agent = doc.label_agent;
        form.label_customer = doc.label_customer || doc.label_agent;
        form.category = doc.category;
        form.color = doc.color || "Gray";
        form.order = doc.order || 0;
        form.enabled = Boolean(doc.enabled);
        form.different_view = Boolean(doc.different_view);
        loading.value = false;
      },
    })
  : null;

watch(
  () => props.statusName,
  () => {
    if (!props.statusName) {
      loading.value = false;
      const maxOrder = Math.max(
        0,
        ...(statuses.data || []).map((s) => s.order || 0)
      );
      form.order = maxOrder + 1;
    }
  },
  { immediate: true }
);

const insertResource = createResource({
  url: "frappe.client.insert",
  onSuccess() {
    toast.success(__("Ticket status created"));
    statuses.reload();
    emit("update:step", "list");
    saving.value = false;
  },
  onError(error: { messages?: string[] }) {
    saving.value = false;
    toast.error(
      error?.messages?.[0] || __("Could not create ticket status")
    );
  },
});

async function save() {
  if (!form.label_agent?.trim()) {
    toast.error(__("Label is required"));
    return;
  }
  if (form.different_view && !form.label_customer?.trim()) {
    toast.error(__("Customer label is required"));
    return;
  }
  saving.value = true;
  const payload = {
    label_agent: form.label_agent.trim(),
    label_customer: form.different_view
      ? form.label_customer.trim()
      : form.label_agent.trim(),
    category: form.category,
    color: form.color,
    order: Number(form.order) || 0,
    enabled: form.enabled ? 1 : 0,
    different_view: form.different_view ? 1 : 0,
  };

  if (isNew.value) {
    await insertResource.submit({
      doc: {
        doctype: "HD Ticket Status",
        ...payload,
      },
    });
    return;
  }

  if (!statusDoc) {
    saving.value = false;
    toast.error(__("Could not load ticket status for editing"));
    return;
  }

  statusDoc.setValue.submit(payload, {
    onSuccess() {
      toast.success(__("Ticket status updated"));
      statuses.reload();
      emit("update:step", "list");
      saving.value = false;
    },
    onError(error: { messages?: string[] }) {
      saving.value = false;
      toast.error(
        error?.messages?.[0] || __("Could not update ticket status")
      );
    },
  });
}
</script>
