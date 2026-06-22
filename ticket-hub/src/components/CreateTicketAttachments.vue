<script setup lang="ts">
import { ref } from "vue";
import { frappeUploadFile, type UploadedFile } from "@/api/frappe";

export interface TicketAttachment {
  name: string;
  file_name: string;
  file_url: string;
  file_type?: string;
}

const attachments = defineModel<TicketAttachment[]>({ default: () => [] });

const uploading = ref(false);
const uploadError = ref<string | null>(null);
const fileInput = ref<HTMLInputElement | null>(null);

const acceptTypes =
  "image/*,video/*,.pdf,.doc,.docx,.xls,.xlsx,.ppt,.pptx,.txt,.csv,.zip,.rar,.7z";

function openPicker() {
  fileInput.value?.click();
}

async function onFilesSelected(event: Event) {
  const input = event.target as HTMLInputElement;
  const files = input.files;
  if (!files?.length) return;

  uploading.value = true;
  uploadError.value = null;
  try {
    for (const file of Array.from(files)) {
      const uploaded = await frappeUploadFile(file, {
        folder: "Home",
        private: true,
      });
      attachments.value = [...attachments.value, toAttachment(uploaded)];
    }
  } catch (e) {
    uploadError.value = e instanceof Error ? e.message : "Upload failed";
  } finally {
    uploading.value = false;
    input.value = "";
  }
}

function toAttachment(file: UploadedFile): TicketAttachment {
  return {
    name: file.name || file.file_name,
    file_name: file.file_name,
    file_url: file.file_url,
    file_type: file.file_type,
  };
}

function remove(file: TicketAttachment) {
  attachments.value = attachments.value.filter((a) => a.file_url !== file.file_url);
}
</script>

<template>
  <div>
    <div class="text-body-2 text-medium-emphasis mb-2">Attachments</div>

    <div v-if="attachments.length" class="d-flex flex-wrap gap-2 mb-3">
      <v-chip
        v-for="file in attachments"
        :key="file.file_url"
        closable
        variant="tonal"
        @click:close="remove(file)"
      >
        <v-icon start icon="mdi-paperclip" size="small" />
        {{ file.file_name }}
      </v-chip>
    </div>

    <input
      ref="fileInput"
      type="file"
      multiple
      :accept="acceptTypes"
      class="d-none"
      @change="onFilesSelected"
    />

    <v-btn
      variant="outlined"
      prepend-icon="mdi-paperclip"
      :loading="uploading"
      @click="openPicker"
    >
      Add image, document, or video
    </v-btn>

    <p class="text-caption text-medium-emphasis mt-2 mb-0">
      Images, PDFs, Office documents, and common video formats (MP4, MOV, WebM).
    </p>

    <v-alert
      v-if="uploadError"
      type="error"
      variant="tonal"
      :text="uploadError"
      class="mt-3"
    />
  </div>
</template>
