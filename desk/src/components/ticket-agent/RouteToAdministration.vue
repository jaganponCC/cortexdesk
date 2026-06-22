<template>
  <div
    v-if="showRouteAction || showReturnAction || showTrackingBanner"
    class="mb-3 flex flex-col gap-2 rounded-lg border border-outline-gray-2 bg-surface-gray-1 p-3"
  >
    <span v-if="showTrackingBanner" class="text-sm text-ink-gray-7">
      {{
        __(
          "This ticket is with Administration. You can track status and progress here, or return it to your organisation to re-assign to your team."
        )
      }}
    </span>
    <span v-else-if="showRouteAction" class="text-sm text-ink-gray-7">
      {{
        __(
          "Route this ticket to the CortexCraft administration team so the Administrator can manage it. Your organisation will still be able to track it."
        )
      }}
    </span>
    <Button
      v-if="showRouteAction"
      :label="__('Route to Administration')"
      theme="gray"
      variant="outline"
      :loading="routeResource.loading"
      @click="routeResource.submit()"
    />
    <Button
      v-if="showReturnAction"
      :label="returnLabel"
      theme="gray"
      variant="solid"
      :loading="returnResource.loading"
      @click="returnResource.submit()"
    />
  </div>
</template>

<script setup lang="ts">
import { useAuthStore } from "@/stores/auth";
import { useOrganizationStore } from "@/stores/organization";
import { __ } from "@/translation";
import { TicketSymbol } from "@/types";
import { Button, createResource, toast } from "frappe-ui";
import { computed, inject } from "vue";

const ticket = inject(TicketSymbol)!;
const authStore = useAuthStore();
const orgStore = useOrganizationStore();

const cortexcraftOrg = computed(
  () => orgStore.workspace.data?.cortexcraft_organization as string | undefined
);

const ticketOrg = computed(
  () => ticket.value?.doc?.cc_organization as string | undefined
);

const routedFromOrg = computed(
  () => ticket.value?.doc?.cc_routed_from_organization as string | undefined
);

const workspaceOrg = computed(() => orgStore.activeOrganization);

const showRouteAction = computed(() => {
  if (!authStore.isPlatformAdmin) return false;
  const adminOrg = cortexcraftOrg.value;
  const currentOrg = ticketOrg.value;
  if (!adminOrg || !currentOrg) return false;
  return currentOrg !== adminOrg;
});

const showReturnAction = computed(() => {
  if (!authStore.isPlatformAdmin) return false;
  if (ticketOrg.value !== cortexcraftOrg.value) return false;
  if (!routedFromOrg.value) return false;
  if (
    workspaceOrg.value &&
    routedFromOrg.value !== workspaceOrg.value &&
    !orgStore.isGlobalAdministrator
  ) {
    return false;
  }
  return true;
});

const showTrackingBanner = computed(() => {
  if (!authStore.isPlatformAdmin) return false;
  return (
    ticketOrg.value === cortexcraftOrg.value &&
    !!routedFromOrg.value &&
    !showRouteAction.value
  );
});

const returnLabel = computed(() => {
  const label = orgStore.activeOrganizationLabel || routedFromOrg.value || "";
  return label
    ? __("Return to {0}", [label])
    : __("Return to organisation");
});

const routeResource = createResource({
  url: "helpdesk.api.tenant.route_ticket_to_cortexcraft",
  makeParams: () => ({
    ticket_id: ticket.value?.doc?.name,
  }),
  onSuccess() {
    toast.success(__("Ticket routed to Administration. It remains visible in your ticket list."));
    ticket.value?.reload();
  },
  onError() {
    toast.error(__("Failed to route ticket to Administration."));
  },
});

const returnResource = createResource({
  url: "helpdesk.api.tenant.route_ticket_from_administration",
  makeParams: () => ({
    ticket_id: ticket.value?.doc?.name,
  }),
  onSuccess() {
    toast.success(__("Ticket returned to your organisation."));
    ticket.value?.reload();
  },
  onError(error: { messages?: string[] }) {
    toast.error(error?.messages?.[0] || __("Failed to return ticket."));
  },
});
</script>
