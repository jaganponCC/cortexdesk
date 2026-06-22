import { ref, watch, type Ref } from "vue";

type OnChangeFn = (value: unknown) => void;

interface FormScriptContext {
  doc: Record<string, unknown>;
  applyFilters: (fieldname: string, options: string[]) => void;
  updateField: () => void;
  call: () => void;
  router: Record<string, unknown>;
  toast: Record<string, unknown>;
  $dialog: Record<string, unknown>;
  createToast: () => void;
}

function resolveDoc(doc: Ref<Record<string, unknown>> | Record<string, unknown>) {
  return () => (typeof doc === "object" && "value" in doc ? doc.value : doc);
}

/**
 * Runs HD Form Script field-dependency scripts (same contract as Desk).
 */
export function useTicketFormScripts(
  scripts: Ref<string[] | null | undefined>,
  doc: Ref<Record<string, unknown>> | Record<string, unknown>,
  fieldOptions: Record<string, Ref<string[]>>,
  fieldValues?: Record<string, Ref<string>>
) {
  const onChangeMap = ref<Record<string, OnChangeFn[]>>({});
  const ready = ref(false);
  const readDoc = resolveDoc(doc);

  function setFieldValue(fieldname: string, value: string) {
    if (fieldValues?.[fieldname]) {
      fieldValues[fieldname].value = value;
      return;
    }
    const target = readDoc();
    target[fieldname] = value;
  }

  async function setup() {
    onChangeMap.value = {};
    ready.value = false;
    const list = scripts.value?.filter(Boolean) || [];
    if (!list.length) {
      ready.value = true;
      return;
    }

    for (const script of list) {
      try {
        const scriptFn = new Function(`${script}\nreturn setupForm`) as (
          ctx: FormScriptContext
        ) => { onChange?: Record<string, OnChangeFn> };
        const formScript = scriptFn({
          doc: readDoc(),
          applyFilters: (fieldname: string, options: string[]) => {
            const target = fieldOptions[fieldname];
            if (!target) return;
            target.value = options;
            const current =
              fieldValues?.[fieldname]?.value ?? readDoc()[fieldname];
            if (!options.length || (current && !options.includes(String(current)))) {
              setFieldValue(fieldname, "");
            }
          },
          updateField: () => undefined,
          call: () => undefined,
          router: {},
          toast: {},
          $dialog: {},
          createToast: () => undefined,
        });
        if (formScript?.onChange) {
          for (const [field, fn] of Object.entries(formScript.onChange)) {
            if (!onChangeMap.value[field]) onChangeMap.value[field] = [];
            onChangeMap.value[field].push(fn);
          }
        }
      } catch (e) {
        console.warn("Ticket form script failed to load", e);
      }
    }

    for (const [field, fns] of Object.entries(onChangeMap.value)) {
      for (const fn of fns) {
        fn(readDoc()[field]);
      }
    }
    ready.value = true;
  }

  watch(
    scripts,
    () => {
      void setup();
    },
    { immediate: true }
  );

  watch(
    () => readDoc(),
    (next) => {
      if (!ready.value) return;
      for (const [field, fns] of Object.entries(onChangeMap.value)) {
        for (const fn of fns) {
          fn(next[field]);
        }
      }
    },
    { deep: true }
  );

  return { ready, setup };
}
