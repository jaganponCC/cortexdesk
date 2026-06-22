<script setup lang="ts">
import { computed, onMounted, reactive, ref } from "vue";
import DiscardConfirmDialog from "@/components/DiscardConfirmDialog.vue";
import MemberProfileDialog from "@/components/MemberProfileDialog.vue";
import PhoneField from "@/components/PhoneField.vue";
import UserAvatar from "@/components/UserAvatar.vue";
import IconActionButton from "@/components/IconActionButton.vue";
import { getSettingsHelp } from "@/utils/settingsHelp";
import {
  DEFAULT_MEMBER_ROLE,
  memberRoleLabel,
  memberRoleOptions,
  type MemberRoleValue,
} from "@/utils/memberRoles";
import { useDiscardFormGuard, valuesDiffer } from "@/composables/useDiscardFormGuard";
import { useMemberRolesStore } from "@/stores/memberRoles";
import { useMemberProfileFieldsStore } from "@/stores/memberProfileFields";
import { useOrgAccess } from "@/composables/useOrgAccess";
import { useSaveAction } from "@/composables/useSaveAction";
import { useMembersStore } from "@/stores/members";
import { useProjectsStore } from "@/stores/projects";
import { useWorkspaceStore } from "@/stores/workspace";
import { emailRule, minLengthRule, requiredRule, validateFormRef } from "@/utils/formRules";

const ws = useWorkspaceStore();
const access = useOrgAccess();
const members = useMembersStore();
const memberRoles = useMemberRolesStore();
const memberProfileFields = useMemberProfileFieldsStore();
const projects = useProjectsStore();
const { run } = useSaveAction();

const createFormRef = ref<{ validate: () => Promise<{ valid: boolean }> } | null>(null);
const passwordFormRef = ref<{ validate: () => Promise<{ valid: boolean }> } | null>(null);

const roleItems = computed(() => {
  if (memberRoles.pickerRows.length) {
    return memberRoles.pickerRows.map((r) => ({
      title: r.role_name,
      value: r.name,
    }));
  }
  return memberRoleOptions().map((r) => ({ title: r.title, value: r.value }));
});

function emptyCreateForm() {
  const profile: Record<string, string> = {};
  for (const field of memberProfileFields.pickerRows.filter((f) => f.show_on_create)) {
    profile[field.fieldname] = "";
  }
  return {
    email: "",
    firstName: "",
    phoneCountryCode: "+64",
    phoneExtension: "",
    phoneNumber: "",
    role: memberRoles.pickerRows[0]?.name || DEFAULT_MEMBER_ROLE,
    password: "admin",
    project: "",
    memberProfile: profile,
  };
}

const createDialogOpen = ref(false);
const createForm = reactive(emptyCreateForm());
const createBaseline = ref(emptyCreateForm());

const passwordDialog = ref(false);
const passwordUser = ref("");
const resetPassword = ref("");

const profileDialogOpen = ref(false);
const profileDialogUser = ref("");
const removeTarget = ref<{ user: string; email?: string } | null>(null);

const canManage = computed(() => ws.isInWorkspace && access.canManageMembers.value);
const membersHelp = getSettingsHelp("/members");

const createProfileFields = computed(() =>
  memberProfileFields.pickerRows.filter((f) => f.show_on_create)
);

const listProfileFields = computed(() =>
  memberProfileFields.pickerRows.filter((f) => f.show_in_list)
);

const tableHeaders = computed(() => {
  const base = [
    { title: "", key: "avatar", sortable: false, width: 56 },
    { title: "User", key: "user" },
    { title: "Email", key: "email" },
    { title: "Phone", key: "phone" },
    { title: "Sex", key: "gender" },
  ];
  for (const field of listProfileFields.value) {
    base.push({ title: field.label, key: field.fieldname });
  }
  base.push(
    { title: "Role", key: "member_role" },
    { title: "Active", key: "active" },
    { title: "Actions", key: "actions", sortable: false }
  );
  return base;
});

const projectItems = computed(() =>
  projects.rows.map((p) => ({ title: p.project_name, value: p.name }))
);

const emailRules = [emailRule()];
const firstNameRules = [requiredRule("First name")];
const passwordRules = [requiredRule("Password"), minLengthRule("Password", 4)];
const resetPasswordRules = [requiredRule("New password"), minLengthRule("New password", 4)];

const {
  showDiscardConfirm,
  requestClose,
  confirmDiscard,
  cancelDiscard,
  closeWithoutConfirm,
} = useDiscardFormGuard(() => valuesDiffer(createForm, createBaseline.value));

onMounted(async () => {
  await ws.fetchContext();
  if (ws.isInWorkspace) {
    await Promise.all([
      members.fetch(),
      projects.fetch(),
      memberRoles.fetchForPicker(),
      memberProfileFields.fetchForPicker(),
    ]);
  }
});

function resetCreateForm() {
  Object.assign(createForm, emptyCreateForm());
  createBaseline.value = emptyCreateForm();
  createFormRef.value?.resetValidation?.();
}

function openCreateDialog() {
  resetCreateForm();
  createDialogOpen.value = true;
}

function closeCreateDialog() {
  requestClose(() => {
    createDialogOpen.value = false;
    resetCreateForm();
  });
}

async function createUser() {
  if (!(await validateFormRef(createFormRef.value))) return;

  const email = createForm.email.trim();
  const firstName = createForm.firstName.trim();
  const roleValue = createForm.role;
  const usesCustomRoles = memberRoles.pickerRows.length > 0;
  const payload = usesCustomRoles
    ? { cc_member_role: roleValue }
    : { member_role: roleValue as MemberRoleValue };
  const ok = await run(
    () =>
      members.createMember({
        email,
        first_name: firstName,
        phone_country_code: createForm.phoneCountryCode,
        phone_extension: createForm.phoneExtension.trim() || undefined,
        phone_number: createForm.phoneNumber.trim() || undefined,
        password: createForm.password,
        project: createForm.project || undefined,
        member_profile: Object.fromEntries(
          Object.entries(createForm.memberProfile).filter(([, v]) => String(v || "").trim())
        ),
        ...payload,
      }),
    {
      success: `User ${email} created`,
    }
  );
  if (ok === null) return;

  await closeWithoutConfirm(() => {
    createDialogOpen.value = false;
    resetCreateForm();
  });
}

function openPassword(user: string) {
  passwordUser.value = user;
  resetPassword.value = "";
  passwordDialog.value = true;
}

async function savePassword() {
  if (!(await validateFormRef(passwordFormRef.value))) return;
  const ok = await run(
    () => members.resetPassword(passwordUser.value, resetPassword.value),
    { success: `Password updated for ${passwordUser.value}` }
  );
  if (ok !== null) passwordDialog.value = false;
}

async function updateMemberRole(user: string, roleValue: string) {
  const usesCustomRoles = memberRoles.pickerRows.length > 0;
  const patch = usesCustomRoles
    ? { cc_member_role: roleValue }
    : { member_role: roleValue as MemberRoleValue };
  await run(() => members.updateMember(user, patch), {
    success: `Updated role for ${user}`,
  });
}

async function updateMemberActive(user: string, active: boolean) {
  await run(() => members.updateMember(user, { active }), {
    success: `${user} ${active ? "activated" : "deactivated"}`,
  });
}

function openRemoveMember(item: { user: string; email?: string }) {
  removeTarget.value = { user: item.user, email: item.email };
}

async function confirmRemoveMember() {
  if (!removeTarget.value) return;
  const { user } = removeTarget.value;
  const ok = await run(() => members.removeMember(user), {
    success: `${user} removed from organisation`,
  });
  if (ok !== null) removeTarget.value = null;
}

function openProfile(user: string) {
  profileDialogUser.value = user;
  profileDialogOpen.value = true;
}
</script>

<template>
  <v-card class="gitlab-issue-list">
    <div class="gitlab-issue-list__header">
      <div class="gitlab-issue-list__heading">
        <h1 class="gitlab-issue-list__title">Members</h1>
        <span v-if="!members.loading" class="gitlab-issue-list__count">
          {{ members.rows.length }}
        </span>
      </div>
      <v-btn
        v-if="canManage"
        color="primary"
        size="small"
        prepend-icon="mdi-plus"
        @click="openCreateDialog"
      >
        Create user
      </v-btn>
    </div>

    <div v-if="membersHelp" class="gitlab-issue-list__intro">
      <v-alert type="info" variant="tonal" class="mb-0 ar-info-banner settings-page-intro">
        <div class="font-weight-medium mb-1">{{ membersHelp.title }}</div>
        <div class="text-body-2">{{ membersHelp.summary }}</div>
        <div v-if="membersHelp.example" class="text-body-2 mt-2">
          <span class="font-italic">Example:</span> {{ membersHelp.example }}
        </div>
      </v-alert>
    </div>

    <v-alert
      v-if="!ws.isInWorkspace"
      type="info"
      variant="tonal"
      text="Enter a workspace before managing members."
      class="gitlab-issue-list__intro mb-0"
    />

    <v-alert
      v-if="members.error"
      type="error"
      variant="tonal"
      :text="members.error"
      class="gitlab-issue-list__intro mb-0"
    />

    <SearchableDataTable
      :items="members.rows"
      :loading="members.loading"
      density="compact"
      item-value="user"
      :headers="tableHeaders"
      hide-column-picker
      full-width-search
      search-label=""
      search-placeholder="Search members..."
      class="ticket-data-table"
      aria-label="Members list"
    >
      <template #item.avatar="{ item }">
        <UserAvatar
          :image="item.user_image"
          :name="item.full_name || item.user"
          :email="item.email"
          :size="32"
          class="ar-avatar"
        />
      </template>

      <template #item.user="{ item }">
        <div class="py-1">
          <div class="font-weight-medium">{{ item.full_name || item.user }}</div>
          <div v-if="item.full_name" class="text-caption text-medium-emphasis">{{ item.user }}</div>
        </div>
      </template>

      <template #item.gender="{ item }">
        {{ item.gender || "—" }}
      </template>

      <template
        v-for="field in listProfileFields"
        #[`item.${field.fieldname}`]="{ item }"
        :key="field.fieldname"
      >
        {{ (item[field.fieldname] as string) || (item.member_profile?.[field.fieldname]) || "—" }}
      </template>

      <template #item.member_role="{ item }">
        <v-select
          v-if="canManage"
          :model-value="item.cc_member_role || item.member_role"
          :items="roleItems"
          density="compact"
          hide-details
          variant="outlined"
          style="max-width: 180px"
          @update:model-value="updateMemberRole(item.user, $event)"
        />
        <span v-else class="ar-org-pill">
          {{ item.role_label || memberRoleLabel(item.member_role) }}
        </span>
      </template>

      <template #item.active="{ item }">
        <v-switch
          v-if="canManage"
          :model-value="!!item.active"
          density="compact"
          hide-details
          color="primary"
          @update:model-value="updateMemberActive(item.user, $event)"
        />
        <span v-else>{{ item.active ? "Yes" : "No" }}</span>
      </template>

      <template #item.actions="{ item }">
        <div v-if="canManage" class="d-flex align-center gap-1">
          <IconActionButton
            label="Edit profile"
            icon="mdi-account-edit-outline"
            @click="openProfile(item.user)"
          />
          <IconActionButton
            label="Reset password"
            icon="mdi-lock-reset"
            @click="openPassword(item.user)"
          />
          <IconActionButton
            label="Remove member"
            icon="mdi-account-remove-outline"
            color="error"
            @click="openRemoveMember(item)"
          />
        </div>
      </template>

      <template #no-data>
        <div class="text-center pa-8 text-medium-emphasis">No users found.</div>
      </template>
    </SearchableDataTable>

    <v-dialog
      :model-value="createDialogOpen"
      max-width="720"
      scrollable
      @update:model-value="(v) => (v ? (createDialogOpen = true) : closeCreateDialog())"
    >
      <v-card>
        <v-card-title>Create user</v-card-title>
        <v-card-text>
          <v-form ref="createFormRef" @submit.prevent="createUser">
            <v-row dense>
              <v-col cols="12" md="6">
                <v-text-field
                  v-model="createForm.email"
                  label="Email"
                  type="email"
                  density="compact"
                  :rules="emailRules"
                />
              </v-col>
              <v-col cols="12" md="6">
                <v-text-field
                  v-model="createForm.firstName"
                  label="First name"
                  density="compact"
                  :rules="firstNameRules"
                />
              </v-col>
              <v-col cols="12">
                <PhoneField
                  v-model:country-code="createForm.phoneCountryCode"
                  v-model:extension="createForm.phoneExtension"
                  v-model:number="createForm.phoneNumber"
                  label="Phone (optional)"
                />
              </v-col>
              <v-col
                v-for="field in createProfileFields"
                :key="field.fieldname"
                cols="12"
                md="6"
              >
                <v-select
                  v-if="field.fieldtype === 'Select'"
                  v-model="createForm.memberProfile[field.fieldname]"
                  :items="field.option_list || []"
                  :label="field.label"
                  density="compact"
                  clearable
                />
                <v-textarea
                  v-else-if="field.fieldtype === 'Text'"
                  v-model="createForm.memberProfile[field.fieldname]"
                  :label="field.label"
                  density="compact"
                  rows="2"
                />
                <v-text-field
                  v-else
                  v-model="createForm.memberProfile[field.fieldname]"
                  :label="field.label"
                  density="compact"
                />
              </v-col>
              <v-col cols="12" md="4">
                <v-select
                  v-model="createForm.role"
                  :items="roleItems"
                  label="Role"
                  density="compact"
                />
              </v-col>
              <v-col cols="12" md="4">
                <v-select
                  v-model="createForm.project"
                  :items="projectItems"
                  label="Project (optional)"
                  density="compact"
                  clearable
                />
              </v-col>
              <v-col cols="12" md="4">
                <v-text-field
                  v-model="createForm.password"
                  label="Password"
                  type="password"
                  density="compact"
                  :rules="passwordRules"
                />
              </v-col>
            </v-row>
          </v-form>
        </v-card-text>
        <v-card-actions>
          <v-spacer />
          <v-btn variant="text" @click="closeCreateDialog">Cancel</v-btn>
          <v-btn color="primary" :loading="members.saving" @click="createUser">Create user</v-btn>
        </v-card-actions>
      </v-card>
    </v-dialog>

    <DiscardConfirmDialog
      v-model="showDiscardConfirm"
      @confirm="confirmDiscard"
      @cancel="cancelDiscard"
    />

    <v-dialog v-model="passwordDialog" max-width="420">
      <v-card>
        <v-card-title>Reset password</v-card-title>
        <v-card-text>
          <p class="text-body-2 mb-3">User: {{ passwordUser }}</p>
          <v-form ref="passwordFormRef" @submit.prevent="savePassword">
            <v-text-field
              v-model="resetPassword"
              label="New password"
              type="password"
              density="compact"
              :rules="resetPasswordRules"
            />
          </v-form>
        </v-card-text>
        <v-card-actions>
          <v-spacer />
          <v-btn variant="text" @click="passwordDialog = false">Cancel</v-btn>
          <v-btn color="primary" :loading="members.saving" @click="savePassword">Save</v-btn>
        </v-card-actions>
      </v-card>
    </v-dialog>

    <MemberProfileDialog
      v-if="ws.activeOrganization"
      v-model="profileDialogOpen"
      :organization="ws.activeOrganization"
      :user="profileDialogUser"
      :editable="canManage"
      @saved="members.fetch()"
    />

    <v-dialog
      :model-value="!!removeTarget"
      max-width="420"
      @update:model-value="(v) => !v && (removeTarget = null)"
    >
      <v-card>
        <v-card-title>Remove member?</v-card-title>
        <v-card-text>
          Are you sure you want to remove
          <strong>{{ removeTarget?.email || removeTarget?.user }}</strong>
          from this organisation? This cannot be undone.
        </v-card-text>
        <v-card-actions>
          <v-spacer />
          <v-btn variant="text" @click="removeTarget = null">Cancel</v-btn>
          <v-btn color="error" :loading="members.saving" @click="confirmRemoveMember">
            Remove
          </v-btn>
        </v-card-actions>
      </v-card>
    </v-dialog>
  </v-card>
</template>
