<template>
  <div
    v-if="showBanner"
    class="flex items-center justify-between gap-3 border-b border-outline-gray-2 bg-surface-gray-1 px-5 py-2 text-sm"
  >
    <div class="flex items-center gap-2 text-ink-gray-8">
      <LucideBuilding2 class="size-4 shrink-0" />
      <span v-if="orgStore.isInWorkspace">
        {{ __("Organisation") }}:
        <span class="font-medium text-ink-gray-9">{{
          orgStore.activeOrganizationLabel
        }}</span>
        <span class="text-ink-gray-5 text-p-xs ms-1">({{ orgStore.activeOrganization }})</span>
      </span>
      <span v-else>
        {{ __("Select an organisation workspace to view tickets and notifications.") }}
      </span>
    </div>
    <div class="flex items-center gap-2">
      <Button
        v-if="orgStore.canAccessOrganisationsNav"
        :label="__('Organisations')"
        theme="gray"
        variant="outline"
        @click="router.push({ name: 'Organizations' })"
      />
      <Button
        v-if="canManageMembers"
        :label="__('Members')"
        theme="gray"
        variant="outline"
        @click="router.push({ name: 'OrganizationMembers' })"
      />
      <Button
        v-if="orgStore.isPlatformAdmin && !orgStore.canAccessOrganisationsNav"
        :label="__('Workspace')"
        theme="gray"
        variant="outline"
        @click="router.push({ name: 'Organizations' })"
      />
    </div>
  </div>
</template>

<script setup lang="ts">
import { useOrganizationStore } from "@/stores/organization";
import { useOrgAdminAccess } from "@/composables/useOrgAdminAccess";
import { __ } from "@/translation";
import { Button } from "frappe-ui";
import { computed } from "vue";
import { useRouter } from "vue-router";
import LucideBuilding2 from "~icons/lucide/building-2";

const router = useRouter();
const orgStore = useOrganizationStore();
const { canManageMembers } = useOrgAdminAccess();

const showBanner = computed(() => {
  if (orgStore.canAccessOrganisationsNav) return true;
  return (
    orgStore.isPlatformAdmin &&
    orgStore.isInWorkspace &&
    !!orgStore.activeOrganization
  );
});

</script>
