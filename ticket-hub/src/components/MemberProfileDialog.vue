<script setup lang="ts">
import { computed, reactive, ref, watch } from "vue";
import PhoneField from "@/components/PhoneField.vue";
import UserAvatar from "@/components/UserAvatar.vue";
import { frappeCall } from "@/api/frappe";
import { useMembersStore } from "@/stores/members";
import { requiredRule, validateFormRef } from "@/utils/formRules";

export interface MemberProfile {
  user: string;
  email: string;
  first_name: string;
  last_name: string;
  full_name: string;
  phone: string;
  phone_country_code?: string;
  phone_extension?: string;
  phone_number?: string;
  languages: string[];
  gender: string;
  user_image?: string;
  member_role?: string;
  role_label?: string;
  active?: boolean;
  member_profile?: Record<string, string>;
  member_profile_fields?: {
    fieldname: string;
    label: string;
    fieldtype?: string;
    option_list?: string[];
    show_on_profile?: number;
  }[];
  gender_options?: string[];
  language_options?: { value: string; label: string }[];
}

const open = defineModel<boolean>({ default: false });

const props = defineProps<{
  organization: string;
  user: string;
  editable?: boolean;
}>();

const emit = defineEmits<{
  saved: [];
}>();

const members = useMembersStore();
const loading = ref(false);
const saving = ref(false);
const error = ref<string | null>(null);
const formRef = ref<{ validate: () => Promise<{ valid: boolean }> } | null>(null);

const form = reactive({
  first_name: "",
  last_name: "",
  gender: "",
  languages: [] as string[],
  phoneCountryCode: "+64",
  phoneExtension: "",
  phoneNumber: "",
  memberProfile: {} as Record<string, string>,
});

const meta = ref<{
  email: string;
  full_name: string;
  user_image?: string;
  role_label?: string;
  member_role?: string;
  active?: boolean;
  gender_options: string[];
  language_options: { value: string; label: string }[];
  member_profile_fields: MemberProfile["member_profile_fields"];
}>({
  email: "",
  full_name: "",
  gender_options: [],
  language_options: [],
  member_profile_fields: [],
});

const firstNameRules = [requiredRule("First name")];

const profileFields = computed(() =>
  (meta.value.member_profile_fields || []).filter((f) => f.show_on_profile !== 0)
);

function resetForm(data: MemberProfile) {
  form.first_name = data.first_name || "";
  form.last_name = data.last_name || "";
  form.gender = data.gender || "";
  form.languages = [...(data.languages || [])];
  form.phoneCountryCode = data.phone_country_code || "+64";
  form.phoneExtension = data.phone_extension || "";
  form.phoneNumber = data.phone_number || "";
  const profile: Record<string, string> = {};
  for (const field of data.member_profile_fields || []) {
    if (field.show_on_profile !== 0) {
      profile[field.fieldname] = data.member_profile?.[field.fieldname] || "";
    }
  }
  form.memberProfile = profile;
  meta.value = {
    email: data.email,
    full_name: data.full_name,
    user_image: data.user_image,
    role_label: data.role_label,
    member_role: data.member_role,
    active: data.active,
    gender_options: data.gender_options || [],
    language_options: data.language_options || [],
    member_profile_fields: data.member_profile_fields || [],
  };
}

async function load() {
  if (!props.organization || !props.user) return;
  loading.value = true;
  error.value = null;
  try {
    const data = await frappeCall<MemberProfile>(
      "helpdesk.api.tenant.get_organization_member_profile",
      { organization: props.organization, user: props.user }
    );
    resetForm(data);
  } catch (e) {
    error.value = e instanceof Error ? e.message : "Failed to load member profile";
  } finally {
    loading.value = false;
  }
}

watch(
  () => [open.value, props.user, props.organization] as const,
  ([isOpen]) => {
    if (isOpen) void load();
  }
);

async function save() {
  if (!(await validateFormRef(formRef.value))) return;
  saving.value = true;
  error.value = null;
  try {
    await members.updateMemberProfile(props.user, {
      first_name: form.first_name.trim(),
      last_name: form.last_name.trim(),
      gender: form.gender || "",
      languages: form.languages,
      phone_country_code: form.phoneCountryCode,
      phone_extension: form.phoneExtension.trim(),
      phone_number: form.phoneNumber.trim(),
      member_profile: Object.fromEntries(
        Object.entries(form.memberProfile).filter(([, v]) => String(v || "").trim())
      ),
    });
    emit("saved");
    open.value = false;
  } catch (e) {
    error.value = e instanceof Error ? e.message : "Failed to save member profile";
  } finally {
    saving.value = false;
  }
}
</script>

<template>
  <v-dialog v-model="open" max-width="640" scrollable>
    <v-card>
      <v-card-title class="d-flex align-center gap-3">
        <UserAvatar
          :image="meta.user_image"
          :name="meta.full_name || props.user"
          :email="meta.email"
          :size="48"
        />
        <div>
          <div class="text-subtitle-1 font-weight-bold">
            {{ editable ? "Edit member" : meta.full_name || props.user }}
          </div>
          <div class="text-body-2 text-medium-emphasis">{{ meta.email || props.user }}</div>
        </div>
      </v-card-title>
      <v-divider />
      <v-card-text>
        <v-skeleton-loader v-if="loading" type="list-item@8" />
        <v-alert v-else-if="error" type="error" variant="tonal" :text="error" class="mb-4" />

        <v-form v-else-if="editable" ref="formRef" @submit.prevent="save">
          <v-row dense>
            <v-col cols="12" md="6">
              <v-text-field
                v-model="form.first_name"
                label="First name"
                density="compact"
                :rules="firstNameRules"
              />
            </v-col>
            <v-col cols="12" md="6">
              <v-text-field v-model="form.last_name" label="Last name" density="compact" />
            </v-col>
            <v-col cols="12" md="6">
              <v-text-field :model-value="meta.email" label="Email" density="compact" disabled />
            </v-col>
            <v-col cols="12" md="6">
              <v-text-field
                :model-value="meta.role_label || meta.member_role || '—'"
                label="Role"
                density="compact"
                disabled
              />
            </v-col>
            <v-col cols="12">
              <PhoneField
                v-model:country-code="form.phoneCountryCode"
                v-model:extension="form.phoneExtension"
                v-model:number="form.phoneNumber"
                label="Phone (optional)"
              />
            </v-col>
            <v-col cols="12" md="6">
              <v-select
                v-model="form.gender"
                :items="meta.gender_options"
                label="Sex"
                density="compact"
                clearable
              />
            </v-col>
            <v-col cols="12" md="6">
              <v-select
                v-model="form.languages"
                :items="meta.language_options"
                item-title="label"
                item-value="value"
                label="Languages"
                density="compact"
                multiple
                chips
                closable-chips
                clearable
              />
            </v-col>
            <v-col
              v-for="field in profileFields"
              :key="field.fieldname"
              cols="12"
              md="6"
            >
              <v-select
                v-if="field.fieldtype === 'Select'"
                v-model="form.memberProfile[field.fieldname]"
                :items="field.option_list || []"
                :label="field.label"
                density="compact"
                clearable
              />
              <v-textarea
                v-else-if="field.fieldtype === 'Text'"
                v-model="form.memberProfile[field.fieldname]"
                :label="field.label"
                density="compact"
                rows="2"
              />
              <v-text-field
                v-else
                v-model="form.memberProfile[field.fieldname]"
                :label="field.label"
                density="compact"
              />
            </v-col>
          </v-row>
        </v-form>

        <v-list v-else density="compact" class="py-0">
          <v-list-item title="Role" :subtitle="meta.role_label || meta.member_role || '—'" />
          <v-list-item
            v-for="field in profileFields"
            :key="field.fieldname"
            :title="field.label"
            :subtitle="form.memberProfile[field.fieldname] || '—'"
          />
          <v-list-item
            title="Phone"
            :subtitle="
              [form.phoneCountryCode, form.phoneNumber].filter(Boolean).join(' ') || '—'
            "
          />
          <v-list-item title="Sex" :subtitle="form.gender || '—'" />
          <v-list-item
            title="Languages"
            :subtitle="
              form.languages.length
                ? form.languages
                    .map((v) => meta.language_options.find((o) => o.value === v)?.label || v)
                    .join(', ')
                : '—'
            "
          />
          <v-list-item title="Active" :subtitle="meta.active ? 'Yes' : 'No'" />
        </v-list>
      </v-card-text>
      <v-card-actions>
        <v-spacer />
        <v-btn variant="text" @click="open = false">{{ editable ? "Cancel" : "Close" }}</v-btn>
        <v-btn v-if="editable" color="primary" :loading="saving" @click="save">Save</v-btn>
      </v-card-actions>
    </v-card>
  </v-dialog>
</template>

<style scoped>
.gap-3 {
  gap: 12px;
}
</style>
