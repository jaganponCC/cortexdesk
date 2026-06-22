<script setup lang="ts">
import { onMounted, ref } from "vue";
import { frappeCall } from "@/api/frappe";
import { useOrgAccess } from "@/composables/useOrgAccess";
import { useToastStore } from "@/stores/toast";
import { validateEmailList } from "@/utils/validation";
import IconActionButton from "@/components/IconActionButton.vue";
import { INVITE_ADMINS_NAV, inviteRoleOptions } from "@/utils/terminology";

const access = useOrgAccess();
const toast = useToastStore();
const emails = ref("");
const role = ref("Agent");
const saving = ref(false);
const message = ref("");
const pending = ref<{ name: string; email: string; roles: string[] }[]>([]);

const roleItems = inviteRoleOptions();

async function loadPending() {
  pending.value = await frappeCall("frappe.core.api.user_invitation.get_pending_invitations", {
    app_name: "helpdesk",
  });
}

onMounted(loadPending);

function rolesForInvite(r: string) {
  if (r === "System Manager") return ["Agent", "Agent Manager", "System Manager"];
  if (r === "Agent Manager") return ["Agent", "Agent Manager"];
  return ["Agent"];
}

async function send() {
  const emailError = validateEmailList(emails.value, "Email");
  if (emailError) {
    toast.error(emailError);
    message.value = emailError;
    return;
  }

  saving.value = true;
  message.value = "";
  try {
    await frappeCall("frappe.core.api.user_invitation.invite_by_email", {
      emails: emails.value,
      roles: rolesForInvite(role.value),
      redirect_to_path: "/ticket_hub",
      app_name: "helpdesk",
    });
    message.value = "Invites sent.";
    toast.success(`Invites sent with role ${role.value}`);
    emails.value = "";
    await loadPending();
  } catch (e) {
    message.value = e instanceof Error ? e.message : "Invite failed";
    toast.error(message.value);
  } finally {
    saving.value = false;
  }
}

async function cancel(name: string) {
  try {
    await frappeCall("frappe.core.api.user_invitation.cancel_invitation", {
      name,
      app_name: "helpdesk",
    });
    toast.success("Invite cancelled");
    await loadPending();
  } catch (e) {
    toast.error(e instanceof Error ? e.message : "Could not cancel invite");
  }
}
</script>

<template>
  <v-card variant="outlined">
    <v-card-title class="text-subtitle-1 font-weight-bold">{{ INVITE_ADMINS_NAV }}</v-card-title>
    <v-card-text>
      <p class="text-body-2 text-medium-emphasis mb-4">
        Email invites for Helpdesk roles. Organisation members with Admin / Technician / User roles
        are managed on the Members page.
      </p>
      <v-textarea
        v-model="emails"
        label="Emails (comma separated)"
        rows="3"
        density="compact"
        class="mb-2"
      />
      <v-select
        v-model="role"
        :items="roleItems.filter((r) => access.isAdmin || r.value !== 'System Manager')"
        item-title="title"
        item-value="value"
        label="Role"
        density="compact"
        class="mb-4"
      />
      <v-btn color="primary" :loading="saving" @click="send">Send invites</v-btn>
      <v-alert v-if="message" type="info" variant="tonal" :text="message" class="mt-4" />

      <h3 class="text-subtitle-2 mt-6 mb-2">Pending invites</h3>
      <v-list density="compact">
        <v-list-item v-for="inv in pending" :key="inv.name" :title="inv.email">
          <template #append>
            <IconActionButton
              label="Cancel invite"
              icon="mdi-close-circle-outline"
              color="error"
              @click="cancel(inv.name)"
            />
          </template>
        </v-list-item>
      </v-list>
    </v-card-text>
  </v-card>
</template>
