import { ref, type Ref } from "vue";
import type { NavigationGuardNext, RouteLocationNormalized } from "vue-router";
import { onBeforeRouteLeave } from "vue-router";

export function snapshotValue(value: unknown): string {
  return JSON.stringify(value);
}

export function valuesDiffer(current: unknown, baseline: unknown): boolean {
  return snapshotValue(current) !== snapshotValue(baseline);
}

export function useDiscardFormGuard(isDirty: () => boolean) {
  const showDiscardConfirm = ref(false);
  let pendingClose: (() => void) | null = null;
  let pendingRouteNext: NavigationGuardNext | null = null;
  let bypassDirtyGuard = false;

  function requestClose(closeFn: () => void) {
    if (!isDirty() || bypassDirtyGuard) {
      closeFn();
      return;
    }
    pendingClose = closeFn;
    pendingRouteNext = null;
    showDiscardConfirm.value = true;
  }

  function confirmDiscard() {
    showDiscardConfirm.value = false;
    bypassDirtyGuard = true;
    const routeNext = pendingRouteNext;
    const closeFn = pendingClose;
    pendingRouteNext = null;
    pendingClose = null;
    if (routeNext) {
      routeNext();
    } else if (closeFn) {
      closeFn();
    }
    queueMicrotask(() => {
      bypassDirtyGuard = false;
    });
  }

  function cancelDiscard() {
    showDiscardConfirm.value = false;
    pendingClose = null;
    pendingRouteNext = null;
  }

  /** Programmatic navigation after save/submit — never show discard prompt. */
  async function navigateWithoutConfirm(navigateFn: () => void | Promise<unknown>) {
    bypassDirtyGuard = true;
    try {
      await navigateFn();
    } finally {
      bypassDirtyGuard = false;
    }
  }

  function guardRouteLeave(
    to: RouteLocationNormalized,
    _from: RouteLocationNormalized,
    next: NavigationGuardNext
  ) {
    if (!isDirty() || bypassDirtyGuard) {
      next();
      return;
    }
    pendingRouteNext = next;
    pendingClose = null;
    showDiscardConfirm.value = true;
    next(false);
  }

  function useRouteLeaveGuard(enabled: Ref<boolean> | (() => boolean) = () => true) {
    onBeforeRouteLeave((to, from, next) => {
      const active = typeof enabled === "function" ? enabled() : enabled.value;
      if (!active) {
        next();
        return;
      }
      guardRouteLeave(to, from, next);
    });
  }

  /** Close a dialog or leave a form after save — skip discard prompt. */
  async function closeWithoutConfirm(closeFn: () => void | Promise<unknown>) {
    return navigateWithoutConfirm(closeFn);
  }

  return {
    showDiscardConfirm,
    requestClose,
    confirmDiscard,
    cancelDiscard,
    navigateWithoutConfirm,
    closeWithoutConfirm,
    useRouteLeaveGuard,
  };
}
