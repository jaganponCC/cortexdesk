<template>
  <div class="flex flex-col h-full">
    <LayoutHeader>
      <template #left-header>
        <span class="text-lg font-medium text-ink-gray-9">{{
          orgStore.isPlatformAdmin && !orgStore.canAccessOrganisationsNav
            ? __("Workspace")
            : __("Organisations")
        }}</span>
      </template>
      <template #right-header>
        <Button
          v-if="canCreateOrganisation"
          :label="__('New organisation')"
          theme="gray"
          variant="solid"
          @click="showCreate = true"
        />
      </template>
    </LayoutHeader>
    <div class="flex-1 overflow-auto p-5">
      <div
        v-if="showCreate"
        class="mb-5 max-w-md rounded-lg border border-outline-gray-2 bg-surface-gray-1 p-4 space-y-3"
      >
        <div class="text-sm font-medium text-ink-gray-8">{{ __("New organisation") }}</div>
        <FormControl v-model="createForm.organization_name" :label="__('Name')" />
        <FormControl v-model="createForm.slug" :label="__('Slug')" />
        <div class="flex gap-2">
          <Button :label="__('Cancel')" theme="gray" variant="outline" @click="showCreate = false" />
          <Button
            :label="__('Create')"
            theme="gray"
            variant="solid"
            :loading="createOrg.loading"
            @click="submitCreate"
          />
        </div>
      </div>
      <p v-if="!switchableOrgs.length" class="text-p-sm text-ink-gray-6 mb-4">
        {{
          __(
            "No organisations yet. Use New organisation to create one (e.g. cortexcraft), then Enter workspace."
          )
        }}
      </p>
      <div class="grid gap-3 sm:grid-cols-2 lg:grid-cols-3">
        <div
          v-for="org in switchableOrgs"
          :key="org.name"
          class="rounded-lg border border-outline-gray-2 bg-surface-white p-4"
        >
          <div class="flex items-start gap-3">
            <div
              class="flex h-12 w-12 shrink-0 items-center justify-center overflow-hidden rounded-lg border border-outline-gray-2 bg-surface-gray-1"
            >
              <img
                v-if="org.logo"
                :src="org.logo"
                :alt="org.organization_name"
                class="h-full w-full object-contain"
              />
              <LucideBuilding2 v-else class="h-6 w-6 text-ink-gray-5" />
            </div>
            <div class="min-w-0 font-medium text-ink-gray-9">{{ org.organization_name }}</div>
          </div>
          <Button
            class="mt-4"
            :label="
              orgStore.sessionOrganization === org.name
                ? __('Current workspace')
                : __('Enter workspace')
            "
            theme="gray"
            :variant="orgStore.sessionOrganization === org.name ? 'subtle' : 'solid'"
            :disabled="orgStore.sessionOrganization === org.name"
            @click="enter(org.name)"
          />
        </div>
      </div>
    </div>

  </div>
</template>

<script setup lang="ts">
import { LayoutHeader } from "@/components";
import { useOrgAdminAccess } from "@/composables/useOrgAdminAccess";
import { useAuthStore } from "@/stores/auth";
import { useOrganizationStore } from "@/stores/organization";
import { __ } from "@/translation";
import { Button, createResource, FormControl, toast } from "frappe-ui";
import LucideBuilding2 from "~icons/lucide/building-2";
import { computed, onMounted, reactive, ref } from "vue";
import { useRouter } from "vue-router";

const router = useRouter();
const orgStore = useOrganizationStore();
const authStore = useAuthStore();
const { canCreateOrganisation } = useOrgAdminAccess();

const switchableOrgs = computed(() => {
  const listed = orgStore.switchableOrganizations.data as
    | { name: string; organization_name: string; logo?: string }[]
    | undefined;
  if (listed?.length) return listed;
  return orgStore.organizations;
});

onMounted(() => {
  if (!orgStore.canAccessOrganisationsNav && !orgStore.isPlatformAdmin) {
    router.replace({ name: "Home" });
    return;
  }
  orgStore.workspace.reload();
  orgStore.switchableOrganizations.reload();
});
const showCreate = ref(false);
const createForm = reactive({
  organization_name: "",
  slug: "",
});

const createOrg = createResource({
  url: "helpdesk.api.tenant.create_organization",
  onSuccess() {
    toast.success(__("Organisation created"));
    showCreate.value = false;
    createForm.organization_name = "";
    createForm.slug = "";
    orgStore.workspace.reload();
    orgStore.switchableOrganizations.reload();
  },
  onError(error: { messages?: string[] }) {
    toast.error(error?.messages?.[0] || __("Could not create organisation"));
  },
});

async function enter(name: string) {
  await orgStore.enterOrganization(name);
  router.push({ name: "TicketsAgent" });
}

function submitCreate() {
  if (!createForm.organization_name.trim()) {
    toast.error(__("Name is required"));
    return;
  }
  createOrg.submit({
    organization_name: createForm.organization_name.trim(),
    slug: createForm.slug.trim() || createForm.organization_name.trim(),
  });
}
</script>
