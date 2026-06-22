import { defineStore } from "pinia";
import { computed, ref } from "vue";
import { frappeCall } from "@/api/frappe";
import {
  useTicketFormFieldsStore,
  type CustomFieldValues,
} from "@/stores/ticketFormFields";
import {
  useTicketBuiltinFieldsStore,
  type BuiltinFieldValues,
} from "@/stores/ticketBuiltinFields";

export interface CreationProject {
  name: string;
  project_name: string;
  cc_organization: string;
}

export interface CreationContext {
  projects: CreationProject[];
  can_create_ticket: boolean;
  show_organization_picker?: boolean;
  organization_options?: { value: string; label: string }[];
  form_scripts?: string[];
}

export interface TicketTemplateListItem {
  name: string;
  template_name: string;
  modified?: string;
}

export interface TicketTemplateField {
  fieldname: string;
  label: string;
  fieldtype: string;
  options?: string;
  required?: number | boolean;
  placeholder?: string;
}

export interface TicketTemplateDetail {
  name?: string;
  template_name?: string;
  about?: string;
  description_template?: string;
  fields: TicketTemplateField[];
}

export const useTicketCreateStore = defineStore("ticketCreate", () => {
  const context = ref<CreationContext | null>(null);
  const priorities = ref<{ name: string }[]>([]);
  const ticketTypes = ref<{ name: string }[]>([]);
  const templates = ref<TicketTemplateListItem[]>([]);
  const templateDetail = ref<TicketTemplateDetail | null>(null);
  const loading = ref(false);
  const templateLoading = ref(false);
  const saving = ref(false);
  const error = ref<string | null>(null);

  const projectItems = computed(() =>
    (context.value?.projects || []).map((p) => ({
      title: p.project_name,
      value: p.name,
      org: p.cc_organization,
    }))
  );

  const orgItems = computed(() =>
    (context.value?.organization_options || []).map((o) => ({
      title: o.label,
      value: o.value,
    }))
  );

  async function loadTemplates() {
    try {
      templates.value = await frappeCall<TicketTemplateListItem[]>(
        "helpdesk.helpdesk.doctype.hd_ticket_template.api.list_templates"
      );
    } catch {
      templates.value = [];
    }
  }

  async function loadTemplate(name: string) {
    if (!name) {
      templateDetail.value = null;
      return null;
    }
    templateLoading.value = true;
    try {
      const detail = await frappeCall<TicketTemplateDetail>(
        "helpdesk.helpdesk.doctype.hd_ticket_template.api.get_one",
        { name }
      );
      templateDetail.value = detail;
      return detail;
    } catch (e) {
      error.value = e instanceof Error ? e.message : "Failed to load template";
      templateDetail.value = null;
      return null;
    } finally {
      templateLoading.value = false;
    }
  }

  async function loadContext() {
    loading.value = true;
    error.value = null;
    try {
      const [ctx, pri, types] = await Promise.all([
        frappeCall<CreationContext>("helpdesk.api.tenant.get_ticket_creation_context"),
        frappeCall<{ name: string }[]>(
          "helpdesk.api.ticket_metadata.get_scoped_ticket_priorities"
        ),
        frappeCall<{ name: string }[]>("helpdesk.api.ticket_metadata.get_scoped_ticket_types"),
      ]);
      context.value = ctx;
      priorities.value = pri;
      ticketTypes.value = types;
      const defaultOrg =
        ctx.organization_options?.[0]?.value ||
        ctx.projects?.[0]?.cc_organization;
      await useTicketFormFieldsStore().fetchSchema(defaultOrg);
    } catch (e) {
      error.value = e instanceof Error ? e.message : "Failed to load form";
      context.value = null;
    } finally {
      loading.value = false;
    }
  }

  async function createTicket(input: {
    subject: string;
    description: string;
    priority: string;
    ticket_type?: string;
    cc_project: string;
    cc_organization?: string;
    template?: string;
    template_fields?: Record<string, string | number | boolean>;
    custom_field_values?: CustomFieldValues;
    builtin_field_values?: BuiltinFieldValues;
    assign_to_user?: string | null;
    watchers?: string[];
    attachments?: { name: string; file_name?: string; file_url?: string }[];
  }) {
    saving.value = true;
    error.value = null;
    try {
      const doc: Record<string, unknown> = {
        subject: input.subject.trim(),
        description: input.description.trim(),
        priority: input.priority,
        ticket_type: input.ticket_type,
        cc_project: input.cc_project,
        cc_organization: input.cc_organization,
        cc_custom_field_values: useTicketFormFieldsStore().serializeValues(
          input.custom_field_values || {}
        ),
      };
      for (const [key, value] of Object.entries(input.builtin_field_values || {})) {
        if (value !== "" && value !== null && value !== undefined) {
          doc[key] = value;
        }
      }
      if (input.template) {
        doc.template = input.template;
      }
      if (input.template_fields) {
        for (const [key, value] of Object.entries(input.template_fields)) {
          if (value !== "" && value !== null && value !== undefined) {
            doc[key] = value;
          }
        }
      }
      const result = await frappeCall<{ name: string }>(
        "helpdesk.helpdesk.doctype.hd_ticket.api.new",
        {
          doc,
          attachments: input.attachments || [],
          assign_to_user: input.assign_to_user || undefined,
          watchers: input.watchers?.length ? input.watchers : undefined,
        }
      );
      return result.name;
    } catch (e) {
      error.value = e instanceof Error ? e.message : "Failed to create ticket";
      return null;
    } finally {
      saving.value = false;
    }
  }

  return {
    context,
    priorities,
    ticketTypes,
    templates,
    templateDetail,
    loading,
    templateLoading,
    saving,
    error,
    projectItems,
    orgItems,
    loadContext,
    loadTemplates,
    loadTemplate,
    createTicket,
  };
});
