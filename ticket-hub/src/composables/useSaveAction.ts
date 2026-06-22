import { useToastStore } from "@/stores/toast";

export function useSaveAction() {
  const toast = useToastStore();

  async function run<T>(
    action: () => Promise<T>,
    messages: {
      success: string | ((result: T) => string);
      error?: string;
    }
  ): Promise<T | null> {
    try {
      const result = await action();
      const text =
        typeof messages.success === "function"
          ? messages.success(result)
          : messages.success;
      toast.success(text);
      return result;
    } catch (e) {
      toast.error(e instanceof Error ? e.message : messages.error || "Save failed");
      return null;
    }
  }

  return { run, toast };
}
