<template>
  <Dialog
    v-model="open"
    :options="{ size: '2xl', title: dialogTitle }"
  >
    <template #body-content>
      <div class="space-y-4 p-1">
        <div class="rounded-md border border-outline-gray-2 bg-surface-gray-1 p-3 text-p-sm text-ink-gray-7 space-y-1">
          <div>
            <span class="text-ink-gray-5">{{ __("Organisation ID") }}:</span>
            <span class="font-medium text-ink-gray-9 ms-1">{{ projectDetail.data?.cc_organization || "—" }}</span>
          </div>
          <div>
            <span class="text-ink-gray-5">{{ __("Project ID") }}:</span>
            <span class="font-medium text-ink-gray-9 ms-1">{{ projectDetail.data?.name || "—" }}</span>
          </div>
        </div>

        <div
          v-if="canManage"
          class="rounded-lg border border-outline-gray-2 bg-surface-gray-1 p-4 space-y-3"
        >
          <div class="text-sm font-medium text-ink-gray-8">{{ __("Add member") }}</div>
          <p class="text-p-xs text-ink-gray-6">
            {{ __("Roles are set on the Members page. Users must be organisation members first.") }}
          </p>
          <FormControl
            v-model="newUser"
            :label="__('User')"
            type="select"
            :options="addableUserOptions"
          />
          <Button
            class="w-fit"
            :label="__('Add to project')"
            theme="gray"
            variant="solid"
            :loading="addMember.loading"
            :disabled="!newUser"
            @click="submitAddMember"
          />
          <p v-if="!addableUserOptions.length" class="text-p-xs text-ink-gray-6">
            {{
              __(
                "No organisation users available. Add users on the Members page first, then assign them here."
              )
            }}
          </p>
        </div>

        <div v-if="projectDetail.loading" class="text-p-sm text-ink-gray-6">
          {{ __("Loading members…") }}
        </div>
        <p
          v-else-if="!projectDetail.data?.members?.length"
          class="text-p-sm text-ink-gray-6"
        >
          {{ __("No members on this project yet.") }}
        </p>
        <ul v-else class="space-y-2">
          <li
            v-for="member in projectDetail.data.members"
            :key="member.user"
            class="flex flex-wrap items-center justify-between gap-2 rounded border border-outline-gray-2 bg-surface-white px-3 py-2"
          >
            <div class="min-w-0">
              <div class="text-sm font-medium text-ink-gray-9 truncate">
                {{ member.email || member.user }}
              </div>
              <div class="text-p-xs text-ink-gray-5">
                {{ member.user }} · {{ memberRoleLabel(member.member_role) }}
              </div>
            </div>
            <div v-if="canManage" class="flex flex-wrap items-center gap-2">
              <FormControl
                :model-value="!!member.active"
                type="checkbox"
                :label="__('Active')"
                @update:model-value="(value) => updateMemberActive(member.user, value)"
              />
              <Button
                :label="__('Remove')"
                theme="gray"
                variant="outline"
                @click="confirmRemove(member)"
              />
            </div>
            <div v-else class="text-p-sm text-ink-gray-6">
              {{ memberRoleLabel(member.member_role) }}
              <span v-if="!member.active"> — {{ __("Inactive") }}</span>
            </div>
          </li>
        </ul>
      </div>
    </template>
  </Dialog>
</template>

<script setup lang="ts">
import { memberRoleLabel } from "@/utils/memberRoles";
import { useOrganizationStore } from "@/stores/organization";
import { __ } from "@/translation";
import { globalStore } from "@/stores/globalStore";
import { Button, createResource, Dialog, FormControl, toast } from "frappe-ui";
import { computed, ref, watch } from "vue";

interface ProjectMemberRow {
  user: string;
  email?: string;
  member_role: string;
  active: number;
}

interface OrgMemberRow {
  user: string;
  email?: string;
  member_role?: string;
  active?: number;
}

const props = defineProps<{
  projectName: string | null;
}>();

const open = defineModel<boolean>({ required: true });

const orgStore = useOrganizationStore();
const { $dialog } = globalStore();

const newUser = ref("");

const canManage = computed(
  () =>
    orgStore.isInWorkspace &&
    !!orgStore.workspace.data?.can_manage_projects
);

const projectDetail = createResource({
  url: "helpdesk.api.tenant.get_project",
  makeParams: () => ({ project: props.projectName }),
  auto: false,
});

const orgMembers = createResource({
  url: "helpdesk.api.tenant.list_members",
  makeParams: () => ({ organization: orgStore.activeOrganization }),
  auto: false,
});

const addMember = createResource({
  url: "helpdesk.api.tenant.add_project_member",
  auto: false,
});

const removeMember = createResource({
  url: "helpdesk.api.tenant.remove_project_member",
  auto: false,
});

const updateMember = createResource({
  url: "helpdesk.api.tenant.update_project_member",
  auto: false,
});

const dialogTitle = computed(() => {
  const name = projectDetail.data?.project_name || props.projectName || "";
  const prefix = canManage.value ? __("Manage project") : __("Project team");
  return name ? `${prefix} — ${name}` : prefix;
});

const addableUserOptions = computed(() => {
  const onProject = new Set(
    (projectDetail.data?.members as ProjectMemberRow[] | undefined)?.map((m) => m.user) || []
  );
  return (orgMembers.data as OrgMemberRow[] | undefined)
    ?.filter((m) => m.user && !onProject.has(m.user) && m.active)
    .map((m) => ({
      label: `${m.email || m.user} (${memberRoleLabel(m.member_role)})`,
      value: m.user,
    })) || [];
});

function reload() {
  if (!props.projectName) return;
  projectDetail.reload();
  if (orgStore.activeOrganization) {
    orgMembers.reload();
  }
}

watch(
  () => [open.value, props.projectName] as const,
  ([isOpen, project]) => {
    if (isOpen && project) {
      newUser.value = "";
      reload();
    }
  }
);

watch(addableUserOptions, (opts) => {
  if (opts.length === 1 && !newUser.value) {
    newUser.value = opts[0].value;
  }
});

async function submitAddMember() {
  if (!props.projectName || !newUser.value) return;
  try {
    await addMember.submit({
      project: props.projectName,
      user: newUser.value,
    });
    toast.success(__("Member added"));
    newUser.value = "";
    reload();
  } catch {
    toast.error(__("Could not add member"));
  }
}

async function updateMemberActive(user: string, active: boolean) {
  if (!props.projectName) return;
  try {
    await updateMember.submit({
      project: props.projectName,
      user,
      active: active ? 1 : 0,
    });
    reload();
  } catch {
    toast.error(__("Could not update member"));
  }
}

function confirmRemove(member: ProjectMemberRow) {
  $dialog({
    title: __("Remove member"),
    message: __("Remove {0} from this project?", [member.email || member.user]),
    actions: [
      {
        label: __("Remove"),
        theme: "red",
        variant: "solid",
        async onClick({ close }: { close: () => void }) {
          close();
          if (!props.projectName) return;
          try {
            await removeMember.submit({ project: props.projectName, user: member.user });
            toast.success(__("Member removed"));
            reload();
          } catch {
            toast.error(__("Could not remove member"));
          }
        },
      },
    ],
  });
}
</script>
