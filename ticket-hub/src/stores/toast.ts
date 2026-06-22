import { defineStore } from "pinia";
import { ref } from "vue";

export type ToastColor = "success" | "error" | "info" | "warning";

export interface ToastMessage {
  id: number;
  text: string;
  color: ToastColor;
  timeout: number;
}

let nextId = 1;

export const useToastStore = defineStore("toast", () => {
  const current = ref<ToastMessage | null>(null);
  const visible = ref(false);
  const queue = ref<ToastMessage[]>([]);

  function push(text: string, color: ToastColor, timeout = 4000) {
    const message: ToastMessage = {
      id: nextId++,
      text,
      color,
      timeout,
    };
    if (!visible.value) {
      show(message);
      return;
    }
    queue.value.push(message);
  }

  function show(message: ToastMessage) {
    current.value = message;
    visible.value = true;
  }

  function dismiss() {
    visible.value = false;
    const next = queue.value.shift();
    if (next) {
      setTimeout(() => show(next), 150);
    } else {
      current.value = null;
    }
  }

  function success(text: string, timeout?: number) {
    push(text, "success", timeout);
  }

  function error(text: string, timeout?: number) {
    push(text, "error", timeout ?? 6000);
  }

  function info(text: string, timeout?: number) {
    push(text, "info", timeout);
  }

  function warning(text: string, timeout?: number) {
    push(text, "warning", timeout);
  }

  return {
    current,
    visible,
    dismiss,
    success,
    error,
    info,
    warning,
  };
});
