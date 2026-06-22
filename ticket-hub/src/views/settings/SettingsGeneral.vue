<script setup lang="ts">
import { onMounted, ref } from "vue";
import {
  frappeCall,
  frappeGetDoc,
  frappeGetList,
  frappeSetValues,
  frappeUploadFile,
} from "@/api/frappe";
import { useToastStore } from "@/stores/toast";

const toast = useToastStore();
const brandLogo = ref("");
const favicon = ref("");
const defaultPriority = ref("");
const defaultTicketStatus = ref("");
const ticketReopenStatus = ref("");
const defaultTicketType = ref("");
const isFeedbackMandatory = ref(false);
const enableCommentReactions = ref(false);
const restrictTicketsByAgentGroup = ref(false);
const doNotRestrictWithoutTeam = ref(false);
const assignWithinTeam = ref(false);
const disableSavedRepliesGlobalScope = ref(false);
const preferKnowledgeBase = ref(false);
const skipEmailWorkflow = ref(false);
const instantlySendEmail = ref(false);
const allowAnyoneToCreateTickets = ref(false);
const autoUpdateStatus = ref(false);
const updateStatusTo = ref("");
const autoCloseTickets = ref(false);
const autoCloseStatus = ref("");
const autoCloseAfterDays = ref(30);
const enableOutsideHoursBanner = ref(false);
const outsideWorkingHoursMessage = ref("");
const disableSignup = ref(false);

const priorityOptions = ref<string[]>([]);
const statusOptions = ref<string[]>([]);
const ticketTypeOptions = ref<string[]>([]);
const loading = ref(true);
const saving = ref(false);
const uploadingLogo = ref(false);
const uploadingFavicon = ref(false);
const message = ref("");
const error = ref<string | null>(null);

onMounted(async () => {
  loading.value = true;
  try {
    const [settings, website, priorities, statuses, ticketTypes] = await Promise.all([
      frappeGetDoc<Record<string, unknown>>("HD Settings", "HD Settings"),
      frappeGetDoc<{ disable_signup?: number }>("Website Settings", "Website Settings").catch(
        () => ({ disable_signup: 0 })
      ),
      frappeCall<{ name: string }[]>(
        "helpdesk.api.ticket_metadata.get_scoped_ticket_priorities"
      ).catch(() =>
        frappeGetList<{ name: string }>("HD Ticket Priority", {
          fields: ["name"],
          filters: { disabled: 0 },
          order_by: "integer_value desc",
        })
      ),
      frappeCall<{ name: string }[]>(
        "helpdesk.api.ticket_metadata.get_scoped_ticket_statuses"
      ).catch(() =>
        frappeGetList<{ name: string }>("HD Ticket Status", {
          fields: ["name"],
          filters: { enabled: 1 },
          order_by: "`order` asc, name asc",
        })
      ),
      frappeGetList<{ name: string }>("HD Ticket Type", {
        fields: ["name"],
        limit: 50,
        order_by: "name asc",
      }),
    ]);

    brandName.value = String(settings.brand_name || "");
    brandLogo.value = String(settings.brand_logo || "");
    favicon.value = String(settings.favicon || "");
    defaultPriority.value = String(settings.default_priority || "");
    defaultTicketStatus.value = String(settings.default_ticket_status || "");
    ticketReopenStatus.value = String(settings.ticket_reopen_status || "");
    defaultTicketType.value = String(settings.default_ticket_type || "");
    isFeedbackMandatory.value = !!settings.is_feedback_mandatory;
    enableCommentReactions.value = !!settings.enable_comment_reactions;
    restrictTicketsByAgentGroup.value = !!settings.restrict_tickets_by_agent_group;
    doNotRestrictWithoutTeam.value = !!settings.do_not_restrict_tickets_without_an_agent_group;
    assignWithinTeam.value = !!settings.assign_within_team;
    disableSavedRepliesGlobalScope.value = !!settings.disable_saved_replies_global_scope;
    preferKnowledgeBase.value = !!settings.prefer_knowledge_base;
    skipEmailWorkflow.value = !!settings.skip_email_workflow;
    instantlySendEmail.value = !!settings.instantly_send_email;
    allowAnyoneToCreateTickets.value = !!settings.allow_anyone_to_create_tickets;
    autoUpdateStatus.value = !!settings.auto_update_status;
    updateStatusTo.value = String(settings.update_status_to || "");
    autoCloseTickets.value = !!settings.auto_close_tickets;
    autoCloseStatus.value = String(settings.auto_close_status || "");
    autoCloseAfterDays.value = Number(settings.auto_close_after_days || 30);
    enableOutsideHoursBanner.value = !!settings.enable_outside_hours_banner;
    outsideWorkingHoursMessage.value = String(settings.outside_working_hours_message || "");
    disableSignup.value = !!website.disable_signup;

    priorityOptions.value = priorities.map((p) => p.name);
    statusOptions.value = statuses.map((s) => s.name);
    ticketTypeOptions.value = ticketTypes.map((t) => t.name);
  } catch (e) {
    error.value = e instanceof Error ? e.message : "Failed to load settings";
  } finally {
    loading.value = false;
  }
});

async function uploadImage(
  file: File,
  fieldname: "brand_logo" | "favicon",
  onDone: (url: string) => void
) {
  const flag = fieldname === "brand_logo" ? uploadingLogo : uploadingFavicon;
  flag.value = true;
  error.value = null;
  try {
    const uploaded = await frappeUploadFile(file, {
      doctype: "HD Settings",
      docname: "HD Settings",
      folder: "Home/Helpdesk",
    });
    await frappeSetValues("HD Settings", "HD Settings", { [fieldname]: uploaded.file_url });
    onDone(uploaded.file_url);
    message.value = "Image updated";
  } catch (e) {
    error.value = e instanceof Error ? e.message : "Upload failed";
  } finally {
    flag.value = false;
  }
}

async function removeImage(fieldname: "brand_logo" | "favicon", onDone: () => void) {
  await frappeSetValues("HD Settings", "HD Settings", { [fieldname]: "" });
  onDone();
  message.value = "Image removed";
}

async function save() {
  saving.value = true;
  message.value = "";
  error.value = null;
  try {
    await Promise.all([
      frappeSetValues("HD Settings", "HD Settings", {
        brand_name: brandName.value,
        default_priority: defaultPriority.value,
        default_ticket_status: defaultTicketStatus.value,
        ticket_reopen_status: ticketReopenStatus.value,
        default_ticket_type: defaultTicketType.value || null,
        is_feedback_mandatory: isFeedbackMandatory.value ? 1 : 0,
        enable_comment_reactions: enableCommentReactions.value ? 1 : 0,
        restrict_tickets_by_agent_group: restrictTicketsByAgentGroup.value ? 1 : 0,
        do_not_restrict_tickets_without_an_agent_group: doNotRestrictWithoutTeam.value ? 1 : 0,
        assign_within_team: assignWithinTeam.value ? 1 : 0,
        disable_saved_replies_global_scope: disableSavedRepliesGlobalScope.value ? 1 : 0,
        prefer_knowledge_base: preferKnowledgeBase.value ? 1 : 0,
        skip_email_workflow: skipEmailWorkflow.value ? 1 : 0,
        instantly_send_email: instantlySendEmail.value ? 1 : 0,
        allow_anyone_to_create_tickets: allowAnyoneToCreateTickets.value ? 1 : 0,
        auto_update_status: autoUpdateStatus.value ? 1 : 0,
        update_status_to: updateStatusTo.value || null,
        auto_close_tickets: autoCloseTickets.value ? 1 : 0,
        auto_close_status: autoCloseStatus.value || null,
        auto_close_after_days: autoCloseAfterDays.value,
        enable_outside_hours_banner: enableOutsideHoursBanner.value ? 1 : 0,
        outside_working_hours_message: outsideWorkingHoursMessage.value,
      }),
      frappeSetValues("Website Settings", "Website Settings", {
        disable_signup: disableSignup.value ? 1 : 0,
      }),
    ]);
    message.value = "Settings saved.";
    toast.success("General settings saved");
  } catch (e) {
    error.value = e instanceof Error ? e.message : "Save failed";
    toast.error(error.value);
  } finally {
    saving.value = false;
  }
}

function onLogoPick(event: Event) {
  const file = (event.target as HTMLInputElement).files?.[0];
  if (file) void uploadImage(file, "brand_logo", (url) => (brandLogo.value = url));
}

function onFaviconPick(event: Event) {
  const file = (event.target as HTMLInputElement).files?.[0];
  if (file) void uploadImage(file, "favicon", (url) => (favicon.value = url));
}
</script>

<template>
  <v-card variant="outlined">
    <v-card-title class="text-subtitle-1 font-weight-bold">General</v-card-title>
    <v-card-text>
      <v-skeleton-loader v-if="loading" type="article" />
      <v-expansion-panels v-else multiple variant="accordion">
        <v-expansion-panel title="Branding">
          <v-expansion-panel-text>
            <v-text-field
              v-model="brandName"
              label="Brand name"
              density="compact"
              maxlength="30"
              class="mb-2"
              data-testid="general-brand-name"
            />
            <div class="d-flex align-center ga-4 mb-2 flex-wrap">
              <v-avatar v-if="brandLogo" size="48" rounded="0">
                <v-img :src="brandLogo" alt="Brand logo" />
              </v-avatar>
              <label class="v-btn v-btn--density-default v-theme--light v-btn--variant-tonal">
                <span class="v-btn__content">Upload logo</span>
                <input type="file" accept="image/*" hidden @change="onLogoPick" />
              </label>
              <v-btn
                v-if="brandLogo"
                size="small"
                variant="text"
                @click="removeImage('brand_logo', () => (brandLogo = ''))"
              >
                Remove logo
              </v-btn>
              <v-progress-circular v-if="uploadingLogo" indeterminate size="20" />
            </div>
            <div class="d-flex align-center ga-4 flex-wrap">
              <v-avatar v-if="favicon" size="32" rounded="0">
                <v-img :src="favicon" alt="Favicon" />
              </v-avatar>
              <label class="v-btn v-btn--density-default v-theme--light v-btn--variant-tonal">
                <span class="v-btn__content">Upload favicon</span>
                <input type="file" accept="image/*" hidden @change="onFaviconPick" />
              </label>
              <v-btn
                v-if="favicon"
                size="small"
                variant="text"
                @click="removeImage('favicon', () => (favicon = ''))"
              >
                Remove favicon
              </v-btn>
              <v-progress-circular v-if="uploadingFavicon" indeterminate size="20" />
            </div>
          </v-expansion-panel-text>
        </v-expansion-panel>

        <v-expansion-panel title="Ticket defaults">
          <v-expansion-panel-text>
            <v-select
              v-model="defaultPriority"
              :items="priorityOptions"
              label="Default priority"
              density="compact"
              class="mb-2"
            />
            <v-select
              v-model="defaultTicketStatus"
              :items="statusOptions"
              label="Default ticket status"
              density="compact"
              class="mb-2"
            />
            <v-select
              v-model="ticketReopenStatus"
              :items="statusOptions"
              label="Ticket reopen status"
              density="compact"
              class="mb-2"
            />
            <v-select
              v-model="defaultTicketType"
              :items="ticketTypeOptions"
              label="Default ticket type"
              density="compact"
              clearable
            />
          </v-expansion-panel-text>
        </v-expansion-panel>

        <v-expansion-panel title="Ticket behaviour">
          <v-expansion-panel-text>
            <v-switch v-model="isFeedbackMandatory" label="Feedback mandatory on resolve" color="primary" />
            <v-switch v-model="enableCommentReactions" label="Enable comment reactions" color="primary" />
            <v-switch v-model="allowAnyoneToCreateTickets" label="Allow anyone to create tickets" color="primary" />
            <v-switch v-model="restrictTicketsByAgentGroup" label="Restrict tickets by team" color="primary" />
            <template v-if="restrictTicketsByAgentGroup">
              <v-switch
                v-model="doNotRestrictWithoutTeam"
                label="Do not restrict tickets without a team"
                color="primary"
              />
              <v-switch
                v-model="assignWithinTeam"
                label="Restrict admin assignment to selected team"
                color="primary"
              />
              <v-switch
                v-model="disableSavedRepliesGlobalScope"
                label="Disable global saved replies"
                color="primary"
              />
            </template>
            <v-switch v-model="autoUpdateStatus" label="Auto update status on agent reply" color="primary" />
            <v-select
              v-if="autoUpdateStatus"
              v-model="updateStatusTo"
              :items="statusOptions"
              label="Update status to"
              density="compact"
              class="mb-2"
            />
            <v-switch v-model="autoCloseTickets" label="Auto-close stale tickets" color="primary" />
            <div v-if="autoCloseTickets" class="d-flex ga-2 flex-wrap">
              <v-select
                v-model="autoCloseStatus"
                :items="statusOptions"
                label="Auto-close status"
                density="compact"
                class="flex-grow-1"
              />
              <v-text-field
                v-model.number="autoCloseAfterDays"
                label="After days"
                type="number"
                min="1"
                density="compact"
                class="flex-grow-1"
              />
            </div>
          </v-expansion-panel-text>
        </v-expansion-panel>

        <v-expansion-panel title="Workflow & knowledge base">
          <v-expansion-panel-text>
            <v-switch v-model="preferKnowledgeBase" label="Prefer knowledge base" color="primary" />
            <v-switch v-model="skipEmailWorkflow" label="Skip email workflow" color="primary" />
            <v-switch v-model="instantlySendEmail" label="Instantly send email" color="primary" />
          </v-expansion-panel-text>
        </v-expansion-panel>

        <v-expansion-panel title="Outside hours banner">
          <v-expansion-panel-text>
            <v-switch
              v-model="enableOutsideHoursBanner"
              label="Enable outside hours banner"
              color="primary"
            />
            <v-textarea
              v-model="outsideWorkingHoursMessage"
              label="Banner message"
              rows="3"
              variant="outlined"
              :disabled="!enableOutsideHoursBanner"
            />
          </v-expansion-panel-text>
        </v-expansion-panel>

        <v-expansion-panel title="User signup">
          <v-expansion-panel-text>
            <v-switch
              v-model="disableSignup"
              label="Disable signup (manual registration only)"
              color="primary"
              data-testid="general-disable-signup"
            />
          </v-expansion-panel-text>
        </v-expansion-panel>
      </v-expansion-panels>

      <v-alert v-if="message" type="success" variant="tonal" :text="message" class="mt-3" />
      <v-alert v-if="error" type="error" variant="tonal" :text="error" class="mt-3" />
    </v-card-text>
    <v-card-actions>
      <v-btn color="primary" :loading="saving" :disabled="loading" data-testid="general-save" @click="save">
        Save
      </v-btn>
    </v-card-actions>
  </v-card>
</template>
