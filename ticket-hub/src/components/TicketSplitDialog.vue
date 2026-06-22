<script setup lang="ts">
import { ref } from "vue";
import { frappeCall } from "@/api/frappe";

const props = defineProps<{
  ticketId: string;
  communicationId: string;
}>();

const emit = defineEmits<{
  split: [newTicketId: string];
}>();

const model = defineModel<boolean>({ default: false });
const subject = ref("");
const saving = ref(false);
const error = ref<string | null>(null);

async function submit() {
  const trimmed = subject.value.trim();
  if (!trimmed) {
    error.value = "Subject is required";
    return;
  }
  saving.value = true;
  error.value = null;
  try {
    const newId = await frappeCall<string>(
      "helpdesk.helpdesk.doctype.hd_ticket.api.split_ticket",
      {
        subject: trimmed,
        communication_id: props.communicationId,
      }
    );
    model.value = false;
    subject.value = "";
    emit("split", String(newId));
  } catch (e) {
    error.value = e instanceof Error ? e.message : "Split failed";
  } finally {
    saving.value = false;
  }
}
</script>

<template>
  <v-dialog v-model="model" max-width="480" persistent>
    <v-card>
      <v-card-title>Split ticket</v-card-title>
      <v-card-text>
        <p class="text-body-2 text-medium-emphasis mb-3">
          All emails and comments from this message onward will move to a new ticket. This cannot be
          undone.
        </p>
        <v-text-field
          v-model="subject"
          label="New ticket subject"
          density="compact"
          autofocus
        />
        <v-alert v-if="error" type="error" variant="tonal" :text="error" class="mt-2" />
      </v-card-text>
      <v-card-actions>
        <v-spacer />
        <v-btn variant="text" @click="model = false">Cancel</v-btn>
        <v-btn
          color="primary"
          prepend-icon="mdi-call-split"
          :loading="saving"
          @click="submit"
        >
          Split into new ticket
        </v-btn>
      </v-card-actions>
    </v-card>
  </v-dialog>
</template>
