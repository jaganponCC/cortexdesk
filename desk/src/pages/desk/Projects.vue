<template>
  <div class="flex flex-col h-full">
    <LayoutHeader>
      <template #left-header>
        <span class="text-lg font-medium text-ink-gray-9">{{ __("Projects") }}</span>
      </template>
      <template #right-header>
        <Button
          v-if="canManage && orgStore.isInWorkspace"
          :label="__('New project')"
          theme="gray"
          variant="solid"
          @click="openCreate"
        />
      </template>
    </LayoutHeader>
    <div class="flex-1 overflow-auto p-5">
      <p
        v-if="orgStore.isInWorkspace && orgStore.activeOrganization"
        class="text-p-sm text-ink-gray-6 mb-4"
      >
        {{ __("Organisation") }}:
        <span class="font-medium text-ink-gray-8">{{ orgStore.activeOrganizationLabel }}</span>
        <span class="text-ink-gray-5"> ({{ orgStore.activeOrganization }})</span>
      </p>
      <p
        v-if="!orgStore.isInWorkspace"
        class="text-p-sm text-ink-gray-6 mb-4 max-w-lg"
      >
        {{
          __(
            "Enter an organisation workspace to view and manage projects for that tenant."
          )
        }}
      </p>
      <div
        v-else-if="showForm"
        class="mb-5 max-w-md rounded-lg border border-outline-gray-2 bg-surface-gray-1 p-4 space-y-3"
      >
        <div class="text-sm font-medium text-ink-gray-8">
          {{ editingProject ? __("Edit project") : __("New project") }}
        </div>
        <FormControl
          v-model="form.project_name"
          :label="__('Project name')"
        />
        <FormControl
          v-if="editingProject"
          v-model="form.active"
          :label="__('Active')"
          type="checkbox"
        />
        <div class="flex gap-2">
          <Button
            :label="__('Cancel')"
            theme="gray"
            variant="outline"
            @click="closeForm"
          />
          <Button
            :label="editingProject ? __('Save') : __('Create')"
            theme="gray"
            variant="solid"
            :loading="saveProject.loading"
            @click="submitForm"
          />
        </div>
      </div>
      <p v-if="!projects.data?.length && !projects.loading" class="text-p-sm text-ink-gray-6">
        {{ __("No projects in this workspace yet.") }}
      </p>
      <div class="grid gap-3 sm:grid-cols-2 lg:grid-cols-3">
        <div
          v-for="project in projects.data"
          :key="project.name"
          class="rounded-lg border border-outline-gray-2 bg-surface-white p-4"
        >
          <div class="font-medium text-ink-gray-9">{{ project.project_name }}</div>
          <div class="text-p-xs text-ink-gray-5 mt-1">{{ project.name }}</div>
          <div
            v-if="!project.active"
            class="text-p-xs text-ink-gray-6 mt-1"
          >
            {{ __("Inactive") }}
          </div>
          <div v-if="canManage" class="mt-4 flex flex-wrap gap-2">
            <Button
              :label="__('Edit')"
              theme="gray"
              variant="outline"
              @click="openEdit(project)"
            />
            <Button
              :label="__('Delete')"
              theme="gray"
              variant="outline"
              @click="confirmDelete(project)"
            />
          </div>
          <div class="mt-4 flex flex-wrap gap-2">
            <Button
              :label="canManage ? __('Members') : __('Team')"
              theme="gray"
              variant="solid"
              @click="openMembers(project)"
            />
          </div>
        </div>
      </div>
    </div>
    <ProjectMembersDialog
      v-model="showMembersDialog"
      :project-name="membersProjectName"
    />
  </div>
</template>

<script setup lang="ts">
import { LayoutHeader } from "@/components";
import ProjectMembersDialog from "@/components/desk/ProjectMembersDialog.vue";
import { useOrganizationStore } from "@/stores/organization";
import { __ } from "@/translation";
import { globalStore } from "@/stores/globalStore";
import { Button, createResource, FormControl, toast } from "frappe-ui";
import { computed, reactive, ref, watch } from "vue";

interface ProjectRow {
  name: string;
  project_name: string;
  cc_organization: string;
  active: number;
}

const orgStore = useOrganizationStore();
const { $dialog } = globalStore();

const showMembersDialog = ref(false);
const membersProjectName = ref<string | null>(null);

const showForm = ref(false);
const editingProject = ref<ProjectRow | null>(null);
const form = reactive({
  project_name: "",
  active: true,
});

const canManage = computed(
  () =>
    orgStore.isInWorkspace &&
    !!orgStore.workspace.data?.can_manage_projects
);

const projects = createResource({
  url: "helpdesk.api.tenant.list_projects",
  params: () => ({
    organization: orgStore.activeOrganization,
    include_inactive: 1,
  }),
  auto: false,
});

watch(
  () => orgStore.activeOrganization,
  (org) => {
    if (org) projects.reload();
  },
  { immediate: true }
);

const saveProject = createResource({
  url: "helpdesk.api.tenant.create_project",
  auto: false,
});

const updateProject = createResource({
  url: "helpdesk.api.tenant.update_project",
  auto: false,
});

const removeProject = createResource({
  url: "helpdesk.api.tenant.delete_project",
  auto: false,
});

function openMembers(project: ProjectRow) {
  membersProjectName.value = project.name;
  showMembersDialog.value = true;
}

function openCreate() {
  editingProject.value = null;
  form.project_name = "";
  form.active = true;
  showForm.value = true;
}

function openEdit(project: ProjectRow) {
  editingProject.value = project;
  form.project_name = project.project_name;
  form.active = !!project.active;
  showForm.value = true;
}

function closeForm() {
  showForm.value = false;
  editingProject.value = null;
}

async function submitForm() {
  const org = orgStore.activeOrganization;
  if (!org || !form.project_name.trim()) {
    toast.error(__("Project name is required"));
    return;
  }
  try {
    if (editingProject.value) {
      await updateProject.submit({
        project: editingProject.value.name,
        project_name: form.project_name.trim(),
        active: form.active ? 1 : 0,
      });
      toast.success(__("Project updated"));
    } else {
      await saveProject.submit({
        organization: org,
        project_name: form.project_name.trim(),
      });
      toast.success(__("Project created"));
    }
    closeForm();
    projects.reload();
    orgStore.workspace.reload();
  } catch {
    toast.error(__("Could not save project"));
  }
}

function confirmDelete(project: ProjectRow) {
  $dialog({
    title: __("Delete project"),
    message: __("Delete project {0}? This cannot be undone.", [project.project_name]),
    actions: [
      {
        label: __("Delete"),
        variant: "solid",
        onClick: async ({ close }: { close: () => void }) => {
          close();
          try {
            await removeProject.submit({ project: project.name });
            toast.success(__("Project deleted"));
            projects.reload();
            orgStore.workspace.reload();
          } catch (e: { message?: string }) {
            toast.error(e?.message || __("Could not delete project"));
          }
        },
      },
    ],
  });
}
</script>
