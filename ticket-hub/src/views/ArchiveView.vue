<script setup lang="ts">
import { computed, onMounted, ref } from "vue";
import { useOrgAccess } from "@/composables/useOrgAccess";
import { useSaveAction } from "@/composables/useSaveAction";
import IconActionButton from "@/components/IconActionButton.vue";
import { useArchiveStore } from "@/stores/archive";
import { useWorkspaceStore } from "@/stores/workspace";

const ws = useWorkspaceStore();
const access = useOrgAccess();
const archive = useArchiveStore();
const { run } = useSaveAction();
const tab = ref<"organizations" | "projects">("projects");
const confirmOrg = ref<{ name: string; organization_name: string; action: "restore" | "delete" } | null>(null);
const confirmProject = ref<{ name: string; project_name: string; action: "restore" | "delete" } | null>(null);

const canViewOrgs = computed(() => access.isAdmin.value || !!ws.context?.can_access_organisations_nav);
const canViewProjects = computed(() => access.canManageProjects.value || canViewOrgs.value);

onMounted(async () => {
  await ws.fetchContext();
  if (canViewOrgs.value) {
    tab.value = "organizations";
    await archive.fetchOrganizations();
  }
  if (canViewProjects.value) {
    await archive.fetchProjects(ws.activeOrganization || undefined);
  }
});

async function onRestoreOrg(name: string, organization_name: string) {
  const ok = await run(() => archive.restoreOrganization(name), {
    success: `Organisation "${organization_name}" restored`,
  });
  if (ok !== null) confirmOrg.value = null;
}

async function onDeleteOrg(name: string, organization_name: string) {
  const ok = await run(() => archive.permanentlyDeleteOrganization(name), {
    success: `Organisation "${organization_name}" deleted permanently`,
  });
  if (ok !== null) confirmOrg.value = null;
}

async function onRestoreProject(name: string, project_name: string) {
  const ok = await run(() => archive.restoreProject(name), {
    success: `Project "${project_name}" restored`,
  });
  if (ok !== null) confirmProject.value = null;
}

async function onDeleteProject(name: string, project_name: string) {
  const ok = await run(() => archive.permanentlyDeleteProject(name), {
    success: `Project "${project_name}" deleted permanently`,
  });
  if (ok !== null) confirmProject.value = null;
}
</script>

<template>
  <v-card>
    <v-card-title>
      <h1 class="text-h6 font-weight-bold">Archive</h1>
      <p class="text-body-2 text-medium-emphasis mb-0">
        Restore archived organisations and projects, or delete them permanently when allowed.
      </p>
    </v-card-title>
    <v-divider />

    <v-card-text>
      <v-alert v-if="archive.error" type="error" variant="tonal" :text="archive.error" class="mb-4" />

      <v-tabs v-model="tab" class="mb-4">
        <v-tab v-if="canViewOrgs" value="organizations">Organisations</v-tab>
        <v-tab v-if="canViewProjects" value="projects">Projects</v-tab>
      </v-tabs>

      <v-window v-model="tab">
        <v-window-item v-if="canViewOrgs" value="organizations">
          <SearchableDataTable
            column-storage-key="archive-organizations"
            :items="archive.organizations"
            :loading="archive.loading"
            density="compact"
            item-value="name"
            :headers="[
              { title: 'Name', key: 'organization_name' },
              { title: 'ID', key: 'name' },
              { title: 'Slug', key: 'slug' },
              { title: 'Actions', key: 'actions', sortable: false },
            ]"
          >
            <template #no-data>
              <div class="text-center pa-8 text-medium-emphasis">No archived organisations.</div>
            </template>
            <template #item.actions="{ item }">
              <div class="d-flex align-center gap-1">
                <IconActionButton
                  label="Restore"
                  icon="mdi-restore"
                  variant="tonal"
                  @click="confirmOrg = { ...item, action: 'restore' }"
                />
                <IconActionButton
                  label="Delete permanently"
                  icon="mdi-delete-forever-outline"
                  color="error"
                  variant="outlined"
                  @click="confirmOrg = { ...item, action: 'delete' }"
                />
              </div>
            </template>
          </SearchableDataTable>
        </v-window-item>

        <v-window-item v-if="canViewProjects" value="projects">
          <SearchableDataTable
            column-storage-key="archive-projects"
            :items="archive.projects"
            :loading="archive.loading"
            density="compact"
            item-value="name"
            :headers="[
              { title: 'Project', key: 'project_name' },
              { title: 'ID', key: 'name' },
              { title: 'Organisation', key: 'cc_organization' },
              { title: 'Actions', key: 'actions', sortable: false },
            ]"
          >
            <template #no-data>
              <div class="text-center pa-8 text-medium-emphasis">No archived projects.</div>
            </template>
            <template #item.actions="{ item }">
              <div class="d-flex align-center gap-1">
                <IconActionButton
                  label="Restore"
                  icon="mdi-restore"
                  variant="tonal"
                  @click="confirmProject = { ...item, action: 'restore' }"
                />
                <IconActionButton
                  label="Delete permanently"
                  icon="mdi-delete-forever-outline"
                  color="error"
                  variant="outlined"
                  @click="confirmProject = { ...item, action: 'delete' }"
                />
              </div>
            </template>
          </SearchableDataTable>
        </v-window-item>
      </v-window>
    </v-card-text>
  </v-card>

  <v-dialog :model-value="!!confirmOrg" max-width="440" @update:model-value="(v) => !v && (confirmOrg = null)">
    <v-card v-if="confirmOrg">
      <v-card-title>
        {{ confirmOrg.action === "restore" ? "Restore organisation?" : "Delete organisation permanently?" }}
      </v-card-title>
      <v-card-text>
        <strong>{{ confirmOrg.organization_name }}</strong>
        ({{ confirmOrg.name }})
        <p v-if="confirmOrg.action === 'delete'" class="text-caption text-medium-emphasis mt-2 mb-0">
          Only allowed when the organisation has no tickets. Otherwise use Archive from the workspace page.
        </p>
      </v-card-text>
      <v-card-actions>
        <v-spacer />
        <v-btn variant="text" @click="confirmOrg = null">Cancel</v-btn>
        <v-btn
          :color="confirmOrg.action === 'delete' ? 'error' : 'primary'"
          variant="tonal"
          @click="
            confirmOrg.action === 'restore'
              ? onRestoreOrg(confirmOrg.name, confirmOrg.organization_name)
              : onDeleteOrg(confirmOrg.name, confirmOrg.organization_name)
          "
        >
          {{ confirmOrg.action === "restore" ? "Restore" : "Delete permanently" }}
        </v-btn>
      </v-card-actions>
    </v-card>
  </v-dialog>

  <v-dialog
    :model-value="!!confirmProject"
    max-width="440"
    @update:model-value="(v) => !v && (confirmProject = null)"
  >
    <v-card v-if="confirmProject">
      <v-card-title>
        {{ confirmProject.action === "restore" ? "Restore project?" : "Delete project permanently?" }}
      </v-card-title>
      <v-card-text>
        <strong>{{ confirmProject.project_name }}</strong> ({{ confirmProject.name }})
      </v-card-text>
      <v-card-actions>
        <v-spacer />
        <v-btn variant="text" @click="confirmProject = null">Cancel</v-btn>
        <v-btn
          :color="confirmProject.action === 'delete' ? 'error' : 'primary'"
          variant="tonal"
          @click="
            confirmProject.action === 'restore'
              ? onRestoreProject(confirmProject.name, confirmProject.project_name)
              : onDeleteProject(confirmProject.name, confirmProject.project_name)
          "
        >
          {{ confirmProject.action === "restore" ? "Restore" : "Delete permanently" }}
        </v-btn>
      </v-card-actions>
    </v-card>
  </v-dialog>
</template>
