/**
 * Minimal Frappe REST gateway — no frappe-ui, no Tailwind.
 * Data only; layout stays in Vuetify components.
 */

export interface FrappeBoot {
  site_name: string;
  csrf_token: string;
  session_user: string;
  agent?: string;
  lang?: string;
  dir?: "ltr" | "rtl";
  read_only_mode?: boolean;
  workspace_host?: {
    scoped?: boolean;
    not_found?: boolean;
    slug?: string;
    organization?: string;
    organization_name?: string;
  };
}

declare global {
  interface Window {
    boot: FrappeBoot;
  }
}

export function getBoot(): FrappeBoot {
  return window.boot;
}

export class FrappeApiError extends Error {
  constructor(
    message: string,
    public readonly excType?: string
  ) {
    super(message);
    this.name = "FrappeApiError";
  }
}

export type FrappeHttpMethod = "GET" | "POST" | "PUT";

export interface FrappeCallOptions {
  /** Frappe whitelisted methods may require GET or PUT instead of POST. */
  httpMethod?: FrappeHttpMethod;
}

function parseServerMessages(raw: unknown): string | null {
  if (!raw) return null;
  try {
    const messages = typeof raw === "string" ? JSON.parse(raw) : raw;
    if (!Array.isArray(messages) || !messages.length) return null;
    const first = messages[0];
    if (typeof first === "string") {
      try {
        const parsed = JSON.parse(first) as { message?: string };
        return parsed.message || first;
      } catch {
        return first;
      }
    }
    if (first && typeof first === "object" && "message" in first) {
      return String((first as { message?: string }).message);
    }
  } catch {
    /* ignore */
  }
  return null;
}

function parseFrappeError(payload: Record<string, unknown>): string {
  const fromMessages = parseServerMessages(payload._server_messages);
  if (fromMessages) return fromMessages;
  if (payload.message) return String(payload.message);
  if (payload.exc) {
    const exc = String(payload.exc);
    const match = exc.match(/ValidationError: (.+)/);
    if (match?.[1]) return match[1];
    return exc;
  }
  return "Frappe API request failed";
}

export async function frappeCall<T = unknown>(
  method: string,
  args: Record<string, unknown> = {},
  options: FrappeCallOptions = {}
): Promise<T> {
  const boot = getBoot();
  const httpMethod = options.httpMethod ?? "POST";
  const headers: Record<string, string> = {
    Accept: "application/json",
    "X-Frappe-CSRF-Token": boot.csrf_token,
  };

  let url = `/api/method/${method}`;
  let body: string | undefined;

  if (httpMethod === "GET") {
    const params = new URLSearchParams();
    for (const [key, value] of Object.entries(args)) {
      if (value === undefined || value === null) continue;
      params.set(key, typeof value === "string" ? value : JSON.stringify(value));
    }
    const qs = params.toString();
    if (qs) url += `?${qs}`;
  } else {
    headers["Content-Type"] = "application/json";
    body = JSON.stringify(args);
  }

  const response = await fetch(url, {
    method: httpMethod,
    headers,
    credentials: "include",
    body,
  });

  const contentType = response.headers.get("content-type") || "";
  const raw = await response.text();
  if (
    !contentType.includes("json") &&
    (raw.trimStart().startsWith("<") || raw.trimStart().startsWith("<!DOCTYPE"))
  ) {
    throw new FrappeApiError(
      response.status === 401 || response.status === 403
        ? "Session expired — please sign in again."
        : "Server returned an unexpected response — try reloading the page."
    );
  }

  let payload: Record<string, unknown>;
  try {
    payload = JSON.parse(raw) as Record<string, unknown>;
  } catch {
    throw new FrappeApiError("Invalid response from server — try reloading the page.");
  }

  if (!response.ok || payload.exc) {
    throw new FrappeApiError(parseFrappeError(payload), payload.exc_type as string);
  }

  return (payload.message ?? payload) as T;
}

/** GET whitelisted RPC (e.g. email notification loaders). */
export function frappeGet<T = unknown>(
  method: string,
  args: Record<string, unknown> = {}
): Promise<T> {
  return frappeCall<T>(method, args, { httpMethod: "GET" });
}

/** PUT whitelisted RPC (e.g. email notification updates). */
export function frappePut<T = unknown>(
  method: string,
  args: Record<string, unknown> = {}
): Promise<T> {
  return frappeCall<T>(method, args, { httpMethod: "PUT" });
}

export async function frappeGetDoc<T = Record<string, unknown>>(
  doctype: string,
  name: string
): Promise<T> {
  return frappeCall<T>("frappe.client.get", { doctype, name });
}

export async function frappeRunDocMethod<T = unknown>(
  doctype: string,
  name: string,
  method: string,
  args: Record<string, unknown> = {}
): Promise<T> {
  const result = await frappeCall<{ message?: T } | T>("run_doc_method", {
    dt: doctype,
    dn: name,
    method,
    args,
  });
  if (result && typeof result === "object" && "message" in result) {
    return (result as { message?: T }).message as T;
  }
  return result as T;
}

export async function frappeGetList<T extends Record<string, unknown>>(
  doctype: string,
  options: {
    fields?: string[];
    filters?: Record<string, unknown> | unknown[][];
    limit?: number;
    order_by?: string;
  } = {}
): Promise<T[]> {
  return frappeCall<T[]>("frappe.client.get_list", {
    doctype,
    fields: options.fields,
    filters: options.filters,
    limit_page_length: options.limit ?? 50,
    order_by: options.order_by ?? "modified desc",
  });
}

export async function frappeSetValue(
  doctype: string,
  name: string,
  fieldname: string,
  value: unknown
): Promise<void> {
  await frappeCall("frappe.client.set_value", {
    doctype,
    name,
    fieldname,
    value,
  });
}

export async function frappeSetValues(
  doctype: string,
  name: string,
  fields: Record<string, unknown>
): Promise<void> {
  await frappeCall("frappe.client.set_value", {
    doctype,
    name,
    fieldname: fields,
  });
}

export async function frappeInsert<T = { name: string }>(
  doc: Record<string, unknown>
): Promise<T> {
  return frappeCall<T>("frappe.client.insert", { doc });
}

export interface UploadedFile {
  name?: string;
  file_name: string;
  file_url: string;
  file_size?: number;
  file_type?: string;
}

export async function frappeUploadFile(
  file: File,
  options: {
    private?: boolean;
    folder?: string;
    doctype?: string;
    docname?: string;
  } = {}
): Promise<UploadedFile> {
  const boot = getBoot();
  const formData = new FormData();
  formData.append("file", file, file.name);
  formData.append("is_private", options.private ? "1" : "0");
  formData.append("folder", options.folder || "Home");
  if (options.doctype) formData.append("doctype", options.doctype);
  if (options.docname) formData.append("docname", options.docname);

  const response = await fetch("/api/method/upload_file", {
    method: "POST",
    headers: {
      Accept: "application/json",
      "X-Frappe-CSRF-Token": boot.csrf_token,
    },
    credentials: "include",
    body: formData,
  });

  const payload = await response.json();
  if (!response.ok || payload.exc) {
    const message =
      payload.message ||
      payload.exc ||
      (payload._server_messages && JSON.parse(payload._server_messages)[0]) ||
      "File upload failed";
    throw new FrappeApiError(String(message), payload.exc_type);
  }

  return (payload.message ?? payload) as UploadedFile;
}

export async function frappeLogout(redirectTo?: string): Promise<void> {
  await frappeCall("logout");
  const target =
    redirectTo ||
    `/login?redirect-to=${encodeURIComponent("/ticket_hub/")}`;
  window.location.href = target;
}

/** Trigger a Frappe download response (CSV export, etc.). */
export function frappeDownload(method: string, args: Record<string, unknown> = {}): void {
  const params = new URLSearchParams();
  for (const [key, value] of Object.entries(args)) {
    if (value === undefined || value === null) continue;
    params.set(key, typeof value === "string" ? value : JSON.stringify(value));
  }
  const url = `/api/method/${method}?${params.toString()}`;
  const anchor = document.createElement("a");
  anchor.href = url;
  anchor.style.display = "none";
  document.body.appendChild(anchor);
  anchor.click();
  document.body.removeChild(anchor);
}
