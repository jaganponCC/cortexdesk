import { useOrganizationStore } from "@/stores/organization";
import { computed, ComputedRef } from "vue";
import { defineStore } from "pinia";
import { createListResource } from "frappe-ui";

type Contact = {
  name: string;
  first_name: string;
  last_name: string;
  full_name: string;
  email_id: string;
};

export const useContactStore = defineStore("contact", () => {
  const orgStore = useOrganizationStore();

  const d__ = createListResource({
    doctype: "Contact",
    fields: ["*"],
    filters: computed(() => orgStore.contactListFilter),
    auto: true,
    pageLength: 99999,
  });

  const options: ComputedRef<Array<Contact>> = computed(
    () => d__.list?.data || []
  );

  return {
    options,
  };
});
