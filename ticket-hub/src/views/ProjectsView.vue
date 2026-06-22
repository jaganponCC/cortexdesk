<script setup lang="ts">
import { computed, onMounted, reactive, ref } from "vue";
import DiscardConfirmDialog from "@/components/DiscardConfirmDialog.vue";
import IconActionButton from "@/components/IconActionButton.vue";
import ProjectMembersDialog from "@/components/ProjectMembersDialog.vue";
import { useDiscardFormGuard, valuesDiffer } from "@/composables/useDiscardFormGuard";
import { useOrgAccess } from "@/composables/useOrgAccess";
import { useSaveAction } from "@/composables/useSaveAction";
import { useProjectsStore, type ProjectRow } from "@/stores/projects";
import { useWorkspaceStore } from "@/stores/workspace";
import { requiredRule, validateFormRef } from "@/utils/formRules";

const ws = useWorkspaceStore();
const access = useOrgAccess();
const projects = useProjectsStore();
const { run } = useSaveAction();
const canManageProjects = computed(() => access.canManageProjects.value);

const formDialogOpen = ref(false);
const editing = ref<string | null>(null);
const membersProject = ref<string | null>(null);
const showMembers = ref(false);
const deleteTarget = ref<ProjectRow | null>(null);
const deleteMode = ref<"archive" | "permanent">("archive");
const form = reactive({ project_name: "", description: "", active: true });
const formBaseline = ref({ project_name: "", description: "", active: true });
const formRef = ref<{ validate: () => Promise<{ valid: boolean }> } | null>(null);
const projectNameRules = [requiredRule("Project name")];

const {
  showDiscardConfirm,
  requestClose,
  confirmDiscard,
  cancelDiscard,
  closeWithoutConfirm,
} = useDiscardFormGuard(() => valuesDiffer(form, formBaseline.value));

function openMembers(projectName: string) {
  membersProject.value = projectName;
  showMembers.value = true;
}

onMounted(async () => {
  await ws.fetchContext();
  if (ws.isInWorkspace) await projects.fetch(undefined, true);
});

function resetForm() {
  form.project_name = "";
  form.description = "";
  form.active = true;
  formBaseline.value = { project_name: "", description: "", active: true };
  formRef.value?.resetValidation?.();
}

function openCreate() {
  editing.value = null;
  resetForm();
  formDialogOpen.value = true;
}

function openEdit(row: ProjectRow) {
  editing.value = row.name;
  form.project_name = row.project_name;
  form.description = row.description || "";
  form.active = !!row.active;
  formBaseline.value = {
    project_name: row.project_name,
    description: row.description || "",
    active: !!row.active,
  };
  formDialogOpen.value = true;
}

function closeFormDialog() {
  requestClose(() => {
    formDialogOpen.value = false;
    editing.value = null;
    resetForm();
  });
}

async function submitForm() {
  if (!(await validateFormRef(formRef.value))) return;
  const name = form.project_name.trim();
  const description = form.description.trim();
  if (editing.value) {
    const ok = await run(
      () =>
        projects.updateProject(editing.value!, {
          project_name: name,
          description,
          active: form.active,
        }),
      { success: `Project "${name}" updated` }
    );
    if (ok !== null) {
      await closeWithoutConfirm(() => {
        formDialogOpen.value = false;
        resetForm();
      });
    }
    return;
  }

  const ok = await run(() => projects.createProject(name, description), {
    success: (projectId) => `Project "${name}" created${projectId ? `: ${projectId}` : ""}`,
  });
  if (ok !== null) {
    await closeWithoutConfirm(() => {
      formDialogOpen.value = false;
      resetForm();
    });
  }
}

function confirmRemove(row: ProjectRow, mode: "archive" | "permanent") {
  deleteTarget.value = row;
  deleteMode.value = mode;
}

async function executeRemove() {
  if (!deleteTarget.value) return;
  const target = deleteTarget.value;
  const action =
    deleteMode.value === "archive"
      ? () => projects.archiveProject(target.name)
      : () => projects.deleteProject(target.name);
  const ok = await run(action, {
    success:
      deleteMode.value === "archive"
        ? `Project "${target.project_name}" archived`
        : `Project "${target.project_name}" deleted permanently`,
  });
  if (ok !== null) deleteTarget.value = null;
}
</script>

<template>
  <v-card>
    <v-card-title class="d-flex align-center justify-space-between">
      <div>
        <h1 class="text-h6 font-weight-bold">Projects</h1>
        <p class="text-body-2 text-medium-emphasis mb-0">
          {{ ws.activeOrganizationLabel || "No workspace" }}
        </p>
      </div>
      <v-btn
        v-if="ws.isInWorkspace && canManageProjects"
        color="primary"
        prepend-icon="mdi-plus"
        @click="openCreate"
      >
        New project
      </v-btn>
    </v-card-title>
    <v-divider />

    <v-card-text>
      <v-alert
        v-if="!ws.isInWorkspace"
        type="info"
        variant="tonal"
        class="mb-4"
        text="Enter an organisation workspace to view and manage projects for that tenant."
      />

      <v-alert
        v-if="projects.error"
        type="error"
        variant="tonal"
        :text="projects.error"
        class="mb-4"
      />

      <v-row v-if="!projects.loading && ws.isInWorkspace && !projects.rows.length">
        <v-col cols="12" class="text-center pa-8 text-medium-emphasis">
          No projects found.
        </v-col>
      </v-row>

      <v-row v-else>
        <v-col v-for="row in projects.rows" :key="row.name" cols="12" sm="6" md="4">
          <v-card variant="outlined">
            <v-card-title>{{ row.project_name }}</v-card-title>
            <v-card-subtitle>{{ row.name }}</v-card-subtitle>
            <v-card-text
              v-if="row.description"
              class="text-body-2 text-medium-emphasis pt-0"
            >
              {{ row.description }}
            </v-card-text>
            <v-chip size="small" :color="row.active ? 'success' : 'secondary'" class="ma-3">
              {{ row.active ? "Active" : "Inactive" }}
            </v-chip>
            <v-card-actions class="align-center">
              <IconActionButton
                :label="canManageProjects ? 'Project members' : 'Project team'"
                icon="mdi-account-group-outline"
                variant="tonal"
                @click="openMembers(row.name)"
              />
              <IconActionButton
                v-if="canManageProjects"
                label="Edit project"
                icon="mdi-pencil-outline"
                variant="tonal"
                @click="openEdit(row)"
              />
              <v-menu v-if="canManageProjects">
                <template #activator="{ props: menuProps }">
                  <IconActionButton
                    v-bind="menuProps"
                    label="Remove project"
                    icon="mdi-delete-outline"
                    color="error"
                    variant="tonal"
                  />
                </template>
                <v-list density="compact">
                  <v-list-item title="Archive" @click="confirmRemove(row, 'archive')" />
                  <v-list-item title="Delete permanently" @click="confirmRemove(row, 'permanent')" />
                </v-list>
              </v-menu>
            </v-card-actions>
          </v-card>
        </v-col>
      </v-row>
    </v-card-text>
  </v-card>

  <v-dialog
    :model-value="formDialogOpen"
    max-width="520"
    @update:model-value="(v) => (v ? (formDialogOpen = true) : closeFormDialog())"
  >
    <v-card>
      <v-card-title>{{ editing ? "Edit project" : "New project" }}</v-card-title>
      <v-card-text>
        <v-form ref="formRef" @submit.prevent="submitForm">
          <v-text-field
            v-model="form.project_name"
            label="Project name"
            density="compact"
            :rules="projectNameRules"
          />
          <v-textarea
            v-model="form.description"
            label="Description"
            rows="3"
            density="compact"
            auto-grow
            class="mt-2"
          />
          <v-switch
            v-if="editing"
            v-model="form.active"
            label="Active"
            color="primary"
            class="mt-2"
          />
        </v-form>
      </v-card-text>
      <v-card-actions>
        <v-spacer />
        <v-btn variant="text" @click="closeFormDialog">Cancel</v-btn>
        <v-btn color="primary" :loading="projects.saving" @click="submitForm">
          {{ editing ? "Save" : "Create" }}
        </v-btn>
      </v-card-actions>
    </v-card>
  </v-dialog>

  <DiscardConfirmDialog
    v-model="showDiscardConfirm"
    @confirm="confirmDiscard"
    @cancel="cancelDiscard"
  />

  <ProjectMembersDialog v-model="showMembers" :project-name="membersProject" />

  <v-dialog
    :model-value="!!deleteTarget"
    max-width="420"
    @update:model-value="(v) => !v && (deleteTarget = null)"
  >
    <v-card>
      <v-card-title>
        {{ deleteMode === "archive" ? "Archive project?" : "Delete project permanently?" }}
      </v-card-title>
      <v-card-text>
        <strong>{{ deleteTarget?.project_name }}</strong>
        <p v-if="deleteMode === 'archive'" class="text-caption text-medium-emphasis mt-2 mb-0">
          Archived projects can be restored from the Archive page.
        </p>
        <p v-else class="text-caption text-medium-emphasis mt-2 mb-0">
          Permanent delete is only allowed when the project has no tickets.
        </p>
      </v-card-text>
      <v-card-actions>
        <v-spacer />
        <v-btn variant="text" @click="deleteTarget = null">Cancel</v-btn>
        <v-btn
          :color="deleteMode === 'permanent' ? 'error' : 'primary'"
          variant="tonal"
          :loading="projects.saving"
          @click="executeRemove"
        >
          {{ deleteMode === "archive" ? "Archive" : "Delete permanently" }}
        </v-btn>
      </v-card-actions>
    </v-card>
  </v-dialog>
</template>
