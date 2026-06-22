import { defineStore } from "pinia";
import { ref } from "vue";
import { frappeCall } from "@/api/frappe";
import type { MemberRoleValue } from "@/utils/memberRoles";
import { useWorkspaceStore } from "./workspace";

export interface MemberRow {
  user: string;
  email?: string;
  first_name?: string;
  last_name?: string;
  full_name?: string;
  phone?: string;
  phone_country_code?: string;
  phone_extension?: string;
  phone_number?: string;
  languages?: string[];
  gender?: string;
  user_image?: string;
  cc_member_role?: string;
  member_role: string;
  role_label?: string;
  active: number;
  member_profile?: Record<string, string>;
  [key: string]: unknown;
}

export const useMembersStore = defineStore("members", () => {
  const rows = ref<MemberRow[]>([]);
  const loading = ref(false);
  const saving = ref(false);
  const error = ref<string | null>(null);

  async function fetch(organization?: string) {
    const ws = useWorkspaceStore();
    const org = organization || ws.activeOrganization;
    if (!org) {
      rows.value = [];
      return;
    }
    loading.value = true;
    error.value = null;
    try {
      rows.value = await frappeCall<MemberRow[]>(
        "helpdesk.api.tenant.list_members",
        { organization: org }
      );
    } catch (e) {
      error.value = e instanceof Error ? e.message : "Failed to load members";
      rows.value = [];
    } finally {
      loading.value = false;
    }
  }

  async function updateMember(
    user: string,
    patch: {
      member_role?: MemberRoleValue;
      cc_member_role?: string;
      phone?: string;
      active?: boolean;
      member_profile?: Record<string, string>;
    }
  ) {
    const ws = useWorkspaceStore();
    const org = ws.activeOrganization;
    if (!org) throw new Error("Select a workspace before updating members");
    saving.value = true;
    error.value = null;
    try {
      rows.value = await frappeCall<MemberRow[]>(
        "helpdesk.api.tenant.update_organization_member",
        {
          organization: org,
          user,
          member_role: patch.member_role,
          cc_member_role: patch.cc_member_role,
          phone: patch.phone,
          active: patch.active === undefined ? undefined : patch.active ? 1 : 0,
          member_profile: patch.member_profile,
        }
      );
    } catch (e) {
      error.value = e instanceof Error ? e.message : "Failed to update member";
      throw e;
    } finally {
      saving.value = false;
    }
  }

  async function removeMember(user: string) {
    const ws = useWorkspaceStore();
    const org = ws.activeOrganization;
    if (!org) throw new Error("Select a workspace before removing members");
    saving.value = true;
    error.value = null;
    try {
      rows.value = await frappeCall<MemberRow[]>(
        "helpdesk.api.tenant.remove_member",
        { organization: org, user }
      );
    } catch (e) {
      error.value = e instanceof Error ? e.message : "Failed to remove member";
      throw e;
    } finally {
      saving.value = false;
    }
  }

  async function createMember(input: {
    email: string;
    first_name: string;
    member_role?: MemberRoleValue;
    cc_member_role?: string;
    phone?: string;
    phone_country_code?: string;
    phone_extension?: string;
    phone_number?: string;
    password: string;
    project?: string;
    member_profile?: Record<string, string>;
  }) {
    const ws = useWorkspaceStore();
    const org = ws.activeOrganization;
    if (!org) throw new Error("Select a workspace before creating users");
    saving.value = true;
    error.value = null;
    try {
      await frappeCall("helpdesk.api.tenant.create_member_user", {
        organization: org,
        email: input.email,
        first_name: input.first_name,
        member_role: input.member_role || "Customer",
        cc_member_role: input.cc_member_role,
        phone: input.phone || "",
        phone_country_code: input.phone_country_code || "",
        phone_extension: input.phone_extension || "",
        phone_number: input.phone_number || input.phone || "",
        password: input.password,
        project: input.project || undefined,
        member_profile: input.member_profile,
      });
      await fetch(org);
    } catch (e) {
      error.value = e instanceof Error ? e.message : "Failed to create user";
      throw e;
    } finally {
      saving.value = false;
    }
  }

  async function resetPassword(user: string, password: string) {
    const ws = useWorkspaceStore();
    const org = ws.activeOrganization;
    if (!org) throw new Error("Select a workspace before updating passwords");
    saving.value = true;
    error.value = null;
    try {
      await frappeCall("helpdesk.api.tenant.reset_member_password", {
        organization: org,
        user,
        password,
      });
    } catch (e) {
      error.value = e instanceof Error ? e.message : "Failed to reset password";
      throw e;
    } finally {
      saving.value = false;
    }
  }

  async function updateMemberProfile(
    user: string,
    profile: {
      first_name?: string;
      last_name?: string;
      gender?: string;
      languages?: string[];
      phone_country_code?: string;
      phone_extension?: string;
      phone_number?: string;
      member_profile?: Record<string, string>;
      user_image?: string;
    }
  ) {
    const ws = useWorkspaceStore();
    const org = ws.activeOrganization;
    if (!org) throw new Error("Select a workspace before updating members");
    saving.value = true;
    error.value = null;
    try {
      await frappeCall("helpdesk.api.tenant.update_organization_member_profile", {
        organization: org,
        user,
        profile,
      });
      await fetch(org);
    } catch (e) {
      error.value = e instanceof Error ? e.message : "Failed to update member profile";
      throw e;
    } finally {
      saving.value = false;
    }
  }

  return {
    rows,
    loading,
    saving,
    error,
    fetch,
    updateMember,
    removeMember,
    createMember,
    resetPassword,
    updateMemberProfile,
  };
});
