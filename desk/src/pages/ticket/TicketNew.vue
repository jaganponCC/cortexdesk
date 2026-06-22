<template>
  <div class="flex flex-col overflow-y-auto">
    <LayoutHeader>
      <template #left-header>
        <Breadcrumbs :items="breadcrumbs" />
      </template>
      <template #right-header>
        <CustomActions
          v-if="template.data?._customActions"
          :actions="template.data?._customActions"
        />
      </template>
    </LayoutHeader>
    <!-- Container -->
    <div
      class="flex flex-col gap-5 py-6 h-full flex-1 self-center overflow-auto mx-auto w-full max-w-4xl px-5"
    >
      <!-- custom fields descriptions -->
      <div v-if="Boolean(template.data?.about)" class="">
        <div class="prose-f" v-html="sanitize(template.data.about)" />
      </div>
      <!-- custom fields (excluding priority — shown below) -->
      <div
        class="grid grid-cols-1 gap-4 sm:grid-cols-3"
        v-if="Boolean(visibleFields)"
      >
        <UniInput
          v-for="field in visibleFields"
          :key="field.fieldname"
          :field="field"
          :value="templateFields[field.fieldname]"
          @change="
            (e) => handleOnFieldChange(e, field.fieldname, field.fieldtype)
          "
        />
      </div>
      <!-- existing fields -->
      <div
        class="flex flex-col"
        :class="(subject.length >= 2 || description.length) && 'gap-5'"
      >
        <div class="flex flex-col gap-2">
          <span class="block text-sm text-ink-gray-6">
            {{ __("Subject") }}
            <span class="place-self-center text-red-500"> * </span>
          </span>
          <FormControl
            v-model="subject"
            data-testid="ticket-new-subject"
            type="text"
            :placeholder="__('A short description')"
            maxlength="140"
          />
        </div>
        <div
          v-if="!ticketContext.data?.can_create_ticket && !ticketContext.loading"
          class="rounded-lg border border-outline-gray-2 bg-surface-gray-1 p-4 text-sm text-ink-gray-7"
        >
          {{
            __(
              "You are not assigned to any project. Contact your administrator to be added to a project before creating tickets."
            )
          }}
        </div>
        <div v-else class="flex flex-col gap-4">
          <div
            v-if="showOrganizationPicker"
            class="flex flex-col gap-2"
          >
            <span class="block text-sm text-ink-gray-6">
              {{ __("Organization") }}
              <span class="place-self-center text-red-500"> * </span>
            </span>
            <SelectDropdown
              v-model="selectedOrganization"
              :options="organizationOptions"
              target-class="w-full max-w-md"
              placement="bottom-start"
            />
          </div>
          <div
            v-else-if="isCustomerPortal && parentOrganizationLabel"
            class="flex flex-col gap-2"
          >
            <span class="block text-sm text-ink-gray-6">
              {{ __("Organization") }}
            </span>
            <FormControl
              :modelValue="parentOrganizationLabel"
              type="text"
              disabled
              class="w-full max-w-md"
            />
          </div>
          <div class="flex flex-col gap-2">
            <span class="block text-sm text-ink-gray-6">
              {{ __("Project") }}
              <span class="place-self-center text-red-500"> * </span>
            </span>
            <SelectDropdown
              v-model="selectedProject"
              :options="projectOptions"
              target-class="w-full max-w-md"
              placement="bottom-start"
            />
          </div>
          <div class="flex flex-col gap-2">
            <span class="block text-sm text-ink-gray-6">
              {{ __("Priority") }}
              <span class="place-self-center text-red-500"> * </span>
            </span>
            <SelectDropdown
              v-model="priority"
              :options="priorityOptions"
              target-class="w-full max-w-xs"
              placement="bottom-start"
            />
          </div>
          <NewTicketAttachments v-model:attachments="attachments" />
          <div
            v-if="ticketContext.data?.can_create_ticket"
            class="flex flex-col gap-2"
          >
            <span class="block text-sm text-ink-gray-6">
              {{ __("Detailed explanation") }}
            </span>
            <TicketTextEditor
              ref="editor"
              v-model:attachments="attachments"
              v-model:content="description"
              :placeholder="__('Describe the issue or request')"
              expand
              :uploadFunction="(file: any) => uploadFunction(file)"
            >
              <template #bottom-right>
                <Button
                  data-testid="ticket-new-submit"
                  :label="__('Submit')"
                  theme="gray"
                  variant="solid"
                  :disabled="!canSubmit"
                  @click="() => ticket.submit()"
                />
              </template>
            </TicketTextEditor>
          </div>
        </div>
        <SearchArticles
          v-if="isCustomerPortal"
          :query="subject"
          class="shadow"
        />
      </div>
    </div>
  </div>
</template>

<script setup lang="ts">
import { LayoutHeader, UniInput } from "@/components";
import SelectDropdown from "@/components/SelectDropdown.vue";
import NewTicketAttachments from "@/components/ticket/NewTicketAttachments.vue";
import {
  handleLinkFieldUpdate,
  handleSelectFieldUpdate,
  parseField,
  setupCustomizations,
} from "@/composables/formCustomisation";
import { useAuthStore } from "@/stores/auth";
import { globalStore } from "@/stores/globalStore";
import { capture } from "@/telemetry";
import { __ } from "@/translation";
import { Field } from "@/types";
import { isContentEmpty, isCustomerPortal, uploadFunction } from "@/utils";
import {
  Breadcrumbs,
  Button,
  call,
  createListResource,
  createResource,
  FormControl,
  usePageMeta,
} from "frappe-ui";
import { useOnboarding } from "frappe-ui/frappe";
import sanitizeHtml from "sanitize-html";
import { computed, defineAsyncComponent, onMounted, reactive, ref, watch } from "vue";
import { useRoute, useRouter } from "vue-router";
import SearchArticles from "../../components/SearchArticles.vue";

const TicketTextEditor = defineAsyncComponent(
  () => import("./TicketTextEditor.vue")
);

interface P {
  templateId?: string;
}

const props = withDefaults(defineProps<P>(), {
  templateId: "",
});

const route = useRoute();
const router = useRouter();
const { $dialog } = globalStore();
const { updateOnboardingStep } = useOnboarding("helpdesk");
const { isManager, userId: userID } = useAuthStore();
const subject = ref("");
const description = ref("");
const priority = ref("");
const selectedProject = ref("");
const selectedOrganization = ref("");
const attachments = ref([]);

const ticketContext = createResource({
  url: "helpdesk.api.tenant.get_ticket_creation_context",
  auto: true,
  onSuccess(data: {
    projects: { name: string; project_name: string; cc_organization: string }[];
    can_create_ticket: boolean;
    parent_organization_label?: string;
    show_organization_picker?: boolean;
    organization_options?: { value: string; label: string }[];
  }) {
    if (!data?.can_create_ticket) return;
    if (data.show_organization_picker && data.organization_options?.length) {
      if (!selectedOrganization.value) {
        selectedOrganization.value = data.organization_options[0].value;
      }
    }
    if (selectedProject.value) return;
    const projects = filteredProjects.value;
    if (projects.length === 1) {
      selectedProject.value = projects[0].name;
    }
  },
});

const showOrganizationPicker = computed(
  () => !!ticketContext.data?.show_organization_picker
);

const organizationOptions = computed(
  () => ticketContext.data?.organization_options || []
);

const parentOrganizationLabel = computed(
  () => ticketContext.data?.parent_organization_label || ""
);

const filteredProjects = computed(() => {
  const projects = ticketContext.data?.projects || [];
  if (!showOrganizationPicker.value || !selectedOrganization.value) {
    return projects;
  }
  return projects.filter(
    (p: { cc_organization: string }) =>
      p.cc_organization === selectedOrganization.value
  );
});

const projectOptions = computed(() =>
  filteredProjects.value.map(
    (p: { name: string; project_name: string; cc_organization: string }) => ({
      label: showOrganizationPicker.value
        ? p.project_name
        : isCustomerPortal.value
          ? p.project_name
          : `${p.project_name} (${p.cc_organization})`,
      value: p.name,
    })
  )
);

watch(selectedOrganization, () => {
  const stillValid = filteredProjects.value.some(
    (p: { name: string }) => p.name === selectedProject.value
  );
  if (!stillValid) {
    selectedProject.value =
      filteredProjects.value.length === 1
        ? filteredProjects.value[0].name
        : "";
  }
});

const selectedProjectMeta = computed(() =>
  filteredProjects.value.find(
    (p: { name: string }) => p.name === selectedProject.value
  )
);

const resolvedOrganization = computed(() => {
  if (showOrganizationPicker.value) {
    return selectedOrganization.value || selectedProjectMeta.value?.cc_organization;
  }
  return selectedProjectMeta.value?.cc_organization;
});
const templateFields = reactive({});
const template = createResource({
  url: "helpdesk.helpdesk.doctype.hd_ticket_template.api.get_one",
  makeParams: () => ({
    name: props.templateId || "Default",
  }),
  auto: true,
  onSuccess: (data) => {
    description.value = data.description_template || "";
    oldFields = window.structuredClone(data.fields || []);
    setupCustomizations(template, {
      doc: templateFields,
      call,
      router,
      $dialog,
      applyFilters,
    });
    setupTemplateFields(data.fields);
  },
});

function setupTemplateFields(fields) {
  const reserved = new Set(["priority", "customer", "cc_organization", "cc_project"]);
  fields.forEach((field: Field) => {
    if (!reserved.has(field.fieldname)) {
      templateFields[field.fieldname] = "";
    }
  });
}

const PRIORITY_ORDER = ["Low", "Medium", "High", "Urgent"];

const ticketPriorityResource = createListResource({
  doctype: "HD Ticket Priority",
  fields: ["name", "description", "integer_value"],
  orderBy: "integer_value desc",
  auto: true,
  cache: "ticketPriorities",
  onSuccess(data: { name: string }[]) {
    if (priority.value || !data?.length) return;
    const medium = data.find((p) => p.name === "Medium");
    priority.value = medium?.name || data[0].name;
  },
});

function sortPriorities<T extends { name: string }>(items: T[]): T[] {
  return [...items].sort((a, b) => {
    const ai = PRIORITY_ORDER.indexOf(a.name);
    const bi = PRIORITY_ORDER.indexOf(b.name);
    if (ai === -1 && bi === -1) return a.name.localeCompare(b.name);
    if (ai === -1) return 1;
    if (bi === -1) return -1;
    return ai - bi;
  });
}

const priorityOptions = computed(() =>
  sortPriorities(ticketPriorityResource.data || []).map(
    (p: { name: string }) => ({
      label: p.name,
      value: p.name,
    })
  )
);

const canSubmit = computed(() => {
  if (
    ticket.loading ||
    !ticketContext.data?.can_create_ticket ||
    !subject.value?.trim() ||
    !priority.value ||
    !selectedProject.value ||
    (showOrganizationPicker.value && !selectedOrganization.value)
  ) {
    return false;
  }
  const hasText = description.value && !isContentEmpty(description.value);
  const hasFiles = attachments.value.length > 0;
  return Boolean(hasText || hasFiles);
});

let oldFields = [];

function applyFilters(fieldname: string, filters: any = null) {
  const f: Field = template.data.fields.find((f) => f.fieldname === fieldname);
  if (!f) return;
  if (f.fieldtype === "Select") {
    handleSelectFieldUpdate(f, fieldname, filters, templateFields, oldFields);
  } else if (f.fieldtype === "Link") {
    handleLinkFieldUpdate(f, fieldname, filters, templateFields, oldFields);
  }
}

const customOnChange = computed(() => template.data?._customOnChange);

const visibleFields = computed(() => {
  let _fields = template.data?.fields?.filter(
    (f) =>
      !["priority", "customer", "cc_organization", "cc_project"].includes(
        f.fieldname
      ) &&
      (!isCustomerPortal.value || !f.hide_from_customer)
  );
  if (!_fields) return [];
  return _fields.map((field) => parseField(field, templateFields));
});

function handleOnFieldChange(e: any, fieldname: string, fieldtype: string) {
  templateFields[fieldname] = e.value;
  const fieldDependentFns = customOnChange.value?.[fieldname];
  if (fieldDependentFns) {
    fieldDependentFns.forEach((fn: Function) => {
      fn(e.value, fieldtype);
    });
  }
}

const ticket = createResource({
  url: "helpdesk.helpdesk.doctype.hd_ticket.api.new",
  debounce: 300,
  makeParams: () => ({
    doc: {
      template: props.templateId,
      ...templateFields,
      description: description.value,
      subject: subject.value,
      priority: priority.value,
      cc_project: selectedProject.value,
      cc_organization: resolvedOrganization.value,
    },
    attachments: attachments.value,
  }),
  validate: (params) => {
    if (!params.doc.subject?.trim()) {
      return __("Subject is required");
    }
    if (!params.doc.priority) {
      return __("Priority is required");
    }
    if (!params.doc.cc_project) {
      return __("Project is required");
    }
    const hasText = params.doc.description?.trim();
    const hasFiles = params.attachments?.length;
    if (!hasText && !hasFiles) {
      return __("Description or at least one attachment is required");
    }
    const fields = visibleFields.value?.filter((f) => f.required) || [];
    for (const field of fields) {
      if (!params.doc[field.fieldname]) {
        return `${field.label || field.fieldname} is required`;
      }
    }
  },
  onSuccess: (data) => {
    router.push({
      name: isCustomerPortal.value ? "TicketCustomer" : "TicketAgent",
      params: {
        ticketId: data.name,
      },
    });
    if (isManager) {
      updateOnboardingStep("create_first_ticket", true, false, () =>
        localStorage.setItem("firstTicket", data.name)
      );
    }
  },
});

function sanitize(html: string) {
  return sanitizeHtml(html, {
    allowedTags: sanitizeHtml.defaults.allowedTags.concat(["img"]),
  });
}

const breadcrumbs = computed(() => {
  const items = [
    {
      label: __("Tickets"),
      route: {
        name: isCustomerPortal.value ? "TicketsCustomer" : "TicketsAgent",
      },
    },
    {
      label: __("New Ticket"),
      route: {
        name: "TicketNew",
      },
    },
  ];
  return items;
});

usePageMeta(() => ({
  title: __("New Ticket"),
}));

onMounted(() => {
  capture("new_ticket_page", {
    data: {
      user: userID,
    },
  });
});
</script>
