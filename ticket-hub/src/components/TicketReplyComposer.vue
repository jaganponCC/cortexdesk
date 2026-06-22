<script setup lang="ts">
import { onMounted, ref, watch } from "vue";
import TicketRichTextEditor, {
  type MentionAgent,
} from "@/components/TicketRichTextEditor.vue";
import { frappeCall, frappeGetList, frappeUploadFile } from "@/api/frappe";

const props = defineProps<{ saving?: boolean; ticketId?: string }>();
const emit = defineEmits<{
  reply: [payload: { message: string; attachments: { file_url: string; file_name: string }[] }];
  comment: [payload: { content: string; attachments: { file_url: string; file_name: string }[] }];
}>();

const mode = ref<"reply" | "comment">("reply");
const replyBody = ref("");
const noteBody = ref("");
const broadcasts = ref<{ title: string; name: string }[]>([]);
const selectedBroadcast = ref("");
const commentEditor = ref<InstanceType<typeof TicketRichTextEditor> | null>(null);
const noteEditor = ref<InstanceType<typeof TicketRichTextEditor> | null>(null);
const mentionAgents = ref<MentionAgent[]>([]);

async function loadMentionAgents() {
  if (!props.ticketId) return;
  try {
    const agents = await frappeCall<{ name: string; agent_name?: string }[]>(
      "helpdesk.api.tenant.get_assignable_agents",
      { ticket_id: props.ticketId }
    );
    mentionAgents.value = (agents || []).map((agent) => ({
      id: agent.name,
      label: agent.agent_name || agent.name,
    }));
  } catch {
    mentionAgents.value = [];
  }
}

onMounted(async () => {
  broadcasts.value = await frappeGetList("HD Saved Reply", {
    fields: ["name", "title"],
    limit: 100,
  });
  await loadMentionAgents();
});

watch(
  () => props.ticketId,
  () => {
    void loadMentionAgents();
  }
);

function isEmptyHtml(html: string) {
  const stripped = html.replace(/<[^>]+>/g, "").trim();
  return !stripped;
}

async function applyBroadcast() {
  if (!selectedBroadcast.value || !props.ticketId) return;
  const rendered = await frappeCall<string>(
    "helpdesk.api.saved_replies.get_rendered_saved_reply",
    { ticket_id: props.ticketId, saved_reply_id: selectedBroadcast.value }
  );
  replyBody.value = rendered;
}

async function collectAttachments(editor: InstanceType<typeof TicketRichTextEditor> | null) {
  const files = editor?.getFiles() || [];
  const uploaded: { file_url: string; file_name: string }[] = [];
  for (const file of files) {
    const result = await frappeUploadFile(file, {
      doctype: "HD Ticket",
      docname: props.ticketId,
      private: true,
    });
    uploaded.push({
      name: result.name,
      file_url: result.file_url,
      file_name: result.file_name || file.name,
    });
  }
  editor?.clearFiles();
  return uploaded;
}

async function submit() {
  const editor = mode.value === "reply" ? commentEditor.value : noteEditor.value;
  const html = mode.value === "reply" ? replyBody.value : noteBody.value;
  if (isEmptyHtml(html)) return;

  const attachments = await collectAttachments(editor);

  if (mode.value === "reply") {
    emit("reply", { message: html, attachments });
    replyBody.value = "";
  } else {
    emit("comment", { content: html, attachments });
    noteBody.value = "";
  }
}
</script>

<template>
  <v-card variant="outlined" class="mt-3">
    <v-card-title class="d-flex align-center gap-2 py-2">
      <v-btn-toggle v-model="mode" mandatory density="compact" color="primary" aria-label="Message type">
        <v-btn value="reply" size="small">Comments</v-btn>
        <v-btn value="comment" size="small">Internal notes</v-btn>
      </v-btn-toggle>
    </v-card-title>
    <v-divider />
    <v-card-text>
      <v-select
        v-if="mode === 'reply' && broadcasts.length"
        v-model="selectedBroadcast"
        :items="broadcasts"
        item-title="title"
        item-value="name"
        label="Insert broadcast"
        density="compact"
        clearable
        class="mb-2"
        @update:model-value="(v) => v && applyBroadcast()"
      />

      <TicketRichTextEditor
        v-if="mode === 'reply'"
        ref="commentEditor"
        v-model="replyBody"
        label="Comments"
        placeholder="Write a comment to the customer…"
        min-height="140px"
        :disabled="saving"
      />
      <TicketRichTextEditor
        v-else
        ref="noteEditor"
        v-model="noteBody"
        label="Internal notes"
        placeholder="Add an internal note for admins… Use @ to mention an agent."
        min-height="140px"
        :disabled="saving"
        enable-mentions
        :mention-agents="mentionAgents"
      />
    </v-card-text>
    <v-card-actions>
      <v-spacer />
      <v-btn
        color="primary"
        :loading="saving"
        :disabled="isEmptyHtml(mode === 'reply' ? replyBody : noteBody)"
        :aria-label="mode === 'reply' ? 'Send comment' : 'Save internal note'"
        @click="submit"
      >
        {{ mode === "reply" ? "Send" : "Save note" }}
      </v-btn>
    </v-card-actions>
  </v-card>
</template>
