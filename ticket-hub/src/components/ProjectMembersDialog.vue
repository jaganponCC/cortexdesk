<script setup lang="ts">
import { computed, ref, watch } from "vue";
import { frappeCall } from "@/api/frappe";
import IconActionButton from "@/components/IconActionButton.vue";
import { useOrgAccess } from "@/composables/useOrgAccess";
import { memberRoleLabel } from "@/utils/memberRoles";
import { useWorkspaceStore } from "@/stores/workspace";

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

interface ProjectDetail {
  name?: string;
  project_name?: string;
  cc_organization?: string;
  members?: ProjectMemberRow[];
}

const props = defineProps<{
  projectName: string | null;
}>();

const open = defineModel<boolean>({ required: true });

const ws = useWorkspaceStore();
const access = useOrgAccess();

const loading = ref(false);
const saving = ref(false);
const error = ref<string | null>(null);
const projectDetail = ref<ProjectDetail | null>(null);
const orgMembers = ref<OrgMemberRow[]>([]);
const newUser = ref("");
const removeTarget = ref<ProjectMemberRow | null>(null);

const canManage = computed(
  () => ws.isInWorkspace && access.canManageProjects.value
);

const dialogTitle = computed(() => {
  const name = projectDetail.value?.project_name || props.projectName || "";
  const prefix = canManage.value ? "Manage project" : "Project team";
  return name ? `${prefix} — ${name}` : prefix;
});

const addableUserOptions = computed(() => {
  const onProject = new Set(
    (projectDetail.value?.members || []).map((m) => m.user)
  );
  return orgMembers.value
    .filter((m) => m.user && !onProject.has(m.user) && m.active)
    .map((m) => ({
      title: `${m.email || m.user} (${memberRoleLabel(m.member_role)})`,
      value: m.user,
    }));
});

async function reload() {
  if (!props.projectName) return;
  loading.value = true;
  error.value = null;
  try {
    const [detail, members] = await Promise.all([
      frappeCall<ProjectDetail>("helpdesk.api.tenant.get_project", {
        project: props.projectName,
      }),
      ws.activeOrganization
        ? frappeCall<OrgMemberRow[]>("helpdesk.api.tenant.list_members", {
            organization: ws.activeOrganization,
          })
        : Promise.resolve([] as OrgMemberRow[]),
    ]);
    projectDetail.value = detail;
    orgMembers.value = members;
  } catch (e) {
    error.value = e instanceof Error ? e.message : "Failed to load members";
  } finally {
    loading.value = false;
  }
}

watch(
  () => [open.value, props.projectName] as const,
  ([isOpen, project]) => {
    if (isOpen && project) {
      newUser.value = "";
      removeTarget.value = null;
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
  saving.value = true;
  error.value = null;
  try {
    await frappeCall("helpdesk.api.tenant.add_project_member", {
      project: props.projectName,
      user: newUser.value,
    });
    newUser.value = "";
    await reload();
  } catch (e) {
    error.value = e instanceof Error ? e.message : "Could not add member";
  } finally {
    saving.value = false;
  }
}

async function updateMemberActive(user: string, active: boolean) {
  if (!props.projectName) return;
  saving.value = true;
  error.value = null;
  try {
    await frappeCall("helpdesk.api.tenant.update_project_member", {
      project: props.projectName,
      user,
      active: active ? 1 : 0,
    });
    await reload();
  } catch (e) {
    error.value = e instanceof Error ? e.message : "Could not update member";
  } finally {
    saving.value = false;
  }
}

async function confirmRemove() {
  if (!props.projectName || !removeTarget.value) return;
  const member = removeTarget.value;
  saving.value = true;
  error.value = null;
  try {
    await frappeCall("helpdesk.api.tenant.remove_project_member", {
      project: props.projectName,
      user: member.user,
    });
    removeTarget.value = null;
    await reload();
  } catch (e) {
    error.value = e instanceof Error ? e.message : "Could not remove member";
  } finally {
    saving.value = false;
  }
}
</script>

<template>
  <v-dialog v-model="open" max-width="720" scrollable>
    <v-card>
      <v-card-title class="text-h6">{{ dialogTitle }}</v-card-title>
      <v-divider />

      <v-card-text>
        <v-alert
          v-if="error"
          type="error"
          variant="tonal"
          :text="error"
          class="mb-4"
        />

        <div class="text-body-2 text-medium-emphasis mb-4">
          <div>
            <span class="text-disabled">Organisation ID:</span>
            {{ projectDetail?.cc_organization || "—" }}
          </div>
          <div>
            <span class="text-disabled">Project ID:</span>
            {{ projectDetail?.name || "—" }}
          </div>
        </div>

        <v-card
          v-if="canManage"
          variant="outlined"
          class="pa-4 mb-4"
        >
          <div class="text-subtitle-2 font-weight-bold mb-1">Add member</div>
          <p class="text-body-2 text-medium-emphasis mb-3">
            Roles are set on the Members page. Users must be organisation members first.
          </p>
          <v-select
            v-model="newUser"
            :items="addableUserOptions"
            item-title="title"
            item-value="value"
            label="User"
            density="compact"
            :disabled="!addableUserOptions.length"
            class="mb-3"
          />
          <v-btn
            color="primary"
            :loading="saving"
            :disabled="!newUser"
            @click="submitAddMember"
          >
            Add to project
          </v-btn>
          <p
            v-if="!addableUserOptions.length"
            class="text-body-2 text-medium-emphasis mt-3 mb-0"
          >
            No organisation users available. Add users on the Members page first, then assign them here.
          </p>
        </v-card>

        <div v-if="loading" class="text-body-2 text-medium-emphasis py-4">
          Loading members…
        </div>
        <p
          v-else-if="!projectDetail?.members?.length"
          class="text-body-2 text-medium-emphasis"
        >
          No members on this project yet.
        </p>
        <v-list v-else lines="two" class="pa-0">
          <v-list-item
            v-for="member in projectDetail.members"
            :key="member.user"
            class="border rounded mb-2"
          >
            <v-list-item-title>{{ member.email || member.user }}</v-list-item-title>
            <v-list-item-subtitle>
              {{ member.user }} · {{ memberRoleLabel(member.member_role) }}
              <span v-if="!member.active"> — Inactive</span>
            </v-list-item-subtitle>

            <template v-if="canManage" #append>
              <div class="d-flex align-center gap-2">
                <v-switch
                  :model-value="!!member.active"
                  label="Active"
                  color="primary"
                  density="compact"
                  hide-details
                  :disabled="saving"
                  @update:model-value="(v) => updateMemberActive(member.user, !!v)"
                />
                <IconActionButton
                  label="Remove member"
                  icon="mdi-account-remove-outline"
                  variant="outlined"
                  color="error"
                  :disabled="saving"
                  @click="removeTarget = member"
                />
              </div>
            </template>
          </v-list-item>
        </v-list>
      </v-card-text>

      <v-divider />
      <v-card-actions>
        <v-spacer />
        <v-btn variant="text" @click="open = false">Close</v-btn>
      </v-card-actions>
    </v-card>
  </v-dialog>

  <v-dialog :model-value="!!removeTarget" max-width="420" @update:model-value="(v) => !v && (removeTarget = null)">
    <v-card>
      <v-card-title>Remove member</v-card-title>
      <v-card-text>
        Remove {{ removeTarget?.email || removeTarget?.user }} from this project?
      </v-card-text>
      <v-card-actions>
        <v-spacer />
        <v-btn variant="text" @click="removeTarget = null">Cancel</v-btn>
        <v-btn color="error" :loading="saving" @click="confirmRemove">Remove</v-btn>
      </v-card-actions>
    </v-card>
  </v-dialog>
</template>
