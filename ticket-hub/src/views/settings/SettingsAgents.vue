<template>
  <div class="ar-page-panel">
    <div class="ar-page-panel__header">
      <div class="d-flex align-start justify-space-between flex-wrap gap-3">
        <div>
          <h2 class="ar-page-title">{{ ADMINS_NAV }}</h2>
          <p class="ar-page-subtitle mb-0">
            One row per person. Organisations shows every workspace they belong to; use Active to
            enable or disable them in each organisation separately.
          </p>
        </div>
        <div style="min-width: 160px">
          <div class="ar-filter-label">Filter</div>
          <v-select
            v-model="filter"
            :items="filterItems"
            item-title="title"
            item-value="value"
            density="compact"
            hide-details
            variant="outlined"
            @update:model-value="reload"
          />
        </div>
      </div>
    </div>

    <div class="ar-page-panel__body">
      <SearchableDataTable
        :items="groupedRows"
        :headers="tableHeaders"
        item-value="user"
        :loading="agents.loading"
        density="compact"
        search-placeholder="Search"
      >
        <template #item.agent_name="{ item }">
          <div class="d-flex align-center gap-2 py-2">
            <UserAvatar
              :image="item.user_image"
              :name="item.agent_name || item.user"
              :email="item.user"
              :size="32"
              class="ar-avatar"
            />
            <div>
              <div class="font-weight-medium">{{ item.agent_name || item.user }}</div>
              <div class="text-caption text-medium-emphasis">{{ item.user }}</div>
            </div>
          </div>
        </template>
        <template #item.organizations="{ item }">
          <div class="d-flex flex-wrap gap-1 py-1">
            <span
              v-for="membership in item.memberships"
              :key="membership.organization"
              class="ar-org-pill"
            >
              {{ membership.organization_name }}
            </span>
          </div>
        </template>
        <template #item.role_label="{ item }">
          {{ roleSummary(item) }}
        </template>
        <template #item.is_active="{ item }">
          <div class="d-flex flex-column gap-1 py-1">
            <div
              v-for="membership in item.memberships"
              :key="`${item.user}-${membership.organization}`"
              class="d-flex align-center gap-2"
            >
              <span
                v-if="item.memberships.length > 1"
                class="text-caption text-medium-emphasis"
                style="min-width: 8rem"
              >
                {{ membership.organization_name }}
              </span>
              <v-switch
                :model-value="!!membership.is_active"
                color="primary"
                density="compact"
                hide-details
                :disabled="agents.saving"
                @update:model-value="
                  (v) => agents.setActive(membership.organization, item.user, !!v)
                "
              />
            </div>
          </div>
        </template>
        <template #item.role="{ item }">
          <v-select
            v-if="canManageRoles"
            :model-value="agents.getRole(item.user)"
            :items="helpdeskRoleOptions()"
            item-title="title"
            item-value="value"
            density="compact"
            hide-details
            variant="outlined"
            style="max-width: 140px"
            :disabled="agents.saving"
            @update:model-value="(v) => agents.setRole(item.user, v as 'Agent' | 'Manager')"
          />
          <span v-else>{{ helpdeskRoleLabel(agents.getRole(item.user)) }}</span>
        </template>
        <template #no-data>
          <div class="text-center pa-8 text-medium-emphasis">No users found.</div>
        </template>
      </SearchableDataTable>

      <v-alert
        v-if="agents.error"
        type="error"
        variant="tonal"
        :text="agents.error"
        class="mt-4"
      />
    </div>
  </div>
</template>

<script setup lang="ts">
import { computed, onMounted, ref } from "vue";
import UserAvatar from "@/components/UserAvatar.vue";
import { useOrgAccess } from "@/composables/useOrgAccess";
import { useAgentsStore, type AgentRow } from "@/stores/agents";
import {
  ADMINS_NAV,
  helpdeskRoleLabel,
  helpdeskRoleOptions,
} from "@/utils/terminology";

interface AgentMembership {
  organization: string;
  organization_name: string;
  is_active: number;
  role_label: string;
}

interface GroupedAgentRow {
  user: string;
  agent_name: string;
  user_image?: string;
  memberships: AgentMembership[];
}

const agents = useAgentsStore();
const access = useOrgAccess();
const filter = ref<"all" | "active" | "inactive">("active");

const filterItems = [
  { title: "Active", value: "active" },
  { title: "Inactive", value: "inactive" },
  { title: "All", value: "all" },
];

const canManageRoles = computed(() => access.isManager.value || access.isAdmin.value);

const tableHeaders = [
  { title: "Name", key: "agent_name" },
  { title: "Organisations", key: "organizations" },
  { title: "Member role", key: "role_label" },
  { title: "Active", key: "is_active" },
  { title: "Helpdesk role", key: "role" },
];

function groupRows(flat: AgentRow[]): GroupedAgentRow[] {
  const byUser = new Map<string, GroupedAgentRow>();
  for (const row of flat) {
    let group = byUser.get(row.user);
    if (!group) {
      group = {
        user: row.user,
        agent_name: row.agent_name || row.user,
        user_image: row.user_image,
        memberships: [],
      };
      byUser.set(row.user, group);
    }
    if (group.memberships.some((m) => m.organization === row.organization)) {
      continue;
    }
    group.memberships.push({
      organization: row.organization,
      organization_name: row.organization_name || row.organization,
      is_active: row.is_active ?? 0,
      role_label: row.role_label || "—",
    });
  }
  return [...byUser.values()].sort((a, b) =>
    a.agent_name.localeCompare(b.agent_name, undefined, { sensitivity: "base" })
  );
}

const groupedRows = computed(() => groupRows(agents.rows));

function roleSummary(item: GroupedAgentRow) {
  const labels = [...new Set(item.memberships.map((m) => m.role_label).filter(Boolean))];
  return labels.length ? labels.join(", ") : "—";
}

onMounted(() => reload());

function reload() {
  if (filter.value === "active") return agents.fetch(true);
  if (filter.value === "inactive") return agents.fetch(false);
  return agents.fetch();
}
</script>
