<template>
  <div class="flex flex-col gap-2">
    <span class="block text-sm text-ink-gray-6">{{ __("Attachments") }}</span>
    <div class="flex flex-wrap gap-2">
      <AttachmentItem
        v-for="a in attachments"
        :key="a.file_url || a.name"
        :label="a.file_name"
        :url="previewUrl(a)"
      >
        <template #suffix>
          <LucideX
            class="size-4 cursor-pointer"
            @click.stop="remove(a)"
          />
        </template>
      </AttachmentItem>
    </div>
    <FileUploader
      :upload-args="uploadArgs"
      :fileTypes="FILE_TYPES"
      @success="onUpload"
      @failure="() => toast.error(__('Error uploading file'))"
    >
      <template #default="{ openFileSelector, uploading }">
        <Button
          theme="gray"
          variant="outline"
          :loading="uploading"
          @click="openFileSelector()"
        >
          <template #icon>
            <LucidePaperclip class="size-4" />
          </template>
          <span>{{ __("Add image, document, or video") }}</span>
        </Button>
      </template>
    </FileUploader>
    <p class="text-p-xs text-ink-gray-5">
      {{
        __(
          "Images, PDFs, Office documents, and common video formats (MP4, MOV, WebM)."
        )
      }}
    </p>
  </div>
</template>

<script setup lang="ts">
import { AttachmentItem } from "@/components";
import { __ } from "@/translation";
import type { File } from "@/types";
import { removeAttachmentFromServer } from "@/utils";
import { Button, FileUploader, toast } from "frappe-ui";
import LucidePaperclip from "~icons/lucide/paperclip";
import LucideX from "~icons/lucide/x";

const FILE_TYPES = [
  "image/*",
  "video/*",
  ".pdf",
  ".doc",
  ".docx",
  ".xls",
  ".xlsx",
  ".ppt",
  ".pptx",
  ".txt",
  ".csv",
  ".zip",
  ".rar",
  ".7z",
];

const props = defineProps<{
  attachments: File[];
}>();

const emit = defineEmits<{
  (e: "update:attachments", value: File[]): void;
}>();

const uploadArgs = {
  folder: "Home/Helpdesk",
  private: true,
};

function previewUrl(file: File) {
  const t = (file.file_type || "").toUpperCase();
  if (["MOV", "MP4", "WEBM", "MKV"].includes(t)) return null;
  return file.file_url;
}

function onUpload(file: File) {
  emit("update:attachments", [...props.attachments, file]);
}

function remove(file: File) {
  emit(
    "update:attachments",
    props.attachments.filter((b) => b.file_url !== file.file_url)
  );
  if (file.name) {
    removeAttachmentFromServer(file.name);
  }
}
</script>
