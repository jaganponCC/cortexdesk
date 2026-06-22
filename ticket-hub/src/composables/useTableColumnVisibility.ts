import { computed, ref, watch, type Ref } from "vue";
import { getBoot } from "@/api/frappe";

export interface TableColumnDef {
  title: string;
  key: string;
  [key: string]: unknown;
}

function readStoredVisibility(storageKey: string): Record<string, boolean> | null {
  try {
    const raw = localStorage.getItem(storageKey);
    return raw ? (JSON.parse(raw) as Record<string, boolean>) : null;
  } catch {
    return null;
  }
}

function writeStoredVisibility(storageKey: string, value: Record<string, boolean>) {
  localStorage.setItem(storageKey, JSON.stringify(value));
}

export function useTableColumnVisibility(
  storageKey: Ref<string> | (() => string),
  columns: () => TableColumnDef[]
) {
  const visibility = ref<Record<string, boolean>>({});

  function resolveStorageKey() {
    return typeof storageKey === "function" ? storageKey() : storageKey.value;
  }

  function syncVisibility() {
    const cols = columns().filter((column) => column.key);
    const keys = cols.map((column) => column.key);
    const stored = readStoredVisibility(resolveStorageKey());
    const next: Record<string, boolean> = {};
    for (const key of keys) {
      next[key] = stored?.[key] ?? true;
    }
    visibility.value = next;
  }

  watch(columns, syncVisibility, { immediate: true, deep: true });

  watch(
    () => resolveStorageKey(),
    () => syncVisibility()
  );

  const allColumns = computed(() => columns().filter((column) => column.key));

  const visibleColumns = computed(() => {
    const visible = allColumns.value.filter(
      (column) => visibility.value[column.key] !== false
    );
    return visible.length ? visible : allColumns.value.slice(0, 1);
  });

  function toggleColumn(key: string, visible: boolean) {
    const nextVisible = allColumns.value.filter(
      (column) =>
        column.key === key ? visible : visibility.value[column.key] !== false
    );
    if (!nextVisible.length) return;
    visibility.value = { ...visibility.value, [key]: visible };
    writeStoredVisibility(resolveStorageKey(), visibility.value);
  }

  return {
    allColumns,
    visibleColumns,
    visibility,
    toggleColumn,
  };
}

export function buildTableColumnStorageKey(scope: string, columns: TableColumnDef[]) {
  const user = getBoot().session_user || "guest";
  const keys = columns.map((column) => column.key).join("|");
  return `ticket-hub:table-columns:${user}:${scope}:${keys}`;
}
