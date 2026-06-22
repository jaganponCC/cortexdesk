<template>
  <div class="flex flex-col h-full p-5">
    <h2 v-if="!embedded" class="text-lg font-medium text-ink-gray-9 mb-1">
      {{ __("Members") }}
    </h2>
    <p class="text-p-sm text-ink-gray-6 mb-4">
      {{
        __("Adding members to workspace: {0}", [orgStore.activeOrganizationLabel])
      }}
    </p>
    <p v-if="!embedded" class="text-p-sm text-ink-gray-6 mb-4 -mt-2">
      {{
        __(
          "Create portal users here with role Admin, Technician, or User (Customer). Assign users to projects from the Projects page. To invite Helpdesk managers by email, use Settings → Invite Admins."
        )
      }}
    </p>
    <div
      v-if="needsWorkspaceSetup"
      class="mb-6 max-w-lg rounded-lg border border-outline-gray-2 bg-surface-gray-1 p-4 space-y-3"
    >
      <p class="text-p-sm text-ink-gray-7">
        {{ __("Enter an organisation workspace before adding members.") }}
      </p>
      <WorkspacePicker v-if="orgStore.isPlatformAdmin" />
      <Button
        v-else-if="orgStore.canAccessOrganisationsNav"
        class="w-fit"
        :label="__('Open Organisations')"
        theme="gray"
        variant="solid"
        @click="router.push({ name: 'Organizations' })"
      />
    </div>

    <div
      v-else-if="canManageMembers"
      class="mb-6 max-w-lg rounded-lg border border-outline-gray-2 bg-surface-gray-1 p-4 space-y-3"
    >
      <div class="text-sm font-medium text-ink-gray-8">{{ __("Add user") }}</div>
      <FormControl v-model="newEmail" :label="__('Email')" type="email" />
      <FormControl v-model="newFirstName" :label="__('First name')" />
      <FormControl v-model="newRole" :label="__('Role')" type="select" :options="roleOptions" />
      <FormControl
        v-if="projectOptions.length"
        v-model="newProject"
        :label="__('Project')"
        type="select"
        :options="projectOptions"
      />
      <FormControl
        v-model="newPassword"
        :label="__('Password')"
        type="password"
        :description="__('Demo default: admin')"
      />
      <Button
        class="w-fit"
        :label="__('Create user')"
        theme="gray"
        variant="solid"
        :loading="createUser.loading"
        @click="submitCreateUser"
      />
    </div>
    <p v-else-if="!needsWorkspaceSetup" class="text-p-sm text-ink-gray-6 mb-4">
      {{ __("You do not have permission to manage members for this organisation.") }}
    </p>

    <div v-if="members.loading && !members.data" class="text-p-sm text-ink-gray-6">
      {{ __("Loading members…") }}
    </div>
    <p
      v-else-if="!members.data?.length && !needsWorkspaceSetup"
      class="text-p-sm text-ink-gray-6"
    >
      {{ __("No members in this organisation yet.") }}
    </p>
    <ul v-else class="space-y-2 text-sm">
      <li
        v-for="row in members.data"
        :key="row.user"
        class="flex flex-wrap items-center justify-between gap-2 rounded border border-outline-gray-2 bg-surface-white px-3 py-2"
      >
        <div class="min-w-0">
          <div class="text-sm font-medium text-ink-gray-9 truncate">
            {{ row.email || row.user }}
          </div>
          <div class="text-p-xs text-ink-gray-5">{{ row.user }}</div>
        </div>
        <div v-if="canManageMembers" class="flex flex-wrap items-center gap-2">
          <FormControl
            :model-value="row.member_role"
            type="select"
            :options="roleOptions"
            class="min-w-[8rem]"
            @update:model-value="(value) => updateMemberRole(row.user, value)"
          />
          <FormControl
            :model-value="!!row.active"
            type="checkbox"
            :label="__('Active')"
            @update:model-value="(value) => updateMemberActive(row.user, value)"
          />
          <Button
            :label="__('Password')"
            theme="gray"
            variant="outline"
            @click="openPasswordDialog(row)"
          />
          <Button
            :label="__('Remove')"
            theme="gray"
            variant="outline"
            @click="confirmRemove(row)"
          />
        </div>
        <div v-else class="text-p-sm text-ink-gray-6">
          {{ displayMemberRole(row.member_role) }}
          <span v-if="!row.active"> — {{ __("Inactive") }}</span>
        </div>
      </li>
    </ul>

    <Dialog
      v-model="passwordDialogOpen"
      :options="{ size: 'sm', title: passwordDialogTitle }"
    >
      <template #body-content>
        <div class="space-y-4 p-1">
          <p class="text-p-sm text-ink-gray-6">
            {{
              __(
                "Set a new password for this user. They will be signed out of all sessions."
              )
            }}
          </p>
          <FormControl
            v-model="resetPassword"
            :label="__('New password')"
            type="password"
            :required="true"
          />
          <div class="flex justify-end gap-2">
            <Button
              :label="__('Cancel')"
              theme="gray"
              variant="outline"
              @click="passwordDialogOpen = false"
            />
            <Button
              :label="__('Save password')"
              theme="gray"
              variant="solid"
              :loading="resetPasswordResource.loading"
              @click="submitResetPassword"
            />
          </div>
        </div>
      </template>
    </Dialog>
  </div>
</template>

<script setup lang="ts">
import { DEFAULT_MEMBER_ROLE, memberRoleLabel, memberRoleOptions } from "@/utils/memberRoles";
import { useAuthStore } from "@/stores/auth";
import { useOrganizationStore } from "@/stores/organization";
import WorkspacePicker from "@/components/organization/WorkspacePicker.vue";
import { __ } from "@/translation";
import { globalStore } from "@/stores/globalStore";
import { Button, createResource, Dialog, FormControl, toast } from "frappe-ui";
import { computed, ref, watch } from "vue";
import { useRouter } from "vue-router";

interface OrgMemberRow {
  user: string;
  email?: string;
  member_role: string;
  active: number;
}

const props = withDefaults(defineProps<{ embedded?: boolean }>(), {
  embedded: false,
});

const router = useRouter();
const orgStore = useOrganizationStore();
const authStore = useAuthStore();
const { $dialog } = globalStore();

const needsWorkspaceSetup = computed(
  () => orgStore.isGlobalAdministrator && !orgStore.isInWorkspace
);

const canManageMembers = computed(
  () =>
    orgStore.isInWorkspace &&
    !!orgStore.workspace.data?.can_manage_members
);

const newEmail = ref("");
const newFirstName = ref("");
const newRole = ref(DEFAULT_MEMBER_ROLE);
const roleOptions = memberRoleOptions();
const displayMemberRole = memberRoleLabel;
const newProject = ref("");
const newPassword = ref("admin");

const passwordDialogOpen = ref(false);
const passwordDialogTitle = ref("");
const resetPassword = ref("");
const passwordTargetUser = ref<string | null>(null);

const projects = createResource({
  url: "helpdesk.api.tenant.list_projects",
  params: () => ({ organization: orgStore.activeOrganization }),
});

const projectOptions = computed(() =>
  (projects.data || []).map((p: { name: string; project_name: string }) => ({
    label: p.project_name,
    value: p.name,
  }))
);

const members = createResource({
  url: "helpdesk.api.tenant.list_members",
  params: () => ({ organization: orgStore.activeOrganization }),
  onError(error: { exc_type?: string }) {
    if (error?.exc_type === "CSRFTokenError") {
      void orgStore.workspace.reload().then(() => members.reload());
    }
  },
});

const createUser = createResource({
  url: "helpdesk.api.tenant.create_member_user",
  onSuccess() {
    toast.success(__("User created"));
    newEmail.value = "";
    newFirstName.value = "";
    members.reload();
    projects.reload();
  },
  onError(error: { messages?: string[] }) {
    const msg =
      error?.messages?.[0] ||
      (typeof error === "string" ? error : __("Could not create user"));
    toast.error(msg);
  },
});

const updateMember = createResource({
  url: "helpdesk.api.tenant.update_organization_member",
  auto: false,
});

const removeMember = createResource({
  url: "helpdesk.api.tenant.remove_member",
  auto: false,
});

const resetPasswordResource = createResource({
  url: "helpdesk.api.tenant.reset_member_password",
  auto: false,
});

function submitCreateUser() {
  if (!canManageMembers.value) {
    toast.error(__("Not permitted"));
    return;
  }
  if (!orgStore.activeOrganization) {
    toast.error(__("Enter an organisation workspace first"));
    if (!props.embedded) router.replace({ name: "Organizations" });
    return;
  }
  if (!newEmail.value.trim()) {
    toast.error(__("Email is required"));
    return;
  }
  createUser.submit({
    organization: orgStore.activeOrganization,
    email: newEmail.value.trim(),
    first_name: newFirstName.value.trim() || newEmail.value.split("@")[0],
    member_role: newRole.value,
    password: newPassword.value || "admin",
    project: newProject.value || undefined,
  });
}

async function updateMemberRole(user: string, member_role: string) {
  if (!orgStore.activeOrganization) return;
  try {
    await updateMember.submit({
      organization: orgStore.activeOrganization,
      user,
      member_role,
    });
    members.reload();
  } catch {
    toast.error(__("Could not update member"));
  }
}

async function updateMemberActive(user: string, active: boolean) {
  if (!orgStore.activeOrganization) return;
  try {
    await updateMember.submit({
      organization: orgStore.activeOrganization,
      user,
      active: active ? 1 : 0,
    });
    toast.success(active ? __("Member enabled") : __("Member disabled"));
    members.reload();
  } catch {
    toast.error(__("Could not update member"));
  }
}

function openPasswordDialog(row: OrgMemberRow) {
  passwordTargetUser.value = row.user;
  passwordDialogTitle.value = __("Reset password — {0}", [row.email || row.user]);
  resetPassword.value = "";
  passwordDialogOpen.value = true;
}

async function submitResetPassword() {
  if (!orgStore.activeOrganization || !passwordTargetUser.value) return;
  if (!resetPassword.value.trim()) {
    toast.error(__("Password is required"));
    return;
  }
  try {
    await resetPasswordResource.submit({
      organization: orgStore.activeOrganization,
      user: passwordTargetUser.value,
      password: resetPassword.value,
    });
    toast.success(__("Password updated"));
    passwordDialogOpen.value = false;
    resetPassword.value = "";
  } catch {
    toast.error(__("Could not reset password"));
  }
}

function confirmRemove(row: OrgMemberRow) {
  $dialog({
    title: __("Remove member"),
    message: __("Remove {0} from this organisation?", [row.email || row.user]),
    actions: [
      {
        label: __("Remove"),
        theme: "red",
        variant: "solid",
        async onClick({ close }: { close: () => void }) {
          close();
          if (!orgStore.activeOrganization) return;
          try {
            await removeMember.submit({
              organization: orgStore.activeOrganization,
              user: row.user,
            });
            toast.success(__("Member removed"));
            members.reload();
          } catch {
            toast.error(__("Could not remove member"));
          }
        },
      },
    ],
  });
}

watch(projectOptions, (opts) => {
  if (opts.length === 1) {
    newProject.value = opts[0].value;
  }
});

function reloadMemberData() {
  if (needsWorkspaceSetup.value || !orgStore.activeOrganization) return;
  members.reload();
  projects.reload();
}

watch(
  () => [orgStore.workspace.fetched, orgStore.activeOrganization] as const,
  ([fetched, org]) => {
    if (!fetched) return;
    if (!org && !props.embedded && orgStore.canAccessOrganisationsNav) {
      router.replace({ name: "Organizations" });
      return;
    }
    reloadMemberData();
  },
  { immediate: true }
);
</script>
