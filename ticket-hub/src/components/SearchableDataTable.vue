<script setup lang="ts">
import { computed, ref, useAttrs, watch } from "vue";
import { useRoute } from "vue-router";
import {
  buildTableColumnStorageKey,
  useTableColumnVisibility,
  type TableColumnDef,
} from "@/composables/useTableColumnVisibility";

defineOptions({ inheritAttrs: false });

const props = withDefaults(
  defineProps<{
    hideSearch?: boolean;
    hideColumnPicker?: boolean;
    columnStorageKey?: string;
    searchLabel?: string;
    searchPlaceholder?: string;
    /** When true, search field spans the toolbar row (issue list / members pages). */
    fullWidthSearch?: boolean;
    searchWidth?: string | number;
  }>(),
  {
    hideSearch: false,
    hideColumnPicker: false,
    searchLabel: "Search",
    searchPlaceholder: "Search table…",
    fullWidthSearch: false,
    searchWidth: 320,
  }
);

const route = useRoute();
const attrs = useAttrs();
const search = ref("");
const columnMenu = ref(false);

const rawHeaders = computed(() => {
  const headers = attrs.headers as TableColumnDef[] | undefined;
  return Array.isArray(headers) ? headers.filter((column) => column.key) : [];
});

const resolvedColumnStorageKey = computed(() => {
  if (props.columnStorageKey) return props.columnStorageKey;
  return buildTableColumnStorageKey(route.path, rawHeaders.value);
});

const showColumnPicker = computed(
  () => !props.hideColumnPicker && rawHeaders.value.length > 0
);

const { allColumns, visibleColumns, visibility, toggleColumn } = useTableColumnVisibility(
  () => resolvedColumnStorageKey.value,
  () => rawHeaders.value
);

watch(rawHeaders, () => {
  columnMenu.value = false;
});

function flattenValues(value: unknown): string[] {
  if (value == null) return [];
  if (typeof value === "string" || typeof value === "number" || typeof value === "boolean") {
    return [String(value)];
  }
  if (Array.isArray(value)) return value.flatMap(flattenValues);
  if (typeof value === "object") {
    return Object.values(value as Record<string, unknown>).flatMap(flattenValues);
  }
  return [];
}

function rowMatches(item: unknown, query: string): boolean {
  if (!query) return true;
  const haystack = flattenValues(item).join(" ").toLowerCase();
  return haystack.includes(query.toLowerCase());
}

const tableItems = computed(() => {
  const items = (attrs.items as unknown[] | undefined) ?? [];
  const q = search.value.trim();
  if (!q) return items;
  return items.filter((item) => rowMatches(item, q));
});

const tableHeaders = computed(() =>
  showColumnPicker.value ? visibleColumns.value : rawHeaders.value
);

const tableAttrs = computed(() => {
  const { items: _items, headers: _headers, ...rest } = attrs;
  return {
    ...rest,
    headers: tableHeaders.value,
  };
});

const searchFieldStyle = computed(() => {
  if (props.fullWidthSearch) return undefined;
  const width = props.searchWidth;
  return {
    maxWidth: typeof width === "number" ? `${width}px` : width,
  };
});
</script>

<template>
  <div
    class="searchable-data-table"
    :class="{ 'searchable-data-table--full-width': fullWidthSearch }"
  >
    <div
      v-if="!hideSearch || showColumnPicker"
      class="searchable-data-table__toolbar d-flex flex-wrap align-center ar-inline-gap"
    >
      <v-text-field
        v-if="!hideSearch"
        v-model="search"
        :label="searchLabel"
        :placeholder="searchPlaceholder"
        prepend-inner-icon="mdi-magnify"
        density="comfortable"
        variant="outlined"
        hide-details
        clearable
        class="searchable-data-table__search"
        :style="searchFieldStyle"
        aria-label="Search table"
      />
      <v-menu
        v-if="showColumnPicker"
        v-model="columnMenu"
        class="ms-3 flex-shrink-0"
        :close-on-content-click="false"
        location="bottom end"
      >
        <template #activator="{ props: menuProps }">
          <v-btn
            v-bind="menuProps"
            variant="tonal"
            size="small"
            prepend-icon="mdi-table-column"
          >
            Columns
          </v-btn>
        </template>
        <v-card min-width="260">
          <v-card-title class="text-subtitle-2">Visible columns</v-card-title>
          <v-divider />
          <v-list density="compact">
            <v-list-item v-for="column in allColumns" :key="column.key">
              <template #prepend>
                <v-checkbox
                  :model-value="visibility[column.key] !== false"
                  hide-details
                  density="compact"
                  @update:model-value="toggleColumn(column.key, !!$event)"
                />
              </template>
              <v-list-item-title>{{ column.title }}</v-list-item-title>
            </v-list-item>
          </v-list>
        </v-card>
      </v-menu>
    </div>
    <v-data-table v-bind="tableAttrs" :items="tableItems">
      <template v-for="(_, slotName) in $slots" #[slotName]="slotProps">
        <slot :name="slotName" v-bind="slotProps ?? {}" />
      </template>
    </v-data-table>
  </div>
</template>

<style scoped>
.searchable-data-table__search {
  flex: 1 1 auto;
  min-width: 12rem;
}

.searchable-data-table--full-width .searchable-data-table__search {
  width: 100%;
  max-width: none;
}
</style>
