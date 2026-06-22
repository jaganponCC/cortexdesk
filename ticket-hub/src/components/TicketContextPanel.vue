<script setup lang="ts">
import { computed, onMounted, ref, watch } from "vue";
import IssueSidebarBlock from "@/components/IssueSidebarBlock.vue";
import TicketAssignPanel from "@/components/TicketAssignPanel.vue";
import TicketWatchersPanel from "@/components/TicketWatchersPanel.vue";
import TicketAttachmentChips from "@/components/TicketAttachmentChips.vue";
import TicketCustomFieldsForm from "@/components/TicketCustomFieldsForm.vue";
import { frappeCall } from "@/api/frappe";
import { useTicketStatusesStore } from "@/stores/ticketStatuses";
import {
  useTicketFormFieldsStore,
  type CustomFieldValues,
} from "@/stores/ticketFormFields";
import { useTicketBuiltinFieldsStore } from "@/stores/ticketBuiltinFields";
import { useTicketFormScripts } from "@/composables/useTicketFormScripts";
import { formatDateTimeUtc } from "@/utils/datetime";
import { isClosedStatus } from "@/utils/ticketClose";
import type { TicketContact, TicketDoc } from "@/stores/ticketDetail";

const props = defineProps<{
  doc: TicketDoc | null;
  contact: TicketContact | null;
  assignees: string[];
  saving?: boolean;
  canClose?: boolean;
  closedStatuses?: string[];
  creatorLabel?: string;
  ticketFiles?: { name?: string; file_name: string; file_url: string }[];
  formScripts?: string[];
}>();

const emit = defineEmits<{
  "apply-changes": [payload: { status: string; priority: string; project?: string }];
  "save-custom-fields": [values: CustomFieldValues];
  assigned: [];
}>();

const statuses = useTicketStatusesStore();
const formFields = useTicketFormFieldsStore();
const builtinFields = useTicketBuiltinFieldsStore();
const draftStatus = ref("");
const draftPriority = ref("");
const draftProject = ref("");
const priorityOptions = ref<string[]>(["Low", "Medium", "High", "Urgent"]);
const scriptPriorityOptions = ref<string[]>([]);

const formDoc = computed(() => ({
  ticket_type: props.doc?.ticket_type || "",
  priority: draftPriority.value,
  status: draftStatus.value,
}));

useTicketFormScripts(
  computed(() => props.formScripts || []),
  formDoc,
  { priority: scriptPriorityOptions }
);

const prioritySelectItems = computed(() => {
  const names = scriptPriorityOptions.value.length
    ? scriptPriorityOptions.value
    : priorityOptions.value;
  return names.map((name) => ({ title: name, value: name }));
});
const projectOptions = ref<{ title: string; value: string }[]>([]);
const canEditProject = ref(false);
const projectLabel = ref("");
const customValues = ref<CustomFieldValues>({});
const detailCustomFields = computed(() => formFields.fieldsForDetail());
const showWatchers = computed(() => builtinFields.showWatchersOnDetail());

const statusOptions = computed(() => {
  let options = statuses.rows.length
    ? statuses.statusOptions()
    : [
        { title: "Open", value: "Open" },
        { title: "Replied", value: "Replied" },
        { title: "Resolved", value: "Resolved" },
        { title: "Closed", value: "Closed" },
      ];
  if (props.canClose === false) {
    const closed = props.closedStatuses || ["Closed"];
    options = options.filter((option) => !isClosedStatus(option.value, closed));
  }
  return options;
});

const hasPendingChanges = computed(
  () =>
    !!props.doc &&
    (draftStatus.value !== props.doc.status ||
      draftPriority.value !== (props.doc.priority || "") ||
      (canEditProject.value && draftProject.value !== (props.doc.cc_project || "")))
);

const contactLabel = computed(() => {
  if (!props.contact) return "—";
  return props.contact.email_id || props.contact.name || "—";
});

const contactPhone = computed(() => {
  if (!props.contact) return "";
  return props.contact.mobile_no || props.contact.phone || "";
});

const readOnlyProjectLabel = computed(() => {
  if (projectLabel.value) return projectLabel.value;
  return props.doc?.cc_project || "—";
});

const pickerProject = computed(() => draftProject.value || props.doc?.cc_project || "");

const showProjectPicker = computed(
  () => canEditProject.value && projectOptions.value.length > 0
);

function mergeProjectOptions(
  projects: { name: string; project_name: string }[],
  currentProject?: string
) {
  const options = (projects || []).map((p) => ({
    title: p.project_name || p.name,
    value: p.name,
  }));
  if (currentProject && !options.some((o) => o.value === currentProject)) {
    options.unshift({ title: currentProject, value: currentProject });
  }
  projectOptions.value = options;
  const match = options.find((o) => o.value === currentProject);
  projectLabel.value = match?.title || currentProject || "";
}

async function loadProjectOptions(ticketId: string) {
  try {
    const data = await frappeCall<{
      projects: { name: string; project_name: string }[];
      can_edit_project: boolean;
      current_project?: string;
    }>("helpdesk.api.tenant.get_ticket_editable_projects", { ticket_id: ticketId });
    canEditProject.value = !!data.can_edit_project;
    mergeProjectOptions(data.projects || [], data.current_project);
    if (data.current_project) {
      draftProject.value = data.current_project;
    }
  } catch {
    canEditProject.value = false;
    mergeProjectOptions([], props.doc?.cc_project);
  }
}

watch(
  () =>
    props.doc
      ? [props.doc.name, props.doc.cc_custom_field_values, props.doc.cc_organization]
      : null,
  async (state) => {
    if (!state || !props.doc) return;
    const doc = props.doc;
    draftStatus.value = doc.status;
    draftPriority.value = doc.priority || "";
    draftProject.value = doc.cc_project || "";
    customValues.value = formFields.parseValues(doc.cc_custom_field_values);
    await Promise.all([
      formFields.fetchSchema(doc.cc_organization, doc.name),
      builtinFields.fetchSchema(doc.cc_organization, "detail"),
    ]);
    loadProjectOptions(doc.name);
  },
  { immediate: true }
);

onMounted(async () => {
  await statuses.fetch();
  try {
    const pri = await frappeCall<{ name: string }[]>(
      "helpdesk.api.ticket_metadata.get_scoped_ticket_priorities"
    );
    if (pri?.length) priorityOptions.value = pri.map((p) => p.name);
  } catch {
    /* keep defaults */
  }
});

function applyChanges() {
  if (!props.doc || !hasPendingChanges.value) return;
  emit("apply-changes", {
    status: draftStatus.value,
    priority: draftPriority.value,
    project: canEditProject.value ? draftProject.value : undefined,
  });
}

function saveCustomFields() {
  emit("save-custom-fields", customValues.value);
}
</script>

<template>
  <div v-if="doc" class="issue-sidebar" aria-label="Ticket details">
    <IssueSidebarBlock title="Status">
      <div class="mb-3">
        <div class="text-caption text-medium-emphasis mb-2" id="status-select-label">Status</div>
        <v-select
          v-model="draftStatus"
          :items="statusOptions"
          item-title="title"
          item-value="value"
          density="compact"
          variant="outlined"
          hide-details
          :disabled="saving"
          aria-labelledby="status-select-label"
        />
      </div>

      <div class="mb-3">
        <div class="text-caption text-medium-emphasis mb-2" id="priority-select-label">Priority</div>
        <v-select
          v-model="draftPriority"
          :items="prioritySelectItems"
          item-title="title"
          item-value="value"
          density="compact"
          variant="outlined"
          hide-details
          :disabled="saving"
          aria-labelledby="priority-select-label"
        />
      </div>

      <div v-if="showProjectPicker" class="mb-3">
        <div class="text-caption text-medium-emphasis mb-2" id="project-select-label">Project</div>
        <v-select
          v-model="draftProject"
          :items="projectOptions"
          item-title="title"
          item-value="value"
          density="compact"
          variant="outlined"
          hide-details
          :disabled="saving"
          aria-labelledby="project-select-label"
        />
      </div>

      <v-btn
        color="primary"
        block
        size="small"
        :disabled="!hasPendingChanges || saving"
        :loading="saving"
        aria-label="Apply ticket changes"
        @click="applyChanges"
      >
        Apply changes
      </v-btn>
    </IssueSidebarBlock>

    <IssueSidebarBlock v-if="detailCustomFields.length" title="Custom fields">
      <v-row dense>
        <TicketCustomFieldsForm
          :fields="detailCustomFields"
          v-model="customValues"
        />
      </v-row>
      <v-btn
        color="primary"
        block
        size="small"
        class="mt-2"
        :loading="saving"
        @click="saveCustomFields"
      >
        Save custom fields
      </v-btn>
    </IssueSidebarBlock>

    <IssueSidebarBlock title="Assignee" compact>
      <TicketAssignPanel
        :key="`assign-${pickerProject}`"
        :ticket-id="doc.name"
        :assignees="assignees"
        :project="pickerProject"
        :organization="doc.cc_organization"
        :saving="saving"
        embedded
        @assigned="emit('assigned')"
      />
    </IssueSidebarBlock>

    <IssueSidebarBlock v-if="showWatchers" title="Watchers" compact>
      <TicketWatchersPanel
        :key="`watch-${pickerProject}`"
        :ticket-id="doc.name"
        :project="pickerProject"
        :organization="doc.cc_organization"
      />
    </IssueSidebarBlock>

    <IssueSidebarBlock title="Details" compact>
      <v-list density="compact" class="pa-0 bg-transparent">
        <v-list-item title="Ticket ID" :subtitle="doc.name" />
        <v-list-item title="Contact" :subtitle="contactLabel" />
        <v-list-item v-if="contactPhone">
          <template #title>
            <span class="text-body-2">Phone</span>
          </template>
          <template #subtitle>
            <div class="d-flex align-center gap-2">
              <span>{{ contactPhone }}</span>
              <v-btn
                :href="`tel:${contactPhone}`"
                size="x-small"
                variant="tonal"
                prepend-icon="mdi-phone"
                tag="a"
              >
                Call
              </v-btn>
            </div>
          </template>
        </v-list-item>
        <v-list-item
          v-if="!showProjectPicker"
          title="Project"
          :subtitle="readOnlyProjectLabel"
        />
        <v-list-item title="Organization" :subtitle="doc.cc_organization || '—'" />
        <v-list-item
          v-for="field in detailCustomFields"
          :key="field.fieldname"
          :title="field.label"
          :subtitle="formFields.formatListValue(field, customValues[field.fieldname])"
        />
        <v-list-item title="Created by" :subtitle="creatorLabel || doc.owner || doc.raised_by || '—'" />
        <v-list-item title="Created" :subtitle="formatDateTimeUtc(doc.creation)" />
        <v-list-item title="Raised by" :subtitle="doc.raised_by || '—'" />
        <v-list-item title="Modified" :subtitle="formatDateTimeUtc(doc.modified)" />
      </v-list>

      <div v-if="ticketFiles?.length" class="mt-3">
        <div class="text-caption text-medium-emphasis mb-2">Documents</div>
        <TicketAttachmentChips :attachments="ticketFiles" />
      </div>
    </IssueSidebarBlock>
  </div>
</template>
