<script setup lang="ts">
import { computed, onMounted, ref } from "vue";
import { useRoute } from "vue-router";
import { useDisplay } from "vuetify";
import { PRODUCT_NAME } from "@/constants/product";
import UserAvatar from "@/components/UserAvatar.vue";
import { frappeCall, frappeLogout } from "@/api/frappe";
import { useOrgAccess } from "@/composables/useOrgAccess";
import { useSessionStore } from "@/stores/session";
import { useWorkspaceStore } from "@/stores/workspace";

type NavItem = {
  title: string;
  icon: string;
  to: string;
  matchDetail?: boolean;
};

const drawer = defineModel<boolean>("drawer", { default: true });

const route = useRoute();
const { mdAndUp } = useDisplay();
const ws = useWorkspaceStore();
const session = useSessionStore();
const access = useOrgAccess();
const loggingOut = ref(false);
const userImage = ref("");
const userDisplayName = ref("");

const mainNav = computed<NavItem[]>(() => [
  { title: "Tickets", icon: "mdi-ticket-outline", to: "/", matchDetail: true },
  { title: "Dashboard", icon: "mdi-view-dashboard-outline", to: "/dashboard" },
  { title: "Projects", icon: "mdi-folder-outline", to: "/projects" },
  { title: "Knowledge base", icon: "mdi-book-open-outline", to: "/kb" },
]);

const adminNav = computed<NavItem[]>(() => {
  const items: NavItem[] = [];

  if (access.canAccessWorkspacePage.value) {
    items.push({
      title: access.showOrganisationsNav.value ? "Organisations" : "Workspace",
      icon: "mdi-domain",
      to: "/workspace",
    });
  }
  if (access.canManageMembers.value) {
    items.push({ title: "Members", icon: "mdi-account-group-outline", to: "/members" });
  }
  if (access.canAccessArchive.value) {
    items.push({ title: "Archive", icon: "mdi-archive-outline", to: "/archive" });
  }
  if (access.canOpenSettings.value) {
    items.push({ title: "Settings", icon: "mdi-cog-outline", to: "/settings" });
  }
  return items;
});

function isNavActive(item: NavItem): boolean {
  if (item.to === "/") {
    return (
      route.path === "/" ||
      (!!item.matchDetail &&
        (route.name === "ticket-detail" || route.name === "ticket-create"))
    );
  }
  if (item.to === "/settings") {
    return route.path.startsWith("/settings");
  }
  return route.path === item.to || route.path.startsWith(`${item.to}/`);
}

onMounted(async () => {
  if (session.isGuest) return;
  try {
    const profile = await frappeCall<{
      user_image?: string;
      first_name?: string;
      last_name?: string;
      email?: string;
    }>("helpdesk.api.user_profile.get_user_profile");
    userImage.value = profile.user_image || "";
    userDisplayName.value =
      `${profile.first_name || ""} ${profile.last_name || ""}`.trim() ||
      profile.email ||
      session.agentName;
  } catch {
    userDisplayName.value = session.agentName;
  }
});

async function logout() {
  loggingOut.value = true;
  try {
    await frappeLogout();
  } catch {
    loggingOut.value = false;
  }
}
</script>

<template>
  <v-navigation-drawer
    v-model="drawer"
    app
    :permanent="mdAndUp"
    :temporary="!mdAndUp"
    :width="220"
    color="surface"
    border="e"
    aria-label="Main navigation"
    class="ticketflow-sidebar adminrevamp-sidebar"
  >
    <div class="adminrevamp-brand">
      <v-icon icon="mdi-ticket-confirmation-outline" size="20" class="adminrevamp-brand__icon" />
      {{ PRODUCT_NAME }}
    </div>

    <v-divider />

    <v-list density="compact" nav aria-label="Main navigation">
      <v-list-subheader>Main</v-list-subheader>
      <v-list-item
        v-for="item in mainNav"
        :key="item.title"
        :to="item.to"
        :active="isNavActive(item)"
        :prepend-icon="item.icon"
        :title="item.title"
        rounded="lg"
      />
    </v-list>

    <v-list
      v-if="adminNav.length"
      density="compact"
      nav
      aria-label="Workspace administration"
    >
      <v-list-subheader>{{ ws.activeOrganizationLabel || "Workspace" }}</v-list-subheader>
      <v-list-item
        v-for="item in adminNav"
        :key="item.title"
        :to="item.to"
        :active="isNavActive(item)"
        :prepend-icon="item.icon"
        :title="item.title"
        rounded="lg"
      />
    </v-list>

    <template #append>
      <v-divider />
      <div class="adminrevamp-sidebar__footer px-3 py-2">
        <div class="d-flex align-center ga-3 mb-2">
          <UserAvatar
            :image="userImage"
            :name="userDisplayName || session.agentName"
            :email="session.user"
            :size="32"
            class="ar-avatar"
          />
          <div class="min-width-0">
            <div class="adminrevamp-sidebar__user-name text-truncate">
              {{ userDisplayName || session.agentName }}
            </div>
            <router-link
              to="/settings/profile"
              class="adminrevamp-sidebar__user-meta text-decoration-none"
            >
              Profile
            </router-link>
          </div>
        </div>
        <v-list density="compact" nav class="pa-0" aria-label="Account actions">
          <v-list-item
            prepend-icon="mdi-logout"
            title="Log out"
            :disabled="loggingOut"
            :loading="loggingOut"
            rounded="lg"
            :aria-label="`Log out of ${PRODUCT_NAME}`"
            @click="logout"
          />
        </v-list>
      </div>
    </template>
  </v-navigation-drawer>
</template>
