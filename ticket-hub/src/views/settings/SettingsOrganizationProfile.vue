<script setup lang="ts">
import { onMounted, reactive, ref, watch } from "vue";
import PhoneField from "@/components/PhoneField.vue";
import { frappeUploadFile } from "@/api/frappe";
import { useSaveAction } from "@/composables/useSaveAction";
import {
  emptyOrganizationProfile,
  useOrganizationProfileStore,
  type OrganizationProfile,
} from "@/stores/organizationProfile";
import { useWorkspaceStore } from "@/stores/workspace";
import { requiredRule } from "@/utils/formRules";
import { defaultPhoneModel, displayPhone, parseDisplayPhone } from "@/utils/phoneCountries";

const ws = useWorkspaceStore();
const orgProfile = useOrganizationProfileStore();
const { run } = useSaveAction();
const formRef = ref<{ validate: () => Promise<{ valid: boolean }> } | null>(null);
const logoInput = ref<HTMLInputElement | null>(null);
const form = reactive<OrganizationProfile>(emptyOrganizationProfile());
const saved = ref(false);
const uploadingLogo = ref(false);
const phoneCountryCode = ref(defaultPhoneModel().countryCode);
const phoneExtension = ref("");
const phoneNumber = ref("");

function applyPhoneFromForm() {
  const parsed = parseDisplayPhone(form.invoicing_contact_phone);
  phoneCountryCode.value = parsed.countryCode;
  phoneExtension.value = parsed.extension;
  phoneNumber.value = parsed.number;
}

watch(
  () => form.invoicing_contact_phone,
  () => applyPhoneFromForm(),
  { immediate: true }
);

const nameRules = [requiredRule("Organisation name")];

onMounted(async () => {
  await ws.fetchContext();
  if (ws.isInWorkspace) {
    await orgProfile.fetch();
    if (orgProfile.profile) Object.assign(form, orgProfile.profile);
  }
});

async function save() {
  if (!(await formRef.value?.validate?.())) return;
  saved.value = false;
  form.invoicing_contact_phone = displayPhone(
    phoneCountryCode.value,
    phoneExtension.value,
    phoneNumber.value
  );
  const ok = await run(() => orgProfile.save({ ...form }), {
    success: "Organisation profile saved",
  });
  if (ok) {
    saved.value = true;
    if (ws.canAccessOrganisationsNav) {
      await ws.fetchContext();
    }
  }
}

function openLogoPicker() {
  logoInput.value?.click();
}

async function onLogoSelected(event: Event) {
  const input = event.target as HTMLInputElement;
  const file = input.files?.[0];
  input.value = "";
  if (!file || !form.name) return;
  uploadingLogo.value = true;
  try {
    const uploaded = await frappeUploadFile(file, {
      private: 0,
      folder: "Home",
      doctype: "CC Organization",
      docname: form.name,
    });
    form.logo = uploaded.file_url;
    await save();
  } finally {
    uploadingLogo.value = false;
  }
}

async function removeLogo() {
  form.logo = "";
  await save();
}
</script>

<template>
  <v-card variant="outlined">
    <v-card-title class="text-subtitle-1 font-weight-bold">Organisation profile</v-card-title>
    <v-card-subtitle>
      Registration and invoicing details for
      <strong>{{ ws.activeOrganizationLabel || "this workspace" }}</strong>.
      Members may use any email address — no domain restriction. Only the organisation name is required.
    </v-card-subtitle>

    <v-card-text>
      <v-alert
        v-if="!ws.isInWorkspace"
        type="info"
        variant="tonal"
        text="Enter a workspace before editing organisation details."
        class="mb-4"
      />

      <v-form v-else ref="formRef" @submit.prevent="save">
        <div class="d-flex align-center gap-4 mb-6">
          <v-avatar
            :size="72"
            rounded="lg"
            :color="form.logo ? undefined : 'surface-variant'"
          >
            <v-img v-if="form.logo" :src="form.logo" :alt="form.organization_name || 'Logo'" cover />
            <v-icon v-else icon="mdi-domain" size="32" />
          </v-avatar>
          <div class="d-flex flex-column gap-2">
            <div class="d-flex flex-wrap gap-2">
              <v-btn
                size="small"
                variant="tonal"
                :loading="uploadingLogo"
                @click="openLogoPicker"
              >
                {{ form.logo ? "Change logo" : "Upload logo" }}
              </v-btn>
              <v-btn
                v-if="form.logo"
                size="small"
                variant="text"
                :disabled="uploadingLogo"
                @click="removeLogo"
              >
                Remove
              </v-btn>
            </div>
            <span class="text-caption text-medium-emphasis">
              Shown on the administrator organisation list and workspace-branded login.
            </span>
          </div>
          <input
            ref="logoInput"
            type="file"
            accept="image/*"
            class="d-none"
            @change="onLogoSelected"
          />
        </div>

        <v-row dense>
          <v-col cols="12" md="6">
            <v-text-field
              v-model="form.organization_name"
              label="Organisation name"
              density="compact"
              :rules="nameRules"
              hint="Legal or trading name shown in the workspace"
              persistent-hint
            />
          </v-col>
          <v-col cols="12" md="6">
            <v-text-field
              v-model="form.slug"
              label="Slug"
              density="compact"
              hint="Short URL name, e.g. acme → acme.cortexdesk.localhost"
              persistent-hint
            />
          </v-col>
          <v-col cols="12">
            <v-textarea
              v-model="form.company_address"
              label="Company address"
              rows="2"
              density="compact"
              auto-grow
              hint="Physical or registered office"
              persistent-hint
              placeholder="Unit 1, 4 Example Street, Auckland 1010"
            />
          </v-col>
          <v-col cols="12">
            <v-textarea
              v-model="form.billing_address"
              label="Billing address"
              rows="2"
              density="compact"
              auto-grow
              hint="Leave blank if same as company address"
              persistent-hint
              placeholder="PO Box 123, Auckland"
            />
          </v-col>
          <v-col cols="12" md="4">
            <v-text-field
              v-model="form.organization_registration_number"
              label="Organisation registration number"
              density="compact"
            />
          </v-col>
          <v-col cols="12" md="4">
            <v-text-field v-model="form.nzbn" label="NZBN" density="compact" placeholder="9429040000000" />
          </v-col>
          <v-col cols="12" md="4">
            <v-text-field
              v-model="form.gst_number"
              label="GST number"
              density="compact"
              placeholder="123-456-789"
            />
          </v-col>
          <v-col cols="12">
            <div class="text-subtitle-2 font-weight-bold mb-2">Invoicing contact</div>
          </v-col>
          <v-col cols="12" md="4">
            <v-text-field
              v-model="form.invoicing_contact_name"
              label="Contact name"
              density="compact"
            />
          </v-col>
          <v-col cols="12" md="4">
            <v-text-field
              v-model="form.invoicing_contact_email"
              label="Contact email"
              type="email"
              density="compact"
              placeholder="accounts@example.co.nz"
            />
          </v-col>
          <v-col cols="12">
            <PhoneField
              v-model:country-code="phoneCountryCode"
              v-model:extension="phoneExtension"
              v-model:number="phoneNumber"
              label="Contact phone"
            />
          </v-col>
        </v-row>

        <div class="d-flex gap-2 mt-4">
          <v-btn color="primary" :loading="orgProfile.saving" type="submit">Save profile</v-btn>
        </div>
        <v-alert v-if="saved" type="success" variant="tonal" class="mt-4" text="Saved." />
        <v-alert
          v-if="orgProfile.error"
          type="error"
          variant="tonal"
          class="mt-4"
          :text="orgProfile.error"
        />
      </v-form>
    </v-card-text>
  </v-card>
</template>
