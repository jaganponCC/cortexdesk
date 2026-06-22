<script setup lang="ts">
import { Node, mergeAttributes } from "@tiptap/core";
import Image from "@tiptap/extension-image";
import Link from "@tiptap/extension-link";
import Placeholder from "@tiptap/extension-placeholder";
import StarterKit from "@tiptap/starter-kit";
import { Editor, EditorContent } from "@tiptap/vue-3";
import { onBeforeUnmount, ref, watch } from "vue";
import { frappeUploadFile } from "@/api/frappe";

const VideoEmbed = Node.create({
  name: "video",
  group: "block",
  atom: true,
  addAttributes() {
    return {
      src: { default: null },
      controls: { default: true },
    };
  },
  parseHTML() {
    return [{ tag: "video" }];
  },
  renderHTML({ HTMLAttributes }) {
    return [
      "video",
      mergeAttributes(HTMLAttributes, {
        controls: "controls",
        class: "kb-video",
        style: "max-width:100%;height:auto",
      }),
    ];
  },
});

const IframeEmbed = Node.create({
  name: "iframe",
  group: "block",
  atom: true,
  addAttributes() {
    return {
      src: { default: null },
      allowfullscreen: { default: true },
    };
  },
  parseHTML() {
    return [{ tag: "iframe" }];
  },
  renderHTML({ HTMLAttributes }) {
    return [
      "iframe",
      mergeAttributes(HTMLAttributes, {
        class: "kb-iframe",
        style: "width:100%;aspect-ratio:16/9;border:0",
        allowfullscreen: "true",
      }),
    ];
  },
});

const props = withDefaults(
  defineProps<{
    modelValue?: string;
    articleId?: string;
    placeholder?: string;
    label?: string;
    minHeight?: string;
    disabled?: boolean;
  }>(),
  {
    modelValue: "",
    placeholder: "Write your article…",
    label: "",
    minHeight: "320px",
    disabled: false,
  }
);

const emit = defineEmits<{
  "update:modelValue": [value: string];
}>();

const imageInput = ref<HTMLInputElement | null>(null);
const fileInput = ref<HTMLInputElement | null>(null);
const videoInput = ref<HTMLInputElement | null>(null);
const uploading = ref(false);
const editor = ref<Editor | null>(null);

function initEditor() {
  editor.value?.destroy();
  editor.value = new Editor({
    content: props.modelValue || "",
    editable: !props.disabled,
    extensions: [
      StarterKit,
      Link.configure({ openOnClick: false, autolink: true }),
      Image.configure({ inline: false, allowBase64: false }),
      VideoEmbed,
      IframeEmbed,
      Placeholder.configure({ placeholder: props.placeholder }),
    ],
    onUpdate: ({ editor: ed }) => {
      emit("update:modelValue", ed.getHTML());
    },
  });
}

watch(
  () => props.modelValue,
  (val) => {
    if (!editor.value) return;
    const current = editor.value.getHTML();
    if (val !== current) editor.value.commands.setContent(val || "", false);
  }
);

watch(
  () => props.disabled,
  (val) => editor.value?.setEditable(!val)
);

initEditor();
onBeforeUnmount(() => editor.value?.destroy());

function runCmd(action: () => void) {
  if (props.disabled || uploading.value) return;
  action();
}

function youtubeId(url: string) {
  const match = url.match(
    /(?:youtube\.com\/(?:watch\?v=|embed\/)|youtu\.be\/)([\w-]{11})/
  );
  return match?.[1];
}

async function uploadAndEmbed(file: File) {
  if (!props.articleId) return;
  uploading.value = true;
  try {
    const result = await frappeUploadFile(file, {
      doctype: "HD Article",
      docname: props.articleId,
      private: false,
    });
    const url = result.file_url;
    const name = result.file_name || file.name;

    if (file.type.startsWith("image/")) {
      editor.value?.chain().focus().setImage({ src: url, alt: name }).run();
    } else if (file.type.startsWith("video/")) {
      editor.value
        ?.chain()
        .focus()
        .insertContent(`<video src="${url}" controls class="kb-video"></video>`)
        .run();
    } else {
      editor.value
        ?.chain()
        .focus()
        .insertContent(
          `<p><a href="${url}" target="_blank" rel="noopener noreferrer">${name}</a></p>`
        )
        .run();
    }
  } finally {
    uploading.value = false;
  }
}

async function onImageSelected(event: Event) {
  const input = event.target as HTMLInputElement;
  const file = input.files?.[0];
  input.value = "";
  if (file) await uploadAndEmbed(file);
}

async function onFileSelected(event: Event) {
  const input = event.target as HTMLInputElement;
  const files = Array.from(input.files || []);
  input.value = "";
  for (const file of files) await uploadAndEmbed(file);
}

async function onVideoSelected(event: Event) {
  const input = event.target as HTMLInputElement;
  const file = input.files?.[0];
  input.value = "";
  if (file) await uploadAndEmbed(file);
}

function insertYoutube() {
  const url = window.prompt("YouTube URL");
  if (!url) return;
  const id = youtubeId(url);
  if (!id) {
    window.alert("Could not parse YouTube URL.");
    return;
  }
  editor.value
    ?.chain()
    .focus()
    .insertContent(
      `<iframe src="https://www.youtube.com/embed/${id}" class="kb-iframe"></iframe>`
    )
    .run();
}
</script>

<template>
  <div class="article-rte" role="group" :aria-label="label || 'Article editor'">
    <label v-if="label" class="article-rte__label text-caption text-medium-emphasis">
      {{ label }}
    </label>

    <div class="article-rte__toolbar" role="toolbar" aria-label="Formatting">
      <v-btn
        size="x-small"
        variant="text"
        icon="mdi-format-bold"
        aria-label="Bold"
        :disabled="disabled || uploading"
        @click="runCmd(() => editor?.chain().focus().toggleBold().run())"
      />
      <v-btn
        size="x-small"
        variant="text"
        icon="mdi-format-italic"
        aria-label="Italic"
        :disabled="disabled || uploading"
        @click="runCmd(() => editor?.chain().focus().toggleItalic().run())"
      />
      <v-btn
        size="x-small"
        variant="text"
        icon="mdi-format-header-2"
        aria-label="Heading"
        :disabled="disabled || uploading"
        @click="runCmd(() => editor?.chain().focus().toggleHeading({ level: 2 }).run())"
      />
      <v-btn
        size="x-small"
        variant="text"
        icon="mdi-format-list-bulleted"
        aria-label="Bullet list"
        :disabled="disabled || uploading"
        @click="runCmd(() => editor?.chain().focus().toggleBulletList().run())"
      />
      <v-btn
        size="x-small"
        variant="text"
        icon="mdi-format-list-numbered"
        aria-label="Numbered list"
        :disabled="disabled || uploading"
        @click="runCmd(() => editor?.chain().focus().toggleOrderedList().run())"
      />
      <v-btn
        size="x-small"
        variant="text"
        icon="mdi-link-variant"
        aria-label="Insert link"
        :disabled="disabled || uploading"
        @click="
          runCmd(() => {
            const url = window.prompt('URL');
            if (url) editor?.chain().focus().setLink({ href: url }).run();
          })
        "
      />
      <v-divider vertical class="mx-1" />
      <v-btn
        size="x-small"
        variant="tonal"
        prepend-icon="mdi-image-outline"
        aria-label="Insert image"
        :disabled="disabled || uploading || !articleId"
        :loading="uploading"
        @click="imageInput?.click()"
      >
        Image
      </v-btn>
      <v-btn
        size="x-small"
        variant="tonal"
        prepend-icon="mdi-file-document-outline"
        aria-label="Attach document"
        :disabled="disabled || uploading || !articleId"
        @click="fileInput?.click()"
      >
        File
      </v-btn>
      <v-btn
        size="x-small"
        variant="tonal"
        prepend-icon="mdi-video-outline"
        aria-label="Insert video"
        :disabled="disabled || uploading || !articleId"
        @click="videoInput?.click()"
      >
        Video
      </v-btn>
      <v-btn
        size="x-small"
        variant="tonal"
        prepend-icon="mdi-youtube"
        aria-label="Embed YouTube"
        :disabled="disabled || uploading"
        @click="insertYoutube"
      >
        YouTube
      </v-btn>
      <input
        ref="imageInput"
        type="file"
        accept="image/*"
        class="d-none"
        tabindex="-1"
        @change="onImageSelected"
      />
      <input
        ref="fileInput"
        type="file"
        multiple
        accept=".pdf,.doc,.docx,.xls,.xlsx,.ppt,.pptx,.txt,.csv,.zip"
        class="d-none"
        tabindex="-1"
        @change="onFileSelected"
      />
      <input
        ref="videoInput"
        type="file"
        accept="video/*"
        class="d-none"
        tabindex="-1"
        @change="onVideoSelected"
      />
    </div>

    <EditorContent
      :editor="editor"
      class="article-rte__content"
      :style="{ minHeight }"
      :aria-disabled="disabled"
    />
  </div>
</template>

<style scoped>
.article-rte__label {
  display: block;
  margin-bottom: 4px;
}

.article-rte__toolbar {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: 2px;
  padding: 4px 6px;
  border: 1px solid rgba(var(--v-border-color), var(--v-border-opacity));
  border-bottom: none;
  border-radius: 6px 6px 0 0;
  background: rgb(var(--v-theme-surface));
}

.article-rte__content {
  border: 1px solid rgba(var(--v-border-color), var(--v-border-opacity));
  border-radius: 0 0 6px 6px;
  padding: 12px 14px;
  background: rgb(var(--v-theme-surface));
}

.article-rte__content :deep(.ProseMirror) {
  outline: none;
  min-height: inherit;
  font-size: 0.9375rem;
  line-height: 1.6;
}

.article-rte__content :deep(.ProseMirror img) {
  max-width: 100%;
  height: auto;
  border-radius: 4px;
  margin: 8px 0;
}

.article-rte__content :deep(.ProseMirror video.kb-video),
.article-rte__content :deep(.ProseMirror iframe.kb-iframe) {
  display: block;
  max-width: 100%;
  margin: 12px 0;
  border-radius: 4px;
}

.article-rte__content :deep(.ProseMirror p.is-editor-empty:first-child::before) {
  color: rgba(var(--v-theme-on-surface), 0.45);
  content: attr(data-placeholder);
  float: left;
  height: 0;
  pointer-events: none;
}
</style>
