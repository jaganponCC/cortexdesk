<template>
  <div
    v-if="organizations.length"
    class="mb-6 max-w-lg rounded-lg border border-outline-gray-2 bg-surface-gray-1 p-4 space-y-3"
  >
    <p class="text-p-sm text-ink-gray-7">{{ __("Select a workspace to continue.") }}</p>
    <div class="flex flex-col gap-2">
      <Button
        v-for="org in organizations"
        :key="org.name"
        :label="org.organization_name || org.name"
        theme="gray"
        :variant="orgStore.sessionOrganization === org.name ? 'subtle' : 'solid'"
        :disabled="orgStore.switchOrganization.loading"
        @click="enter(org.name)"
      />
    </div>
  </div>
</template>

<script setup lang="ts">
import { useOrganizationStore } from "@/stores/organization";
import { __ } from "@/translation";
import { Button } from "frappe-ui";
import { computed, onMounted } from "vue";

const orgStore = useOrganizationStore();

const organizations = computed(() => {
  const listed = orgStore.switchableOrganizations.data as
    | { name: string; organization_name: string }[]
    | undefined;
  if (listed?.length) return listed;
  return orgStore.organizations;
});

onMounted(() => {
  orgStore.switchableOrganizations.fetch();
});

async function enter(name: string) {
  await orgStore.enterOrganization(name);
}
</script>
