<script setup lang="ts">
import { onMounted, reactive, ref } from "vue";
import PhoneField from "@/components/PhoneField.vue";
import UserAvatar from "@/components/UserAvatar.vue";
import { frappeCall, frappeUploadFile } from "@/api/frappe";
import { useSaveAction } from "@/composables/useSaveAction";
import { minLengthRule, requiredRule, validateFormRef } from "@/utils/formRules";
import { findCountryByDialCode } from "@/utils/phoneCountries";

interface LanguageOption {
  value: string;
  label: string;
}

interface UserProfile {
  user: string;
  email: string;
  first_name: string;
  last_name: string;
  language: string;
  languages: string[];
  gender: string;
  phone: string;
  phone_country_code: string;
  phone_extension: string;
  phone_number: string;
  user_image: string;
  gender_options?: string[];
  language_options?: LanguageOption[];
}

const { run } = useSaveAction();
const profileFormRef = ref<{ validate: () => Promise<{ valid: boolean }> } | null>(null);
const passwordFormRef = ref<{ validate: () => Promise<{ valid: boolean }> } | null>(null);
const avatarInput = ref<HTMLInputElement | null>(null);

const profile = reactive<UserProfile>({
  user: "",
  email: "",
  first_name: "",
  last_name: "",
  language: "",
  languages: [],
  gender: "",
  phone: "",
  phone_country_code: "+64",
  phone_extension: "",
  phone_number: "",
  user_image: "",
});

const phoneCountryCode = ref("+64");
const phoneExtension = ref("");
const phoneNumber = ref("");

const genderOptions = ref<string[]>([]);
const languageOptions = ref<LanguageOption[]>([]);

const passwordForm = reactive({
  old_password: "",
  new_password: "",
  confirm_password: "",
});

const loading = ref(false);
const uploadingAvatar = ref(false);
const profileSaved = ref(false);
const passwordSaved = ref(false);
const error = ref<string | null>(null);

const firstNameRules = [requiredRule("First name")];
const oldPasswordRules = [requiredRule("Current password")];
const newPasswordRules = [requiredRule("New password"), minLengthRule("New password", 4)];

function confirmPasswordRule(value: string) {
  if (value !== passwordForm.new_password) return "Passwords do not match";
  return true;
}

function applyProfileData(data: UserProfile) {
  Object.assign(profile, data);
  phoneCountryCode.value = data.phone_country_code || findCountryByDialCode("+64")?.dialCode || "+64";
  phoneExtension.value = data.phone_extension || "";
  phoneNumber.value = data.phone_number || "";
  genderOptions.value = data.gender_options || genderOptions.value;
  languageOptions.value = data.language_options || languageOptions.value;
}

onMounted(async () => {
  loading.value = true;
  error.value = null;
  try {
    const data = await frappeCall<UserProfile>("helpdesk.api.user_profile.get_user_profile");
    applyProfileData(data);
  } catch (e) {
    error.value = e instanceof Error ? e.message : "Failed to load profile";
  } finally {
    loading.value = false;
  }
});

async function saveProfile() {
  if (!(await validateFormRef(profileFormRef.value))) return;
  profileSaved.value = false;
  passwordSaved.value = false;
  error.value = null;
  const ok = await run(
    () =>
      frappeCall<UserProfile>("helpdesk.api.user_profile.update_user_profile", {
        profile: {
          first_name: profile.first_name.trim(),
          last_name: profile.last_name.trim(),
          languages: profile.languages,
          gender: profile.gender,
          phone_country_code: phoneCountryCode.value,
          phone_extension: phoneExtension.value.trim(),
          phone_number: phoneNumber.value.trim(),
          user_image: profile.user_image,
        },
      }),
    { success: "Profile saved" }
  );
  if (!ok) return;
  profileSaved.value = true;
}

function openAvatarPicker() {
  avatarInput.value?.click();
}

async function onAvatarSelected(event: Event) {
  const input = event.target as HTMLInputElement;
  const file = input.files?.[0];
  input.value = "";
  if (!file) return;
  uploadingAvatar.value = true;
  error.value = null;
  try {
    const uploaded = await frappeUploadFile(file, { private: 0, folder: "Home" });
    profile.user_image = uploaded.file_url;
    await saveProfile();
  } catch (e) {
    error.value = e instanceof Error ? e.message : "Failed to upload photo";
  } finally {
    uploadingAvatar.value = false;
  }
}

async function removeAvatar() {
  profile.user_image = "";
  await saveProfile();
}

async function changePassword() {
  if (!(await validateFormRef(passwordFormRef.value))) return;
  passwordSaved.value = false;
  error.value = null;
  const ok = await run(
    () =>
      frappeCall("helpdesk.api.user_profile.change_password", {
        old_password: passwordForm.old_password,
        new_password: passwordForm.new_password,
        logout_all_sessions: 0,
      }),
    { success: "Password updated" }
  );
  if (!ok) return;
  passwordForm.old_password = "";
  passwordForm.new_password = "";
  passwordForm.confirm_password = "";
  passwordFormRef.value?.resetValidation?.();
  passwordSaved.value = true;
}
</script>

<template>
  <div class="ar-form-card">
    <h2 class="ar-form-card__title">My profile</h2>
    <p class="ar-form-card__subtitle">
      Your account details. Organisation membership and roles depend on the workspace URL you use
      to sign in.
    </p>
      <v-skeleton-loader v-if="loading" type="article" />
      <v-form v-else ref="profileFormRef" @submit.prevent="saveProfile">
        <div class="d-flex align-center gap-4 mb-6">
          <UserAvatar
            :image="profile.user_image"
            :name="`${profile.first_name} ${profile.last_name}`.trim() || profile.email"
            :email="profile.email"
            :size="72"
          />
          <div class="d-flex flex-column gap-2">
            <div class="d-flex flex-wrap gap-2">
              <button
                type="button"
                class="ar-upload-zone"
                :disabled="uploadingAvatar"
                @click="openAvatarPicker"
              >
                {{ profile.user_image ? "Change photo" : "Upload photo" }}
              </button>
              <v-btn
                v-if="profile.user_image"
                size="small"
                variant="text"
                :disabled="uploadingAvatar"
                @click="removeAvatar"
              >
                Remove
              </v-btn>
            </div>
            <span class="text-caption text-medium-emphasis">Optional profile photo</span>
          </div>
          <input
            ref="avatarInput"
            type="file"
            accept="image/*"
            class="d-none"
            @change="onAvatarSelected"
          />
        </div>

        <v-row dense>
          <v-col cols="12" md="6">
            <v-text-field
              v-model="profile.first_name"
              label="First name"
              density="compact"
              :rules="firstNameRules"
            />
          </v-col>
          <v-col cols="12" md="6">
            <v-text-field v-model="profile.last_name" label="Last name" density="compact" />
          </v-col>
          <v-col cols="12" md="6">
            <v-text-field
              :model-value="profile.email"
              label="Email"
              density="compact"
              disabled
            />
          </v-col>
          <v-col cols="12" md="6">
            <v-select
              v-model="profile.gender"
              :items="genderOptions"
              label="Sex"
              density="compact"
              clearable
            />
          </v-col>
          <v-col cols="12">
            <PhoneField
              v-model:country-code="phoneCountryCode"
              v-model:extension="phoneExtension"
              v-model:number="phoneNumber"
              label="Phone (optional)"
            />
          </v-col>
          <v-col cols="12" md="8">
            <v-select
              v-model="profile.languages"
              :items="languageOptions"
              item-title="label"
              item-value="value"
              label="Languages"
              density="compact"
              multiple
              chips
              closable-chips
              hint="Select all languages you speak"
              persistent-hint
            />
          </v-col>
        </v-row>
        <v-btn color="primary" :loading="loading || uploadingAvatar" type="submit">
          Save profile
        </v-btn>
        <v-alert
          v-if="profileSaved"
          type="success"
          variant="tonal"
          class="mt-3"
          text="Profile saved."
        />
      </v-form>
  </div>

  <div class="ar-form-card">
    <h2 class="ar-form-card__title">Change password</h2>
      <v-form ref="passwordFormRef" @submit.prevent="changePassword">
        <v-text-field
          v-model="passwordForm.old_password"
          label="Current password"
          type="password"
          density="compact"
          autocomplete="current-password"
          :rules="oldPasswordRules"
        />
        <v-text-field
          v-model="passwordForm.new_password"
          label="New password"
          type="password"
          density="compact"
          autocomplete="new-password"
          :rules="newPasswordRules"
        />
        <v-text-field
          v-model="passwordForm.confirm_password"
          label="Confirm new password"
          type="password"
          density="compact"
          autocomplete="new-password"
          :rules="[requiredRule('Confirm password'), confirmPasswordRule]"
        />
        <v-btn color="primary" type="submit">Update password</v-btn>
        <v-alert
          v-if="passwordSaved"
          type="success"
          variant="tonal"
          class="mt-3"
          text="Password updated."
        />
      </v-form>
      <v-alert v-if="error" type="error" variant="tonal" class="mt-3" :text="error" />
  </div>
</template>

<style scoped>
.gap-2 {
  gap: 8px;
}
.gap-4 {
  gap: 16px;
}
</style>
