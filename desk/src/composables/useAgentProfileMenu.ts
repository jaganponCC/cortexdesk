import { showSettingsModal } from "@/components/Settings/settingsModal";
import { confirmLoginToFrappeCloud } from "@/composables/fc";
import { useScreenSize } from "@/composables/screen";
import { useAuthStore } from "@/stores/auth";
import { useOrganizationStore } from "@/stores/organization";
import { useTheme } from "frappe-ui";
import { computed, h, markRaw } from "vue";
import { useRouter } from "vue-router";
import Apps from "@/components/Apps.vue";
import { FrappeCloudIcon } from "@/components/icons";
import LucideKeyboard from "~icons/lucide/keyboard";
import LucideMoon from "~icons/lucide/moon";
import LucideSun from "~icons/lucide/sun";
import { __ } from "@/translation";

type ProfileMenuEntry = {
  administratorOnly?: boolean;
  condition?: () => boolean;
  group?: string;
  hideLabel?: boolean;
  items?: ProfileMenuEntry[];
  label?: string;
  icon?: unknown;
  component?: unknown;
  onClick?: () => void;
};

function filterProfileMenu(entries: ProfileMenuEntry[], isAdministrator: boolean) {
  return entries
    .filter((entry) => {
      if (entry.administratorOnly && !isAdministrator) return false;
      if (entry.condition && !entry.condition()) return false;
      return true;
    })
    .map((entry) => {
      if (entry.items?.length) {
        return {
          ...entry,
          items: filterProfileMenu(entry.items, isAdministrator),
        };
      }
      const { administratorOnly: _a, condition: _c, ...rest } = entry;
      return rest;
    });
}

/** Logo user menu — admin entries only for Frappe user Administrator (not platform users). */
export function useAgentProfileMenu(showShortcutsModal: { value: boolean }) {
  const router = useRouter();
  const authStore = useAuthStore();
  const orgStore = useOrganizationStore();
  const { isMobileView } = useScreenSize();
  const { currentTheme, toggleTheme } = useTheme();

  const isAdministratorUser = computed(
    () => orgStore.canAccessOrganisationsNav
  );

  const themeMenuItem = computed(() => ({
    label: __("Toggle theme"),
    icon: currentTheme.value === "dark" ? LucideSun : LucideMoon,
    onClick: () => toggleTheme(),
  }));

  const agentPortalDropdown = computed(() => {
    const isAdmin = isAdministratorUser.value;
    const entries: ProfileMenuEntry[] = [
      {
        administratorOnly: true,
        component: markRaw(Apps),
      },
      {
        administratorOnly: true,
        label: __("Manage organisations"),
        icon: "building",
        onClick: () => router.push({ name: "Organizations" }),
      },
      {
        label: __("Customer portal"),
        icon: "users",
        onClick: () => {
          const path = router.resolve({ name: "TicketsCustomer" });
          window.open(path.href);
        },
      },
      {
        icon: "life-buoy",
        label: __("Support"),
        onClick: () => window.open("https://t.me/frappedesk"),
      },
      {
        icon: "book-open",
        label: __("Docs"),
        onClick: () => window.open("https://docs.frappe.io/helpdesk"),
      },
      {
        administratorOnly: true,
        label: __("Login to Frappe Cloud"),
        icon: FrappeCloudIcon,
        onClick: () => confirmLoginToFrappeCloud(),
        condition: () => !isMobileView.value && !!window.is_fc_site,
      },
      {
        label: __("Shortcuts"),
        icon: h(LucideKeyboard),
        onClick: () => {
          showShortcutsModal.value = true;
        },
      },
      themeMenuItem.value,
      {
        label: __("Settings"),
        icon: "settings",
        condition: () =>
          authStore.isAdmin || authStore.isManager || authStore.isPlatformAdmin,
        onClick: () => {
          showSettingsModal.value = true;
        },
      },
      {
        group: __("Danger"),
        hideLabel: true,
        items: [
          {
            label: __("Log out"),
            icon: "log-out",
            onClick: () => authStore.logout(),
          },
        ],
      },
    ];
    return filterProfileMenu(entries, isAdmin);
  });

  return { agentPortalDropdown, themeMenuItem };
}
