<script setup lang="ts">
import { onMounted, ref } from "vue";
import { frappeCall } from "@/api/frappe";

const props = defineProps<{ articleId: string }>();

interface VersionRow {
  name: string;
  creation?: string;
  owner?: string;
  changed_fields?: string[];
  title?: string;
  status?: string;
}

interface VersionDetail {
  name: string;
  creation?: string;
  owner?: string;
  changed: Record<string, { old: unknown; new: unknown }>;
}

const versions = ref<VersionRow[]>([]);
const loading = ref(false);
const expanded = ref<string | null>(null);
const detail = ref<VersionDetail | null>(null);
const detailLoading = ref(false);

function formatDate(value?: string) {
  if (!value) return "";
  try {
    return new Date(value).toLocaleString();
  } catch {
    return value;
  }
}

async function loadVersions() {
  if (!props.articleId) return;
  loading.value = true;
  try {
    versions.value = await frappeCall<VersionRow[]>(
      "helpdesk.api.knowledge_base.get_article_versions",
      { name: props.articleId, limit: 15 }
    );
  } catch {
    versions.value = [];
  } finally {
    loading.value = false;
  }
}

async function toggleVersion(versionId: string) {
  if (expanded.value === versionId) {
    expanded.value = null;
    detail.value = null;
    return;
  }
  expanded.value = versionId;
  detailLoading.value = true;
  detail.value = null;
  try {
    detail.value = await frappeCall<VersionDetail>(
      "helpdesk.api.knowledge_base.get_article_version",
      { name: props.articleId, version: versionId }
    );
  } finally {
    detailLoading.value = false;
  }
}

onMounted(loadVersions);
</script>

<template>
  <div class="gitlab-kb__panel mt-4" data-testid="kb-version-history">
    <h3 class="gitlab-kb__panel-title">Version history</h3>
    <v-skeleton-loader v-if="loading" type="list-item@2" />
    <p v-else-if="!versions.length" class="text-body-2 text-medium-emphasis mb-0">
      No revisions yet. Save the article to create a version.
    </p>
    <v-list v-else density="compact" class="pa-0 bg-transparent">
      <v-list-item
        v-for="row in versions"
        :key="row.name"
        class="border rounded mb-2"
        data-testid="kb-version-row"
        @click="toggleVersion(row.name)"
      >
        <v-list-item-title class="text-body-2">
          {{ formatDate(row.creation) }}
        </v-list-item-title>
        <v-list-item-subtitle>
          {{ row.owner || "—" }}
          <span v-if="row.changed_fields?.length">
            · {{ row.changed_fields.join(", ") }}
          </span>
        </v-list-item-subtitle>
        <div
          v-if="expanded === row.name"
          class="text-body-2 mt-2"
          data-testid="kb-version-detail"
        >
          <v-skeleton-loader v-if="detailLoading" type="text@2" />
          <div v-else-if="detail?.changed">
            <div v-for="(change, field) in detail.changed" :key="field" class="mb-2">
              <strong>{{ field }}</strong>
              <div class="text-medium-emphasis">{{ change.old }} → {{ change.new }}</div>
            </div>
          </div>
        </div>
      </v-list-item>
    </v-list>
  </div>
</template>
