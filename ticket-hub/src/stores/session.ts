import { defineStore } from "pinia";
import { computed } from "vue";
import { getBoot } from "@/api/frappe";

export const useSessionStore = defineStore("session", () => {
  const boot = computed(() => getBoot());
  const user = computed(() => boot.value.session_user);
  const agentName = computed(() => boot.value.agent || boot.value.session_user);
  const isGuest = computed(() => !user.value || user.value === "Guest");
  const siteName = computed(() => boot.value.site_name);

  return { boot, user, agentName, isGuest, siteName };
});
