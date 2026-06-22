<script setup lang="ts">
import { computed, onMounted, ref } from "vue";
import { useRoute, useRouter } from "vue-router";
import { PRODUCT_NAME } from "@/constants/product";
import NotificationMenu from "@/components/NotificationMenu.vue";
import UserAvatar from "@/components/UserAvatar.vue";
import { frappeCall } from "@/api/frappe";
import { useNotificationsStore } from "@/stores/notifications";
import { useSessionStore } from "@/stores/session";
import { useWorkspaceStore } from "@/stores/workspace";

defineEmits<{ "toggle-drawer": [] }>();

const route = useRoute();
const router = useRouter();
const notifications = useNotificationsStore();
const session = useSessionStore();
const ws = useWorkspaceStore();

const isTicketsHome = computed(
  () => route.name === "tickets" || route.path === "/" || route.name === "ticket-detail"
);

const sectionTitle = computed(() => {
  if (isTicketsHome.value) return "";
  if (route.path.startsWith("/settings")) return "Settings";
  return (route.meta.title as string) || PRODUCT_NAME;
});

const showCreateTicket = computed(
  () =>
    ws.canCreateTicket &&
    !String(route.name || "").startsWith("portal") &&
    route.name !== "ticket-create" &&
    route.name !== "ticket-create-template"
);

const userMenuOpen = ref(false);
const userImage = ref("");
const userDisplayName = ref("");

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

function goCreateTicket() {
  router.push({ name: "ticket-create" });
}

function goProfile() {
  userMenuOpen.value = false;
  router.push({ name: "settings-profile" });
}

function goSettings() {
  userMenuOpen.value = false;
  router.push({ path: "/settings" });
}
</script>

<template>
  <v-app-bar app flat class="ticketflow-appbar adminrevamp-topbar">
    <div
      class="adminrevamp-topbar__inner"
      :class="{ 'adminrevamp-topbar__inner--tickets': isTicketsHome }"
    >
      <div class="adminrevamp-topbar__left">
        <v-app-bar-nav-icon
          class="d-md-none"
          aria-label="Toggle navigation menu"
          @click="$emit('toggle-drawer')"
        />
        <v-app-bar-nav-icon
          v-if="!isTicketsHome"
          class="d-none d-md-inline-flex"
          aria-label="Toggle navigation menu"
          @click="$emit('toggle-drawer')"
        />
        <span v-if="sectionTitle" class="adminrevamp-topbar__section d-none d-md-inline">
          {{ sectionTitle }}
        </span>
        <div
          v-if="isTicketsHome && ws.activeOrganizationLabel"
          class="adminrevamp-breadcrumb adminrevamp-breadcrumb--left"
        >
          <span class="adminrevamp-breadcrumb__kicker">Workspace</span>
          <span class="adminrevamp-breadcrumb__value">{{ ws.activeOrganizationLabel }}</span>
        </div>
      </div>

      <div v-if="!isTicketsHome" class="adminrevamp-topbar__center">
        <div v-if="ws.activeOrganizationLabel" class="adminrevamp-breadcrumb">
          <span class="adminrevamp-breadcrumb__kicker">Workspace</span>
          <span class="adminrevamp-breadcrumb__value">{{ ws.activeOrganizationLabel }}</span>
        </div>
      </div>

      <div class="adminrevamp-topbar__right">
        <v-btn
          v-if="showCreateTicket"
          variant="outlined"
          size="small"
          class="ar-btn-outlined d-none d-sm-inline-flex"
          prepend-icon="mdi-plus"
          @click="goCreateTicket"
        >
          Create
        </v-btn>

        <NotificationMenu>
          <template #activator="{ props: menuProps }">
            <v-btn
              v-bind="menuProps"
              icon
              variant="text"
              size="small"
              class="ar-btn-ghost adminrevamp-topbar__bell"
              aria-label="Notifications"
            >
              <v-badge
                v-if="notifications.unreadCount"
                :content="notifications.unreadCount"
                color="primary"
                floating
              >
                <v-icon icon="mdi-bell-outline" size="18" />
              </v-badge>
              <v-icon v-else icon="mdi-bell-outline" size="18" />
            </v-btn>
          </template>
        </NotificationMenu>

        <v-menu v-model="userMenuOpen" location="bottom end">
          <template #activator="{ props: menuProps }">
            <v-btn
              v-bind="menuProps"
              variant="text"
              size="small"
              class="adminrevamp-topbar__user ar-btn-ghost"
              :aria-label="`Account menu for ${session.user}`"
            >
              <UserAvatar
                :image="userImage"
                :name="userDisplayName || session.agentName"
                :email="session.user"
                :size="32"
                class="ar-avatar me-2"
              />
              <span class="d-none d-lg-flex flex-column align-start min-width-0">
                <span class="adminrevamp-topbar__user-email text-truncate">{{
                  session.user
                }}</span>
              </span>
              <v-icon icon="mdi-chevron-down" size="16" class="d-none d-lg-inline ms-1" />
            </v-btn>
          </template>
          <v-list density="compact" min-width="180">
            <v-list-item
              prepend-icon="mdi-account-outline"
              title="Profile"
              subtitle="Edit details & password"
              @click="goProfile"
            />
            <v-list-item prepend-icon="mdi-cog-outline" title="Settings" @click="goSettings" />
          </v-list>
        </v-menu>
      </div>
    </div>
  </v-app-bar>
</template>

<style scoped>
.adminrevamp-topbar__inner {
  display: grid;
  grid-template-columns: minmax(0, 1fr) auto minmax(0, 1fr);
  align-items: center;
  width: 100%;
  height: 48px;
  gap: 1rem;
}

.adminrevamp-topbar__inner--tickets {
  grid-template-columns: minmax(0, 1fr) auto;
}

.adminrevamp-topbar__left {
  display: flex;
  align-items: center;
  gap: 0.5rem;
  min-width: 0;
}

.adminrevamp-topbar__section {
  color: #374151;
  font-size: 14px;
  font-weight: 600;
}

.adminrevamp-breadcrumb {
  display: flex;
  flex-direction: column;
  gap: 2px;
  min-width: 0;
  text-align: center;
}

.adminrevamp-breadcrumb--left {
  text-align: left;
}

.adminrevamp-breadcrumb__kicker {
  color: #9ca3af;
  font-size: 9px;
  font-weight: 600;
  letter-spacing: 0.08em;
  text-transform: uppercase;
  line-height: 1;
}

.adminrevamp-breadcrumb__value {
  color: #1a56db;
  font-size: 13px;
  font-weight: 500;
  line-height: 1.2;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.adminrevamp-topbar__center {
  justify-self: center;
  min-width: 0;
  max-width: min(42vw, 24rem);
}

.adminrevamp-topbar__right {
  display: flex;
  align-items: center;
  justify-content: flex-end;
  gap: 0.5rem;
  min-width: 0;
}

.adminrevamp-topbar__bell {
  color: #6b7280 !important;
}

.adminrevamp-topbar__user {
  text-transform: none;
  letter-spacing: normal;
  max-width: 14rem;
  padding-inline: 4px !important;
}

.adminrevamp-topbar__user-email {
  color: #374151;
  font-size: 13px;
  font-weight: 500;
  max-width: 12rem;
}

@media (max-width: 600px) {
  .adminrevamp-topbar__inner {
    grid-template-columns: auto 1fr auto;
    gap: 0.5rem;
  }

  .adminrevamp-topbar__inner--tickets {
    grid-template-columns: 1fr auto;
  }

  .adminrevamp-topbar__center {
    max-width: min(36vw, 9rem);
  }
}
</style>
