<script setup lang="ts">
import { computed, onMounted, reactive, ref } from "vue";
import { useRouter } from "vue-router";
import DiscardConfirmDialog from "@/components/DiscardConfirmDialog.vue";
import PhoneField from "@/components/PhoneField.vue";
import { useDiscardFormGuard, valuesDiffer } from "@/composables/useDiscardFormGuard";
import { useSaveAction } from "@/composables/useSaveAction";
import { emptyOrganizationProfile } from "@/stores/organizationProfile";
import { useWorkspaceStore } from "@/stores/workspace";
import { requiredRule } from "@/utils/formRules";
import { defaultPhoneModel, displayPhone } from "@/utils/phoneCountries";

const ws = useWorkspaceStore();
const router = useRouter();
const { run } = useSaveAction();
const createDialogOpen = ref(false);
const createFormRef = ref<{ validate: () => Promise<{ valid: boolean }> } | null>(null);
const archiveTarget = ref<{ name: string; organization_name: string; action: "archive" | "delete" } | null>(null);
const createForm = reactive(emptyOrganizationProfile());
const createBaseline = ref(emptyOrganizationProfile());
const createPhoneCountryCode = ref(defaultPhoneModel().countryCode);
const createPhoneExtension = ref("");
const createPhoneNumber = ref("");

const {
  showDiscardConfirm,
  requestClose,
  confirmDiscard,
  cancelDiscard,
  closeWithoutConfirm,
} = useDiscardFormGuard(() => valuesDiffer(createForm, createBaseline.value));

const canManageOrgs = computed(() => ws.canAccessOrganisationsNav);
const nameRules = [requiredRule("Organisation name")];
const slugRules = [requiredRule("Slug")];

onMounted(() => ws.fetchContext());

function resetCreateForm() {
  Object.assign(createForm, emptyOrganizationProfile());
  createBaseline.value = emptyOrganizationProfile();
  createPhoneCountryCode.value = defaultPhoneModel().countryCode;
  createPhoneExtension.value = "";
  createPhoneNumber.value = "";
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

async function submitCreate() {
  if (!(await createFormRef.value?.validate?.())) return;
  createForm.invoicing_contact_phone = displayPhone(
    createPhoneCountryCode.value,
    createPhoneExtension.value,
    createPhoneNumber.value
  );
  const ok = await run(
    () =>
      ws.createOrganization(
        createForm.organization_name?.trim() || "",
        createForm.slug?.trim() || "",
        { ...createForm }
      ),
    { success: `Organisation "${createForm.organization_name}" created` }
  );
  if (ok === null) return;
  await closeWithoutConfirm(() => {
    createDialogOpen.value = false;
    resetCreateForm();
  });
}

async function removeOrg() {
  if (!archiveTarget.value) return;
  const target = archiveTarget.value;
  const action =
    target.action === "archive"
      ? () => ws.archiveOrganization(target.name)
      : () => ws.permanentlyDeleteOrganization(target.name);
  const ok = await run(action, {
    success:
      target.action === "archive"
        ? `Organisation "${target.organization_name}" archived`
        : `Organisation "${target.organization_name}" deleted permanently`,
  });
  if (ok !== null) archiveTarget.value = null;
}
</script>

<template>
  <div>
    <header class="ar-toolbar-row mb-4">
      <div>
        <h1 class="ar-page-title">Workspace</h1>
        <p class="ar-page-subtitle">Select an organisation workspace.</p>
      </div>
      <div class="d-flex ar-toolbar-row__actions ar-inline-gap">
        <v-btn
          v-if="canManageOrgs"
          variant="outlined"
          class="ar-btn-secondary"
          prepend-icon="mdi-archive-outline"
          @click="router.push({ name: 'archive' })"
        >
          Archive
        </v-btn>
        <v-btn
          v-if="ws.canAccessOrganisationsNav"
          color="primary"
          class="ms-3"
          prepend-icon="mdi-plus"
          @click="openCreateDialog"
        >
          New organisation
        </v-btn>
      </div>
    </header>

    <v-alert v-if="ws.error" type="error" variant="tonal" :text="ws.error" class="mb-4" />

    <v-skeleton-loader v-if="ws.loading && !ws.switchableOrgs.length" type="card@3" />

    <v-row v-else>
      <v-col v-for="org in ws.switchableOrgs" :key="org.name" cols="12" sm="6" md="4">
        <div class="ar-org-card">
          <div class="d-flex align-start gap-3 mb-4">
            <div class="ar-org-card__logo">
              <v-img v-if="org.logo" :src="org.logo" :alt="org.organization_name" cover />
              <v-icon v-else icon="mdi-domain" color="#4b5563" />
            </div>
            <div class="min-width-0">
              <div class="ar-org-card__name text-truncate">{{ org.organization_name }}</div>
              <div class="ar-org-card__meta text-truncate">{{ org.name }}</div>
            </div>
          </div>
          <div class="ar-org-card__actions">
            <v-btn
              v-if="ws.context?.session_organization === org.name"
              variant="outlined"
              class="ar-btn-secondary ar-org-card__enter"
              disabled
            >
              Current workspace
            </v-btn>
            <v-btn
              v-else
              color="primary"
              class="ar-org-card__enter"
              :loading="ws.loading"
              @click="ws.enterWorkspace(org.name)"
            >
              Enter workspace
            </v-btn>
            <v-menu v-if="canManageOrgs" location="bottom end" class="ms-3 flex-shrink-0">
              <template #activator="{ props: menuProps }">
                <v-btn
                  v-bind="menuProps"
                  icon
                  variant="outlined"
                  color="error"
                  size="small"
                  class="ar-org-card__remove"
                  aria-label="Remove organisation"
                >
                  <v-icon icon="mdi-delete-outline" />
                </v-btn>
              </template>
              <v-list density="compact">
                <v-list-item
                  prepend-icon="mdi-archive-outline"
                  title="Archive"
                  @click="archiveTarget = { name: org.name, organization_name: org.organization_name, action: 'archive' }"
                />
                <v-list-item
                  prepend-icon="mdi-delete-outline"
                  title="Delete permanently"
                  base-color="error"
                  @click="archiveTarget = { name: org.name, organization_name: org.organization_name, action: 'delete' }"
                />
              </v-list>
            </v-menu>
          </div>
        </div>
      </v-col>
    </v-row>

    <p v-if="!ws.loading && !ws.switchableOrgs.length" class="ar-page-subtitle">
      No organisations available for your account.
    </p>
  </div>

  <v-dialog
    :model-value="createDialogOpen"
    max-width="720"
    scrollable
    @update:model-value="(v) => (v ? (createDialogOpen = true) : closeCreateDialog())"
  >
    <v-card>
      <v-card-title>New organisation</v-card-title>
      <v-card-text>
        <v-form ref="createFormRef" @submit.prevent="submitCreate">
          <v-row dense>
            <v-col cols="12" md="6">
              <v-text-field
                v-model="createForm.organization_name"
                label="Organisation name"
                density="compact"
                :rules="nameRules"
              />
            </v-col>
            <v-col cols="12" md="6">
              <v-text-field
                v-model="createForm.slug"
                label="Slug"
                density="compact"
                :rules="slugRules"
              />
            </v-col>
            <v-col cols="12">
              <v-textarea
                v-model="createForm.company_address"
                label="Company address"
                rows="2"
                density="compact"
                auto-grow
              />
            </v-col>
            <v-col cols="12">
              <v-textarea
                v-model="createForm.billing_address"
                label="Billing address"
                rows="2"
                density="compact"
                auto-grow
              />
            </v-col>
            <v-col cols="12" md="4">
              <v-text-field
                v-model="createForm.organization_registration_number"
                label="Organisation registration number"
                density="compact"
              />
            </v-col>
            <v-col cols="12" md="4">
              <v-text-field v-model="createForm.nzbn" label="NZBN" density="compact" />
            </v-col>
            <v-col cols="12" md="4">
              <v-text-field v-model="createForm.gst_number" label="GST number" density="compact" />
            </v-col>
            <v-col cols="12" md="4">
              <v-text-field
                v-model="createForm.invoicing_contact_name"
                label="Invoicing contact name"
                density="compact"
              />
            </v-col>
            <v-col cols="12" md="4">
              <v-text-field
                v-model="createForm.invoicing_contact_email"
                label="Invoicing contact email"
                type="email"
                density="compact"
              />
            </v-col>
            <v-col cols="12">
              <PhoneField
                v-model:country-code="createPhoneCountryCode"
                v-model:extension="createPhoneExtension"
                v-model:number="createPhoneNumber"
                label="Invoicing contact phone"
              />
            </v-col>
          </v-row>
          <p class="text-caption text-medium-emphasis mb-0 mt-2">
            Only organisation name and slug are required. Name and slug must be unique.
          </p>
        </v-form>
      </v-card-text>
      <v-card-actions>
        <v-spacer />
        <v-btn variant="text" @click="closeCreateDialog">Cancel</v-btn>
        <v-btn color="primary" :loading="ws.loading" @click="submitCreate">Create</v-btn>
      </v-card-actions>
    </v-card>
  </v-dialog>

  <DiscardConfirmDialog
    v-model="showDiscardConfirm"
    @confirm="confirmDiscard"
    @cancel="cancelDiscard"
  />

  <v-dialog
    :model-value="!!archiveTarget"
    max-width="420"
    @update:model-value="(v) => !v && (archiveTarget = null)"
  >
    <v-card v-if="archiveTarget">
      <v-card-title>
        {{ archiveTarget.action === "archive" ? "Archive organisation?" : "Delete organisation permanently?" }}
      </v-card-title>
      <v-card-text>
        <strong>{{ archiveTarget.organization_name }}</strong>
        <p v-if="archiveTarget.action === 'archive'" class="text-caption text-medium-emphasis mt-2 mb-0">
          Its projects will be archived too. Restore from the Archive page at any time.
        </p>
        <p v-else class="text-caption text-medium-emphasis mt-2 mb-0">
          Only allowed when the organisation has no tickets. Otherwise use Archive.
        </p>
      </v-card-text>
      <v-card-actions>
        <v-spacer />
        <v-btn variant="text" @click="archiveTarget = null">Cancel</v-btn>
        <v-btn
          :color="archiveTarget.action === 'delete' ? 'error' : 'primary'"
          variant="tonal"
          :loading="ws.loading"
          @click="removeOrg"
        >
          {{ archiveTarget.action === "archive" ? "Archive" : "Delete permanently" }}
        </v-btn>
      </v-card-actions>
    </v-card>
  </v-dialog>
</template>
