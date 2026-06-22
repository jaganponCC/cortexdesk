import { Dialog, ErrorMessage } from "frappe-ui";
import { reactive, ref } from "vue";
import LucideX from "~icons/lucide/x";

let dialogs = ref([]);

function withCancelAction(actions = []) {
  const hasDismiss = actions.some(
    (action) =>
      action?.variant === "subtle" ||
      ["Cancel", "Close"].includes(action?.label)
  );
  if (hasDismiss) {
    return actions;
  }
  return [
    {
      label: "Cancel",
      variant: "subtle",
      onClick({ close }) {
        close();
      },
    },
    ...actions,
  ];
}

export let Dialogs = {
  name: "Dialogs",
  render() {
    return dialogs.value.map((dialog) => (
      <Dialog
        options={dialog}
        modelValue={dialog.show}
        onUpdate:modelValue={(val) => (dialog.show = val)}
      >
        {{
          "body-header": ({ close }) =>
            dialog.title ? (
              <div class="flex items-center justify-between gap-3 px-5 pt-5">
                <h3 class="text-lg font-semibold text-ink-gray-9">
                  {dialog.title}
                </h3>
                <button
                  type="button"
                  class="rounded p-1 text-ink-gray-5 hover:bg-surface-gray-2 hover:text-ink-gray-8"
                  aria-label="Close"
                  onClick={close}
                >
                  <LucideX class="size-4" />
                </button>
              </div>
            ) : null,
          "body-content": () => {
            return [
              dialog.message && (
                <p class="text-p-base text-ink-gray-7">{dialog.message}</p>
              ),
              dialog.html && <div v-html={dialog.html} />,
              <ErrorMessage class="mt-2" message={dialog.error} />,
            ];
          },
        }}
      </Dialog>
    ));
  },
};

export function createDialog(dialogOptions) {
  let dialog = reactive({
    ...dialogOptions,
    actions: withCancelAction(dialogOptions.actions || []),
  });
  dialog.key = "dialog-" + dialogs.value.length;
  dialog.show = false;
  setTimeout(() => {
    dialog.show = true;
  }, 0);
  dialogs.value.push(dialog);
}
