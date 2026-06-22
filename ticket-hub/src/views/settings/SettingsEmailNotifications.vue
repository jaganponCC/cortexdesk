<script setup lang="ts">
import { onMounted, ref } from "vue";
import { frappeGet, frappePut } from "@/api/frappe";
import { useTicketStatusesStore } from "@/stores/ticketStatuses";
import { emailNotificationLabel } from "@/utils/terminology";

const NOTIFICATIONS = [
  { key: "share_feedback", update: "update_share_feedback", hasStatus: true },
  { key: "acknowledgement", update: "update_acknowledgement" },
  { key: "reply_to_agents", update: "update_reply_to_agents" },
  { key: "reply_via_agent", update: "update_reply_via_agent" },
  { key: "new_ticket_to_agent", update: "update_new_ticket_to_agent" },
  { key: "assignment_to_agent", update: "update_assignment_to_agent" },
  { key: "ticket_update", update: "update_ticket_update" },
] as const;

interface TicketStatusOption {
  label: string;
  value: string;
}

interface Section {
  key: string;
  update: string;
  label: string;
  enabled: boolean;
  content: string;
  defaultContent: string;
  hasStatus?: boolean;
  ticketStatus: TicketStatusOption | null;
}

const sections = ref<Section[]>([]);
const loading = ref(true);
const savingKey = ref<string | null>(null);
const message = ref("");
const error = ref<string | null>(null);
const statuses = useTicketStatusesStore();
const statusOptions = ref<TicketStatusOption[]>([]);

onMounted(async () => {
  loading.value = true;
  error.value = null;
  try {
    await statuses.fetch();
    statusOptions.value = statuses.rows
      .filter((s) => s.category === "Resolved" && s.enabled !== 0)
      .map((s) => ({
        label: s.label_agent || s.name,
        value: s.label_agent || s.name,
      }));

    const loaded = await Promise.all(
      NOTIFICATIONS.map(async (n) => {
        const data = await frappeGet<{
          enabled?: boolean;
          content?: string;
          default_content?: string;
          ticket_status?: TicketStatusOption;
        }>("helpdesk.api.settings.email_notifications.get_data", {
          notification: n.key,
        });
        return {
          ...n,
          label: emailNotificationLabel(n.key),
          enabled: !!data.enabled,
          content: data.content || "",
          defaultContent: data.default_content || "",
          ticketStatus: data.ticket_status || statusOptions.value[0] || null,
        };
      })
    );
    sections.value = loaded;
  } catch (e) {
    error.value = e instanceof Error ? e.message : "Failed to load email notifications";
  } finally {
    loading.value = false;
  }
});

async function save(section: Section) {
  savingKey.value = section.key;
  message.value = "";
  error.value = null;
  try {
    const payload: Record<string, unknown> = {
      enabled: section.enabled,
      content: section.content,
    };
    if (section.hasStatus) {
      if (!section.ticketStatus?.value) {
        error.value = "Select a ticket status for share feedback";
        return;
      }
      payload.ticket_status = section.ticketStatus;
    }
    await frappePut(
      `helpdesk.api.settings.email_notifications.${section.update}`,
      payload
    );
    message.value = `${section.label} saved`;
  } catch (e) {
    error.value = e instanceof Error ? e.message : "Failed to save";
  } finally {
    savingKey.value = null;
  }
}

function resetToDefault(section: Section) {
  section.content = section.defaultContent;
}
</script>

<template>
  <v-card variant="outlined">
    <v-card-title class="text-subtitle-1 font-weight-bold">Email notifications</v-card-title>
    <v-card-text class="text-body-2 text-medium-emphasis">
      Configure automated emails sent to customers and agents. Uses the same templates as Helpdesk.
    </v-card-text>
    <v-alert v-if="error" type="error" variant="tonal" class="mx-4 mb-2">{{ error }}</v-alert>
    <v-alert v-if="message" type="success" variant="tonal" class="mx-4 mb-2">{{ message }}</v-alert>
    <v-skeleton-loader v-if="loading" type="article" />
    <v-expansion-panels v-else>
      <v-expansion-panel v-for="section in sections" :key="section.key" :title="section.label">
        <v-expansion-panel-text>
          <v-switch v-model="section.enabled" label="Enabled" color="primary" class="mb-2" />
          <v-select
            v-if="section.hasStatus"
            v-model="section.ticketStatus"
            :items="statusOptions"
            item-title="label"
            item-value="value"
            return-object
            label="On ticket status"
            density="compact"
            class="mb-2"
          />
          <v-textarea
            v-model="section.content"
            label="Email content (Jinja template)"
            rows="8"
            variant="outlined"
            class="mb-2"
          />
          <div class="d-flex ga-2 flex-wrap">
            <v-btn
              color="primary"
              size="small"
              :loading="savingKey === section.key"
              :data-testid="`email-notification-save-${section.key}`"
              @click="save(section)"
            >
              Save section
            </v-btn>
            <v-btn
              variant="tonal"
              size="small"
              :disabled="!section.defaultContent"
              @click="resetToDefault(section)"
            >
              Reset to default
            </v-btn>
          </div>
        </v-expansion-panel-text>
      </v-expansion-panel>
    </v-expansion-panels>
  </v-card>
</template>
