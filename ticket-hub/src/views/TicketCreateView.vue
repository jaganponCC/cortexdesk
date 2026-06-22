<script setup lang="ts">
import { computed, onMounted, ref, watch } from "vue";
import { useRoute, useRouter } from "vue-router";
import CreateTicketAttachments, {
  type TicketAttachment,
} from "@/components/CreateTicketAttachments.vue";
import DiscardConfirmDialog from "@/components/DiscardConfirmDialog.vue";
import IssueSidebarBlock from "@/components/IssueSidebarBlock.vue";
import { useDiscardFormGuard, valuesDiffer } from "@/composables/useDiscardFormGuard";
import TicketCreateKbSuggestions from "@/components/TicketCreateKbSuggestions.vue";
import TicketBuiltinFieldsForm from "@/components/TicketBuiltinFieldsForm.vue";
import TicketCustomFieldsForm from "@/components/TicketCustomFieldsForm.vue";
import TicketTemplateFields from "@/components/TicketTemplateFields.vue";
import { useTicketFormScripts } from "@/composables/useTicketFormScripts";
import { useTicketCreateStore } from "@/stores/ticketCreate";
import {
  useTicketFormFieldsStore,
  type CustomFieldValues,
} from "@/stores/ticketFormFields";
import {
  useTicketBuiltinFieldsStore,
  type BuiltinFieldSchema,
  type BuiltinFieldValues,
} from "@/stores/ticketBuiltinFields";
import { useToastStore } from "@/stores/toast";
import { validateRequired } from "@/utils/validation";

const router = useRouter();
const route = useRoute();
const create = useTicketCreateStore();
const formFields = useTicketFormFieldsStore();
const builtinFields = useTicketBuiltinFieldsStore();

const subject = ref("");
const description = ref("");
const priority = ref("");
const ticketType = ref("");
const project = ref("");
const organization = ref("");
const attachments = ref<TicketAttachment[]>([]);
const customValues = ref<CustomFieldValues>({});
const builtinValues = ref<BuiltinFieldValues>({});
const assignee = ref<string | null>(null);
const watchers = ref<string[]>([]);
const templateFieldValues = ref<Record<string, string | number | boolean>>({});
const scriptPriorityOptions = ref<string[]>([]);
const validationErrors = ref<string[]>([]);
const toast = useToastStore();
const formBaseline = ref<Record<string, unknown> | null>(null);

const {
  showDiscardConfirm,
  requestClose,
  confirmDiscard,
  cancelDiscard,
  navigateWithoutConfirm,
  useRouteLeaveGuard,
} = useDiscardFormGuard(() => {
  if (!formBaseline.value) return false;
  return valuesDiffer(captureFormSnapshot(), formBaseline.value);
});

useRouteLeaveGuard();

function captureFormSnapshot() {
  return {
    subject: subject.value,
    description: description.value,
    priority: priority.value,
    ticketType: ticketType.value,
    project: project.value,
    organization: organization.value,
    attachments: attachments.value,
    customValues: customValues.value,
    builtinValues: builtinValues.value,
    assignee: assignee.value,
    watchers: watchers.value,
    templateFieldValues: templateFieldValues.value,
  };
}

function leaveCreatePage() {
  requestClose(() => {
    if (window.history.state?.back) {
      router.back();
      return;
    }
    router.push({ name: "tickets" });
  });
}

const DEFAULT_TEMPLATE = "Default";

const selectedTemplateId = computed(() => {
  const param = route.params.templateId;
  return typeof param === "string" && param ? param : DEFAULT_TEMPLATE;
});

const templateItems = computed(() =>
  create.templates.map((row) => ({
    title: row.template_name || row.name,
    value: row.name,
  }))
);

const formDoc = computed(() => ({
  ticket_type: ticketType.value,
  priority: priority.value,
}));

useTicketFormScripts(
  computed(() => create.context?.form_scripts || []),
  formDoc,
  { priority: scriptPriorityOptions },
  { priority, ticket_type: ticketType }
);

const priorityItems = computed(() => {
  const names = scriptPriorityOptions.value.length
    ? scriptPriorityOptions.value
    : create.priorities.map((p) => p.name);
  return names.map((name) => ({ title: name, value: name }));
});

const typeItems = computed(() =>
  create.ticketTypes.map((t) => ({ title: t.name, value: t.name }))
);

const showOrgPicker = computed(() => !!create.context?.show_organization_picker);

const filteredProjects = computed(() => {
  if (!showOrgPicker.value || !organization.value) return create.projectItems;
  return create.projectItems.filter((p) => p.org === organization.value);
});

const createCustomFields = computed(() => formFields.fieldsForCreate());

const templateFieldsValid = computed(() =>
  (create.templateDetail?.fields || [])
    .filter(
      (field) =>
        field.required &&
        !["priority", "customer", "cc_organization", "cc_project", "status"].includes(
          field.fieldname
        )
    )
    .every((field) => {
      const value = templateFieldValues.value[field.fieldname];
      return value !== "" && value !== null && value !== undefined;
    })
);

const createBuiltinFields = computed(() => builtinFields.planningFieldsForCreate());
const showAssigneeOnCreate = computed(() => builtinFields.showAssigneeOnCreate());
const showWatchersOnCreate = computed(() => builtinFields.showWatchersOnCreate());
const assigneeWatchersFields = computed(() => {
  const fields: BuiltinFieldSchema[] = [];
  if (showAssigneeOnCreate.value) {
    fields.push(
      builtinFields.orgSchema.find((f) => f.fieldname === "assignee") || {
        name: "assignee",
        fieldname: "assignee",
        label: "Assignee",
        fieldtype: "Assignee",
        options: [],
        mandatory: false,
        show_on_create: true,
        show_on_detail: true,
        show_in_list: false,
        idx: 90,
      }
    );
  }
  if (showWatchersOnCreate.value) {
    fields.push(
      builtinFields.orgSchema.find((f) => f.fieldname === "watchers") || {
        name: "watchers",
        fieldname: "watchers",
        label: "Watchers",
        fieldtype: "Watchers",
        options: [],
        mandatory: false,
        show_on_create: true,
        show_on_detail: true,
        show_in_list: false,
        idx: 100,
      }
    );
  }
  return fields;
});

const activeOrg = computed(
  () =>
    organization.value ||
    filteredProjects.value.find((p) => p.value === project.value)?.org ||
    create.context?.projects?.[0]?.cc_organization
);

const builtinFieldsValid = computed(() => {
  const fields = [...assigneeWatchersFields.value, ...createBuiltinFields.value];
  return fields.every((field) => {
    if (!field.mandatory) return true;
    if (field.fieldname === "assignee") return !!assignee.value;
    if (field.fieldname === "watchers") return watchers.value.length > 0;
    const value = builtinValues.value[field.fieldname];
    if (value === 0) return true;
    return value !== "" && value !== null && value !== undefined;
  });
});

const customFieldsValid = computed(() =>
  createCustomFields.value.every((field) => {
    if (!field.mandatory) return true;
    const value = customValues.value[field.fieldname];
    if (field.fieldtype === "MultiSelect") {
      return Array.isArray(value) && value.length > 0;
    }
    return String(value || "").trim().length > 0;
  })
);

const canSubmit = computed(
  () =>
    !!create.context?.can_create_ticket &&
    subject.value.trim() &&
    priority.value &&
    ticketType.value &&
    project.value &&
    (!showOrgPicker.value || organization.value) &&
    description.value.trim() &&
    customFieldsValid.value &&
    templateFieldsValid.value &&
    builtinFieldsValid.value
);

function collectValidationErrors(): string[] {
  const errors: string[] = [];
  const subjectError = validateRequired(subject.value, "Title");
  if (subjectError) errors.push(subjectError);
  const descriptionError = validateRequired(description.value, "Description");
  if (descriptionError) errors.push(descriptionError);
  if (!priority.value) errors.push("Priority is required");
  if (!ticketType.value) errors.push("Type is required");
  if (!project.value) errors.push("Project is required");
  if (showOrgPicker.value && !organization.value) {
    errors.push("Organization is required");
  }
  if (!create.context?.can_create_ticket) {
    errors.push("You are not allowed to create tickets in this workspace");
  }

  for (const field of createCustomFields.value) {
    if (!field.mandatory) continue;
    const value = customValues.value[field.fieldname];
    if (field.fieldtype === "MultiSelect") {
      if (!Array.isArray(value) || value.length === 0) {
        errors.push(`${field.label} is required`);
      }
      continue;
    }
    const fieldError = validateRequired(value, field.label);
    if (fieldError) errors.push(fieldError);
  }

  for (const field of [...assigneeWatchersFields.value, ...createBuiltinFields.value]) {
    if (!field.mandatory) continue;
    if (field.fieldname === "assignee" && !assignee.value) {
      errors.push(`${field.label} is required`);
      continue;
    }
    if (field.fieldname === "watchers" && watchers.value.length === 0) {
      errors.push(`${field.label} is required`);
      continue;
    }
    const fieldError = validateRequired(
      builtinValues.value[field.fieldname],
      field.label
    );
    if (fieldError) errors.push(fieldError);
  }

  for (const field of create.templateDetail?.fields || []) {
    if (
      !field.required ||
      ["priority", "customer", "cc_organization", "cc_project", "status"].includes(
        field.fieldname
      )
    ) {
      continue;
    }
    const fieldError = validateRequired(
      templateFieldValues.value[field.fieldname],
      field.label || field.fieldname
    );
    if (fieldError) errors.push(fieldError);
  }

  return errors;
}

function htmlToPlainText(html: string) {
  if (!html) return "";
  if (typeof document === "undefined") {
    return html.replace(/<[^>]+>/g, " ").replace(/\s+/g, " ").trim();
  }
  const node = document.createElement("div");
  node.innerHTML = html;
  return (node.textContent || node.innerText || "").trim();
}

function applyTemplateDetail() {
  const detail = create.templateDetail;
  if (!detail) return;

  if (detail.description_template) {
    description.value = htmlToPlainText(detail.description_template);
  }

  const nextValues: Record<string, string | number | boolean> = {};
  for (const field of detail.fields || []) {
    if (field.fieldname === "priority" && !priority.value) {
      continue;
    }
    if (field.fieldname === "ticket_type" && ticketType.value) {
      continue;
    }
    if (
      ["priority", "ticket_type", "customer", "cc_organization", "cc_project"].includes(
        field.fieldname
      )
    ) {
      continue;
    }
    nextValues[field.fieldname] = "";
  }
  templateFieldValues.value = nextValues;
}

async function refreshFieldSchemas() {
  const org = activeOrg.value;
  await Promise.all([
    formFields.fetchSchema(org),
    builtinFields.fetchSchema(org, "create"),
  ]);
}

async function loadSelectedTemplate() {
  await create.loadTemplate(selectedTemplateId.value);
  applyTemplateDetail();
}

function onTemplateChange(templateId: string) {
  if (!templateId || templateId === DEFAULT_TEMPLATE) {
    router.push({ name: "ticket-create" });
    return;
  }
  router.push({ name: "ticket-create-template", params: { templateId } });
}

watch(selectedTemplateId, loadSelectedTemplate);
watch(organization, async () => {
  if (!filteredProjects.value.some((p) => p.value === project.value)) {
    project.value = filteredProjects.value[0]?.value || "";
  }
  await refreshFieldSchemas();
});
watch(project, async () => {
  assignee.value = null;
  watchers.value = [];
  await refreshFieldSchemas();
});

onMounted(async () => {
  await Promise.all([create.loadContext(), create.loadTemplates()]);
  if (create.orgItems.length) organization.value = create.orgItems[0].value;
  await refreshFieldSchemas();
  if (create.priorities.length) {
    priority.value =
      create.priorities.find((p) => p.name === "Medium")?.name ||
      create.priorities[0].name;
  }
  if (create.ticketTypes.length) ticketType.value = create.ticketTypes[0].name;
  if (filteredProjects.value.length) {
    project.value = filteredProjects.value[0].value;
  }
  await loadSelectedTemplate();
  formBaseline.value = captureFormSnapshot();
});

async function submit() {
  const errors = collectValidationErrors();
  validationErrors.value = errors;
  if (errors.length) {
    toast.error(errors[0]);
    return;
  }

  const org =
    organization.value ||
    filteredProjects.value.find((p) => p.value === project.value)?.org;
  const id = await create.createTicket({
    subject: subject.value,
    description: description.value,
    priority: priority.value,
    ticket_type: ticketType.value,
    cc_project: project.value,
    cc_organization: org,
    template: selectedTemplateId.value,
    template_fields: templateFieldValues.value,
    custom_field_values: customValues.value,
    builtin_field_values: builtinValues.value,
    assign_to_user: assignee.value,
    watchers: watchers.value,
    attachments: attachments.value,
  });
  if (!id) {
    if (create.error) toast.error(create.error);
    return;
  }
  toast.success(`Ticket #${id} created: ${subject.value.trim()}`);
  await navigateWithoutConfirm(() =>
    router.push({ name: "ticket-detail", params: { id } })
  );
}
</script>

<template>
  <div class="gitlab-issue-create">
    <v-btn
      variant="text"
      prepend-icon="mdi-chevron-left"
      class="gitlab-issue-create__back"
      @click="leaveCreatePage"
    >
      Issues
    </v-btn>

    <nav class="gitlab-issue-create__breadcrumb" aria-label="Breadcrumb">
      <span
        class="gitlab-issue-header__crumb-link"
        role="link"
        tabindex="0"
        @click="leaveCreatePage"
        @keyup.enter="leaveCreatePage"
      >
        Issues
      </span>
      <span aria-hidden="true"> › </span>
      <span>New issue</span>
    </nav>

    <v-alert
      v-if="!create.loading && !create.context?.can_create_ticket"
      type="warning"
      variant="tonal"
      class="mb-4"
      title="Cannot create tickets yet"
      text="You are not assigned to any project in this workspace. Enter a workspace where you have project membership, or contact your administrator."
    />

    <v-alert v-if="create.error" type="error" variant="tonal" :text="create.error" class="mb-4" />

    <template v-if="create.context?.can_create_ticket">
      <div class="gitlab-issue-create__layout">
        <section class="gitlab-issue-create__main">
          <h1 class="gitlab-issue-create__title">New issue</h1>

          <v-select
            :model-value="selectedTemplateId"
            :items="templateItems"
            item-title="title"
            item-value="value"
            label="Template"
            density="compact"
            variant="outlined"
            class="mb-4"
            :loading="create.templateLoading"
            hide-details
            @update:model-value="onTemplateChange"
          />

          <v-alert
            v-if="create.templateDetail?.about"
            type="info"
            variant="tonal"
            class="mb-4 template-about"
          >
            <div v-html="create.templateDetail.about" />
          </v-alert>

          <v-text-field
            v-model="subject"
            label="Title"
            density="comfortable"
            variant="outlined"
            maxlength="140"
            required
            class="mb-4 gitlab-issue-create__subject"
          />

          <TicketTemplateFields
            v-if="create.templateDetail?.fields?.length"
            :fields="create.templateDetail.fields"
            v-model="templateFieldValues"
          />

          <v-textarea
            v-model="description"
            label="Description"
            rows="8"
            variant="outlined"
            density="compact"
            required
            class="mb-4"
          />

          <CreateTicketAttachments v-model="attachments" />
        </section>

        <aside class="issue-sidebar">
          <IssueSidebarBlock title="Metadata">
            <v-select
              v-if="showOrgPicker"
              v-model="organization"
              :items="create.orgItems"
              item-title="title"
              item-value="value"
              label="Organization"
              density="compact"
              variant="outlined"
              hide-details
              class="mb-3"
              required
            />
            <v-select
              v-model="project"
              :items="filteredProjects"
              item-title="title"
              item-value="value"
              label="Project"
              density="compact"
              variant="outlined"
              hide-details
              class="mb-3"
              required
            />
            <v-select
              v-model="ticketType"
              :items="typeItems"
              item-title="title"
              item-value="value"
              label="Type"
              density="compact"
              variant="outlined"
              hide-details
              class="mb-3"
              required
            />
            <v-select
              v-model="priority"
              :items="priorityItems"
              item-title="title"
              item-value="value"
              label="Priority"
              density="compact"
              variant="outlined"
              hide-details
              required
            />
          </IssueSidebarBlock>

          <TicketCreateKbSuggestions :query="subject" />

          <IssueSidebarBlock v-if="createCustomFields.length" title="Custom fields">
            <v-row dense>
              <TicketCustomFieldsForm
                :fields="createCustomFields"
                v-model="customValues"
              />
            </v-row>
          </IssueSidebarBlock>

          <IssueSidebarBlock v-if="showAssigneeOnCreate || showWatchersOnCreate" title="People">
            <TicketBuiltinFieldsForm
              :fields="assigneeWatchersFields"
              v-model="builtinValues"
              :project="project"
              :organization="activeOrg"
              v-model:assignee="assignee"
              v-model:watchers="watchers"
            />
          </IssueSidebarBlock>

          <IssueSidebarBlock v-if="createBuiltinFields.length" title="Planning">
            <TicketBuiltinFieldsForm
              :fields="createBuiltinFields"
              v-model="builtinValues"
              :project="project"
              :organization="activeOrg"
              v-model:assignee="assignee"
              v-model:watchers="watchers"
            />
          </IssueSidebarBlock>
        </aside>
      </div>

      <footer class="gitlab-issue-create__actions">
        <v-alert
          v-if="validationErrors.length"
          type="error"
          variant="tonal"
          density="compact"
          class="mb-3"
        >
          <ul class="pl-4 mb-0">
            <li v-for="message in validationErrors" :key="message">{{ message }}</li>
          </ul>
        </v-alert>
        <v-btn variant="text" @click="leaveCreatePage">Cancel</v-btn>
        <v-spacer />
        <v-btn
          color="primary"
          :loading="create.saving"
          prepend-icon="mdi-plus"
          @click="submit"
        >
          Create issue
        </v-btn>
      </footer>
    </template>

    <DiscardConfirmDialog
      v-model="showDiscardConfirm"
      @confirm="confirmDiscard"
      @cancel="cancelDiscard"
    />
  </div>
</template>

<style scoped>
.template-about :deep(p) {
  margin-bottom: 0.5rem;
}

.template-about :deep(p:last-child) {
  margin-bottom: 0;
}
</style>
