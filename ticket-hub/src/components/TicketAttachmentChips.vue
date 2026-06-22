<script setup lang="ts">
export interface TicketFileAttachment {
  name?: string;
  file_name: string;
  file_url: string;
}

defineProps<{
  attachments: TicketFileAttachment[];
}>();

function fileHref(url: string) {
  if (!url) return "#";
  return url.startsWith("http") ? url : url;
}

function isImage(name: string) {
  return /\.(png|jpe?g|gif|webp|svg)$/i.test(name);
}
</script>

<template>
  <div v-if="attachments.length" class="ticket-attachment-chips d-flex flex-wrap gap-2 mt-2">
    <template v-for="file in attachments" :key="file.file_url || file.name">
      <a
        v-if="isImage(file.file_name)"
        :href="fileHref(file.file_url)"
        target="_blank"
        rel="noopener noreferrer"
        class="ticket-attachment-image"
      >
        <img :src="fileHref(file.file_url)" :alt="file.file_name" loading="lazy" />
      </a>
      <v-chip
        v-else
        :href="fileHref(file.file_url)"
        tag="a"
        target="_blank"
        rel="noopener noreferrer"
        variant="tonal"
        size="small"
        prepend-icon="mdi-paperclip"
      >
        {{ file.file_name }}
      </v-chip>
    </template>
  </div>
</template>

<style scoped>
.ticket-attachment-image img {
  max-width: 220px;
  max-height: 160px;
  border-radius: 8px;
  border: 1px solid rgba(0, 0, 0, 0.08);
  object-fit: cover;
}
</style>
