import { defineStore } from "pinia";
import { ref } from "vue";
import { frappeCall } from "@/api/frappe";
import { useWorkspaceStore } from "./workspace";

export interface OrganizationProfile {
  name?: string;
  organization_name?: string;
  slug?: string;
  logo?: string;
  email_domains?: string;
  company_address?: string;
  billing_address?: string;
  organization_registration_number?: string;
  nzbn?: string;
  gst_number?: string;
  invoicing_contact_name?: string;
  invoicing_contact_email?: string;
  invoicing_contact_phone?: string;
}

export const emptyOrganizationProfile = (): OrganizationProfile => ({
  organization_name: "",
  slug: "",
  logo: "",
  company_address: "",
  billing_address: "",
  organization_registration_number: "",
  nzbn: "",
  gst_number: "",
  invoicing_contact_name: "",
  invoicing_contact_email: "",
  invoicing_contact_phone: "",
});

export const useOrganizationProfileStore = defineStore("organizationProfile", () => {
  const profile = ref<OrganizationProfile | null>(null);
  const loading = ref(false);
  const saving = ref(false);
  const error = ref<string | null>(null);

  async function fetch(organization?: string) {
    const ws = useWorkspaceStore();
    const org = organization || ws.activeOrganization;
    if (!org) {
      profile.value = null;
      return;
    }
    loading.value = true;
    error.value = null;
    try {
      profile.value = await frappeCall<OrganizationProfile>(
        "helpdesk.api.tenant.get_organization_profile",
        { organization: org }
      );
    } catch (e) {
      error.value = e instanceof Error ? e.message : "Failed to load organisation profile";
      profile.value = null;
    } finally {
      loading.value = false;
    }
  }

  async function save(data: OrganizationProfile, organization?: string) {
    const ws = useWorkspaceStore();
    const org = organization || ws.activeOrganization;
    if (!org) throw new Error("Select a workspace first");
    saving.value = true;
    error.value = null;
    try {
      profile.value = await frappeCall<OrganizationProfile>(
        "helpdesk.api.tenant.update_organization",
        { organization: org, profile: data }
      );
    } catch (e) {
      error.value = e instanceof Error ? e.message : "Failed to save organisation profile";
      throw e;
    } finally {
      saving.value = false;
    }
  }

  return { profile, loading, saving, error, fetch, save };
});
