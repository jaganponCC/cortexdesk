<script setup lang="ts">
import { ref } from "vue";
import { useRouter } from "vue-router";
import { useCustomerPortalStore } from "@/stores/customerPortal";
import { useToastStore } from "@/stores/toast";
import { requiredRule, validateFormRef } from "@/utils/formRules";

const router = useRouter();
const portal = useCustomerPortalStore();
const toast = useToastStore();
const formRef = ref<{ validate: () => Promise<{ valid: boolean }> } | null>(null);

const subject = ref("");
const description = ref("");
const priority = ref("Medium");

const subjectRules = [requiredRule("Subject")];
const descriptionRules = [requiredRule("Description")];

async function submit() {
  if (!(await validateFormRef(formRef.value))) {
    toast.error("Please fix the highlighted fields");
    return;
  }

  const id = await portal.createTicket(subject.value, description.value, priority.value);
  if (!id) {
    if (portal.error) toast.error(portal.error);
    return;
  }

  toast.success(`Ticket #${id} created: ${subject.value.trim()}`);
  await router.push({ name: "portal-ticket-detail", params: { id } });
}
</script>

<template>
  <v-card variant="outlined" max-width="640">
    <v-card-title>New ticket</v-card-title>
    <v-card-text>
      <v-form ref="formRef" @submit.prevent="submit">
        <v-text-field
          v-model="subject"
          label="Subject"
          density="compact"
          class="mb-2"
          :rules="subjectRules"
        />
        <v-textarea
          v-model="description"
          label="Description"
          rows="4"
          density="compact"
          class="mb-2"
          :rules="descriptionRules"
        />
        <v-select
          v-model="priority"
          :items="['Low', 'Medium', 'High', 'Urgent']"
          label="Priority"
          density="compact"
        />
      </v-form>
      <v-alert v-if="portal.error" type="error" variant="tonal" :text="portal.error" class="mt-2" />
    </v-card-text>
    <v-card-actions>
      <v-spacer />
      <v-btn variant="text" @click="router.push({ name: 'portal-tickets' })">Cancel</v-btn>
      <v-btn color="primary" :loading="portal.saving" @click="submit">Create</v-btn>
    </v-card-actions>
  </v-card>
</template>
