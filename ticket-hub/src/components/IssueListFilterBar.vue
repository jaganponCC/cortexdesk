<script setup lang="ts">
import { computed } from "vue";
import type { TicketViewRow } from "@/stores/ticketViews";

const props = withDefaults(
  defineProps<{
    viewMode: "list" | "kanban";
    activeView: string | null;
    views: TicketViewRow[];
    filterCount?: number;
    kanbanField?: string;
    kanbanFieldOptions?: { title: string; value: string }[];
    overdueOnly?: boolean;
    hasMilestones?: boolean;
    milestoneOptions?: { title: string; value: string }[];
    selectedMilestone?: string | null;
    listGroupBy?: "none" | "assignee";
    canDeleteActiveView?: boolean;
  }>(),
  {
    filterCount: 0,
    kanbanField: "status",
    kanbanFieldOptions: () => [],
    overdueOnly: false,
    hasMilestones: false,
    milestoneOptions: () => [],
    selectedMilestone: null,
    listGroupBy: "none",
    canDeleteActiveView: false,
  }
);

const emit = defineEmits<{
  "update:viewMode": [value: "list" | "kanban"];
  "update:kanbanField": [value: string];
  "select-view": [name: string | null];
  "open-filters": [];
  "open-columns": [];
  "set-group-by": [value: "none" | "assignee"];
  "set-milestone": [value: string | null];
  "toggle-overdue": [];
  "save-view": [];
  "delete-view": [];
  "export-csv": [];
  "import-csv": [];
}>();

const MAX_VISIBLE_TABS = 5;

const listViews = computed(() =>
  props.views
    .filter((view) => view.type !== "kanban")
    .sort((a, b) => {
      const pinDiff = (b.pinned ? 1 : 0) - (a.pinned ? 1 : 0);
      if (pinDiff !== 0) return pinDiff;
      const stdDiff = (b.is_standard ? 1 : 0) - (a.is_standard ? 1 : 0);
      if (stdDiff !== 0) return stdDiff;
      return (a.label || a.name).localeCompare(b.label || b.name);
    })
);

const visibleViewTabs = computed(() => listViews.value.slice(0, MAX_VISIBLE_TABS));
const overflowViewTabs = computed(() => listViews.value.slice(MAX_VISIBLE_TABS));

const overflowActive = computed(() =>
  overflowViewTabs.value.some((view) => view.name === props.activeView)
);

function selectView(name: string | null) {
  emit("select-view", name);
}

function setViewMode(mode: "list" | "kanban") {
  emit("update:viewMode", mode);
}
</script>

<template>
  <div class="gitlab-issue-list__filter-bar">
    <div v-if="viewMode === 'list'" class="gitlab-view-tabs" role="tablist" aria-label="Issue views">
      <button
        type="button"
        role="tab"
        class="gitlab-view-tabs__tab"
        :class="{ 'gitlab-view-tabs__tab--active': !activeView }"
        :aria-selected="!activeView"
        @click="selectView(null)"
      >
        All
      </button>
      <button
        v-for="view in visibleViewTabs"
        :key="view.name"
        type="button"
        role="tab"
        class="gitlab-view-tabs__tab"
        :class="{ 'gitlab-view-tabs__tab--active': activeView === view.name }"
        :aria-selected="activeView === view.name"
        @click="selectView(view.name)"
      >
        {{ view.label }}
      </button>
      <v-menu v-if="overflowViewTabs.length" location="bottom start">
        <template #activator="{ props: menuProps }">
          <button
            v-bind="menuProps"
            type="button"
            class="gitlab-view-tabs__tab gitlab-view-tabs__tab--more"
            :class="{ 'gitlab-view-tabs__tab--active': overflowActive }"
          >
            More
            <v-icon icon="mdi-chevron-down" size="16" class="ms-1" />
          </button>
        </template>
        <v-list density="compact" min-width="200">
          <v-list-item
            v-for="view in overflowViewTabs"
            :key="view.name"
            :title="view.label"
            :active="activeView === view.name"
            @click="selectView(view.name)"
          />
        </v-list>
      </v-menu>
    </div>

    <div v-else class="gitlab-view-tabs" role="tablist" aria-label="Board grouping">
      <button
        v-for="opt in kanbanFieldOptions"
        :key="opt.value"
        type="button"
        role="tab"
        class="gitlab-view-tabs__tab"
        :class="{ 'gitlab-view-tabs__tab--active': kanbanField === opt.value }"
        :aria-selected="kanbanField === opt.value"
        @click="emit('update:kanbanField', opt.value)"
      >
        {{ opt.title.replace(/^By /, "") }}
      </button>
    </div>

    <div class="gitlab-issue-list__actions">
      <v-btn
        v-if="viewMode === 'list'"
        icon
        variant="text"
        size="small"
        aria-label="Filter issues"
        class="gitlab-issue-list__icon-btn"
        @click="emit('open-filters')"
      >
        <v-badge
          v-if="filterCount"
          :content="filterCount"
          color="primary"
          floating
        >
          <v-icon icon="mdi-filter-variant" size="20" />
        </v-badge>
        <v-icon v-else icon="mdi-filter-variant" size="20" />
      </v-btn>

      <div class="gitlab-segmented" role="group" aria-label="View mode">
        <button
          type="button"
          class="gitlab-segmented__btn"
          :class="{ 'gitlab-segmented__btn--active': viewMode === 'list' }"
          aria-label="List view"
          @click="setViewMode('list')"
        >
          <v-icon icon="mdi-format-list-bulleted" size="18" />
        </button>
        <button
          type="button"
          class="gitlab-segmented__btn"
          :class="{ 'gitlab-segmented__btn--active': viewMode === 'kanban' }"
          aria-label="Board view"
          @click="setViewMode('kanban')"
        >
          <v-icon icon="mdi-view-column" size="18" />
        </button>
      </div>

      <v-menu location="bottom end">
        <template #activator="{ props: menuProps }">
          <v-btn
            v-bind="menuProps"
            icon
            variant="text"
            size="small"
            aria-label="More actions"
            class="gitlab-issue-list__icon-btn"
          >
            <v-icon icon="mdi-dots-vertical" size="20" />
          </v-btn>
        </template>
        <v-list density="compact" min-width="220">
          <template v-if="viewMode === 'list'">
            <v-list-subheader>Display</v-list-subheader>
            <v-list-item
              title="No grouping"
              :active="listGroupBy === 'none'"
              @click="emit('set-group-by', 'none')"
            />
            <v-list-item
              title="Group by assignee"
              :active="listGroupBy === 'assignee'"
              @click="emit('set-group-by', 'assignee')"
            />
            <v-list-item title="Columns…" @click="emit('open-columns')" />
            <v-list-item
              :title="overdueOnly ? 'Clear overdue filter' : 'Overdue only'"
              @click="emit('toggle-overdue')"
            />
            <v-divider class="my-1" />
            <v-list-subheader>Views</v-list-subheader>
            <v-list-item title="Save current view…" prepend-icon="mdi-content-save-outline" @click="emit('save-view')" />
            <v-list-item
              v-if="canDeleteActiveView && activeView"
              title="Delete saved view"
              prepend-icon="mdi-delete-outline"
              @click="emit('delete-view')"
            />
            <v-divider class="my-1" />
            <v-list-subheader>Data</v-list-subheader>
            <v-list-item title="Export CSV" prepend-icon="mdi-download" @click="emit('export-csv')" />
            <v-list-item title="Import CSV" prepend-icon="mdi-upload" @click="emit('import-csv')" />
            <template v-if="hasMilestones && milestoneOptions.length">
              <v-divider class="my-1" />
              <v-list-subheader>Milestone</v-list-subheader>
              <v-list-item
                title="All milestones"
                :active="!selectedMilestone"
                @click="emit('set-milestone', null)"
              />
              <v-list-item
                v-for="milestone in milestoneOptions"
                :key="milestone.value"
                :title="milestone.title"
                :active="selectedMilestone === milestone.value"
                @click="emit('set-milestone', milestone.value)"
              />
            </template>
          </template>
          <template v-else>
            <v-list-item title="Switch to list" prepend-icon="mdi-format-list-bulleted" @click="setViewMode('list')" />
          </template>
        </v-list>
      </v-menu>
    </div>
  </div>
</template>
