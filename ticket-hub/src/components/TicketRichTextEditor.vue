<script setup lang="ts">
import { computed, onBeforeUnmount, onMounted, ref, watch } from "vue";
import { Editor, EditorContent } from "@tiptap/vue-3";
import StarterKit from "@tiptap/starter-kit";
import Placeholder from "@tiptap/extension-placeholder";
import Link from "@tiptap/extension-link";

export interface MentionAgent {
  id: string;
  label: string;
}

const props = withDefaults(
  defineProps<{
    modelValue?: string;
    placeholder?: string;
    label?: string;
    minHeight?: string;
    disabled?: boolean;
    enableMentions?: boolean;
    mentionAgents?: MentionAgent[];
  }>(),
  {
    modelValue: "",
    placeholder: "Write here…",
    label: "",
    minHeight: "120px",
    disabled: false,
    enableMentions: false,
    mentionAgents: () => [],
  }
);

const emit = defineEmits<{
  "update:modelValue": [value: string];
}>();

const fileInput = ref<HTMLInputElement | null>(null);
const pendingFiles = ref<File[]>([]);
const editor = ref<Editor | null>(null);
const mentionOpen = ref(false);
const mentionQuery = ref("");
const mentionAnchor = ref({ top: 0, left: 0 });

const filteredMentions = computed(() => {
  const q = mentionQuery.value.trim().toLowerCase();
  const agents = props.mentionAgents || [];
  if (!q) return agents.slice(0, 8);
  return agents
    .filter(
      (agent) =>
        agent.label.toLowerCase().includes(q) || agent.id.toLowerCase().includes(q)
    )
    .slice(0, 8);
});

function initEditor() {
  editor.value?.destroy();
  editor.value = new Editor({
    content: props.modelValue || "",
    editable: !props.disabled,
    extensions: [
      StarterKit,
      Link.configure({ openOnClick: false }),
      Placeholder.configure({ placeholder: props.placeholder }),
    ],
    onUpdate: ({ editor: ed }) => {
      emit("update:modelValue", ed.getHTML());
    },
    editorProps: {
      handleKeyDown: (_view, event) => {
        if (!props.enableMentions) return false;
        if (mentionOpen.value && event.key === "Escape") {
          mentionOpen.value = false;
          return true;
        }
        return false;
      },
    },
  });
}

function updateMentionMenu() {
  if (!props.enableMentions || !editor.value) return;
  const { state } = editor.value;
  const { from } = state.selection;
  const textBefore = state.doc.textBetween(Math.max(0, from - 40), from, "\n", "\n");
  const match = textBefore.match(/@([\w.@+-]*)$/);
  if (!match) {
    mentionOpen.value = false;
    return;
  }
  mentionQuery.value = match[1] || "";
  const coords = editor.value.view.coordsAtPos(from);
  mentionAnchor.value = { top: coords.bottom + 4, left: coords.left };
  mentionOpen.value = filteredMentions.value.length > 0;
}

function insertMention(agent: MentionAgent) {
  if (!editor.value) return;
  const { state } = editor.value;
  const { from } = state.selection;
  const textBefore = state.doc.textBetween(Math.max(0, from - 40), from, "\n", "\n");
  const match = textBefore.match(/@([\w.@+-]*)$/);
  const deleteFrom = match ? from - match[0].length : from;
  const html = `<span class="mention" data-type="mention" data-id="${agent.id}" data-label="${agent.label}">@${agent.label}</span>&nbsp;`;
  editor.value
    .chain()
    .focus()
    .deleteRange({ from: deleteFrom, to: from })
    .insertContent(html)
    .run();
  mentionOpen.value = false;
  mentionQuery.value = "";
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

onMounted(() => {
  editor.value?.on("transaction", updateMentionMenu);
});

onBeforeUnmount(() => {
  editor.value?.off("transaction", updateMentionMenu);
  editor.value?.destroy();
});

function runCmd(action: () => void) {
  if (props.disabled) return;
  action();
}

function pickFiles() {
  fileInput.value?.click();
}

function onFilesSelected(event: Event) {
  const input = event.target as HTMLInputElement;
  const files = Array.from(input.files || []);
  pendingFiles.value = [...pendingFiles.value, ...files];
  input.value = "";
}

function removeFile(index: number) {
  pendingFiles.value.splice(index, 1);
}

defineExpose({
  getFiles: () => [...pendingFiles.value],
  clearFiles: () => {
    pendingFiles.value = [];
  },
});
</script>

<template>
  <div class="ticket-rte" role="group" :aria-label="label || 'Rich text editor'">
    <label v-if="label" class="ticket-rte__label text-caption text-medium-emphasis">
      {{ label }}
    </label>

    <div class="ticket-rte__toolbar" role="toolbar" aria-label="Formatting">
      <v-btn
        size="x-small"
        variant="text"
        icon="mdi-format-bold"
        aria-label="Bold"
        :disabled="disabled"
        @click="runCmd(() => editor?.chain().focus().toggleBold().run())"
      />
      <v-btn
        size="x-small"
        variant="text"
        icon="mdi-format-italic"
        aria-label="Italic"
        :disabled="disabled"
        @click="runCmd(() => editor?.chain().focus().toggleItalic().run())"
      />
      <v-btn
        size="x-small"
        variant="text"
        icon="mdi-format-list-bulleted"
        aria-label="Bullet list"
        :disabled="disabled"
        @click="runCmd(() => editor?.chain().focus().toggleBulletList().run())"
      />
      <v-btn
        size="x-small"
        variant="text"
        icon="mdi-link-variant"
        aria-label="Insert link"
        :disabled="disabled"
        @click="
          runCmd(() => {
            const url = window.prompt('URL');
            if (url) editor?.chain().focus().setLink({ href: url }).run();
          })
        "
      />
      <v-spacer />
      <v-btn
        size="x-small"
        variant="tonal"
        prepend-icon="mdi-paperclip"
        aria-label="Attach files"
        :disabled="disabled"
        @click="pickFiles"
      >
        Attach
      </v-btn>
      <input
        ref="fileInput"
        type="file"
        multiple
        class="d-none"
        aria-hidden="true"
        tabindex="-1"
        @change="onFilesSelected"
      />
    </div>

    <div class="ticket-rte__editor-wrap">
      <EditorContent
        :editor="editor"
        class="ticket-rte__content"
        :style="{ minHeight }"
        :aria-disabled="disabled"
      />
      <v-card
        v-if="mentionOpen && enableMentions"
        class="ticket-rte__mention-menu"
        :style="{ top: `${mentionAnchor.top}px`, left: `${mentionAnchor.left}px` }"
        elevation="4"
      >
        <v-list density="compact">
          <v-list-item
            v-for="agent in filteredMentions"
            :key="agent.id"
            :title="agent.label"
            :subtitle="agent.id"
            @click="insertMention(agent)"
          />
        </v-list>
      </v-card>
    </div>

    <div v-if="pendingFiles.length" class="ticket-rte__files" aria-label="Pending attachments">
      <v-chip
        v-for="(file, idx) in pendingFiles"
        :key="`${file.name}-${idx}`"
        size="small"
        closable
        variant="tonal"
        @click:close="removeFile(idx)"
      >
        {{ file.name }}
      </v-chip>
    </div>
  </div>
</template>

<style scoped>
.ticket-rte__label {
  display: block;
  margin-bottom: 4px;
}

.ticket-rte__toolbar {
  display: flex;
  align-items: center;
  gap: 2px;
  padding: 4px 6px;
  border: 1px solid rgba(var(--v-border-color), var(--v-border-opacity));
  border-bottom: none;
  border-radius: 6px 6px 0 0;
  background: rgb(var(--v-theme-surface));
}

.ticket-rte__editor-wrap {
  position: relative;
}

.ticket-rte__content {
  border: 1px solid rgba(var(--v-border-color), var(--v-border-opacity));
  border-radius: 0 0 6px 6px;
  padding: 10px 12px;
  background: rgb(var(--v-theme-surface));
}

.ticket-rte__mention-menu {
  position: fixed;
  z-index: 2000;
  min-width: 220px;
  max-width: 320px;
}

.ticket-rte__content :deep(.mention) {
  background: rgba(var(--v-theme-primary), 0.12);
  border-radius: 4px;
  padding: 0 2px;
}

.ticket-rte__content :deep(.ProseMirror) {
  outline: none;
  min-height: inherit;
  font-size: 0.9375rem;
  line-height: 1.55;
}

.ticket-rte__content :deep(.ProseMirror:focus-visible) {
  outline: 2px solid rgb(var(--v-theme-primary));
  outline-offset: 2px;
}

.ticket-rte__content :deep(.ProseMirror p.is-editor-empty:first-child::before) {
  color: rgba(var(--v-theme-on-surface), 0.45);
  content: attr(data-placeholder);
  float: left;
  height: 0;
  pointer-events: none;
}

.ticket-rte__files {
  display: flex;
  flex-wrap: wrap;
  gap: 6px;
  margin-top: 8px;
}
</style>
