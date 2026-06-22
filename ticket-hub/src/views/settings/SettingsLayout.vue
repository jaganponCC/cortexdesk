<script setup lang="ts">
import { computed } from "vue";
import { useRoute, useRouter } from "vue-router";
import { useOrgAccess } from "@/composables/useOrgAccess";
import SettingsPageIntro from "@/components/SettingsPageIntro.vue";
import { ADMINS_NAV } from "@/utils/terminology";

const route = useRoute();
const router = useRouter();
const access = useOrgAccess();

const ticketMetaItems = [
  { title: "Ticket statuses", icon: "mdi-circle-outline", to: "/settings/statuses", nested: true },
  { title: "Ticket priorities", icon: "mdi-flag-outline", to: "/settings/priorities", nested: true },
  { title: "Types of issue", icon: "mdi-shape-outline", to: "/settings/ticket-types", nested: true },
];

const tabs = computed(() => {
  const items: {
    title: string;
    icon: string;
    to: string;
    nested?: boolean;
  }[] = [{ title: "Profile", icon: "mdi-account-outline", to: "/settings/profile" }];

  if (access.canOpenSettings.value) {
    items.push(
      { title: "General", icon: "mdi-tune", to: "/settings/general" },
      { title: "Organisation profile", icon: "mdi-domain", to: "/settings/organisation" },
      { title: "Member roles", icon: "mdi-badge-account-outline", to: "/settings/member-roles" },
      { title: "Member profile fields", icon: "mdi-card-account-details-outline", to: "/settings/member-profile-fields" },
      { title: ADMINS_NAV, icon: "mdi-account-tie-outline", to: "/settings/agents" },
      { title: "Members", icon: "mdi-account-group-outline", to: "/members" },
      ...(access.canManageTicketStatuses.value ? ticketMetaItems : []),
      ...(access.canManageTicketFormFields.value
        ? [
            { title: "Custom ticket form", icon: "mdi-form-select", to: "/settings/ticket-form-fields" },
            { title: "Issue fields", icon: "mdi-tune-variant", to: "/settings/issue-fields" },
          ]
        : []),
      { title: "Broadcast", icon: "mdi-message-reply-text-outline", to: "/settings/saved-replies" },
      { title: "SLA policies", icon: "mdi-shield-check-outline", to: "/settings/sla" },
      { title: "SLA escalation", icon: "mdi-alert-outline", to: "/settings/sla-escalation" },
      { title: "Holidays", icon: "mdi-calendar-outline", to: "/settings/holidays" },
      { title: "Assignment rules", icon: "mdi-shuffle-variant", to: "/settings/assignment-rules" },
      { title: "Ticket webhooks", icon: "mdi-webhook", to: "/settings/webhooks" },
      { title: "Ticket automations", icon: "mdi-lightning-bolt-outline", to: "/settings/automations" },
      { title: "Field dependencies", icon: "mdi-source-branch", to: "/settings/field-dependencies" },
      { title: "Email accounts", icon: "mdi-email-outline", to: "/settings/email-accounts" },
      { title: "Email notifications", icon: "mdi-email-open-outline", to: "/settings/email-notifications" },
      { title: "Telephony", icon: "mdi-phone-outline", to: "/settings/telephony" }
    );
  } else {
    items.push({
      title: "Broadcast",
      icon: "mdi-message-reply-text-outline",
      to: "/settings/saved-replies",
    });
  }

  return items;
});

function go(to: string) {
  router.push(to);
}

function isActive(to: string) {
  return route.path === to || route.path.startsWith(`${to}/`);
}
</script>

<template>
  <div class="settings-layout">
    <h1 class="ar-page-title">Settings</h1>

    <div class="settings-layout__body d-flex flex-column flex-md-row ga-4">
      <nav class="adminrevamp-settings-sidebar" aria-label="Settings navigation">
        <v-list density="compact" nav>
          <v-list-item
            v-for="tab in tabs"
            :key="tab.to"
            :prepend-icon="tab.icon"
            :title="tab.title"
            :active="isActive(tab.to)"
            :class="{ 'adminrevamp-settings-subitem': tab.nested }"
            rounded="md"
            @click="go(tab.to)"
          />
        </v-list>
      </nav>

      <div class="settings-layout__content flex-grow-1 min-width-0">
        <SettingsPageIntro />
        <router-view />
      </div>
    </div>
  </div>
</template>

<style scoped>
.settings-layout__body {
  align-items: flex-start;
}
</style>
