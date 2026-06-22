import type { APIRequestContext } from "@playwright/test";

async function fetchCsrfToken(request: APIRequestContext, origin: string): Promise<string> {
  const page = await request.get(`${origin}/ticket_hub/`);
  const html = await page.text();
  const match = html.match(/csrf_token["'\s:=]+["']([a-f0-9]+)/i);
  return match?.[1] || "";
}

export async function frappeLogin(
  request: APIRequestContext,
  origin: string,
  email: string,
  password: string
) {
  const loginPage = await request.get(`${origin}/login`);
  const html = await loginPage.text();
  const csrfMatch = html.match(/csrf_token\s*=\s*"([^"]+)"/);
  const csrf = csrfMatch?.[1] || "";

  const response = await request.post(`${origin}/api/method/login`, {
    headers: {
      "Content-Type": "application/json",
      "X-Frappe-CSRF-Token": csrf,
    },
    data: { usr: email, pwd: password },
  });
  if (!response.ok()) {
    throw new Error(`Login failed: ${response.status()} ${await response.text()}`);
  }
}

export async function callMethod(
  request: APIRequestContext,
  origin: string,
  method: string,
  args: Record<string, unknown> = {},
  httpMethod: "GET" | "POST" | "PUT" = "POST"
) {
  const headers: Record<string, string> = { Accept: "application/json" };
  let url = `${origin}/api/method/${method}`;

  if (httpMethod !== "GET") {
    const csrf = await fetchCsrfToken(request, origin);
    if (csrf) headers["X-Frappe-CSRF-Token"] = csrf;
  }

  if (httpMethod === "GET") {
    const params = new URLSearchParams();
    for (const [key, value] of Object.entries(args)) {
      params.set(key, String(value));
    }
    const qs = params.toString();
    if (qs) url += `?${qs}`;
  } else {
    headers["Content-Type"] = "application/json";
  }

  const response = await request.fetch(url, {
    method: httpMethod,
    headers,
    data: httpMethod === "GET" ? undefined : JSON.stringify(args),
  });
  const payload = await response.json();
  if (payload.exc_type === "PermissionError" || String(payload.exc || "").includes("Login to access")) {
    throw new Error("Not authenticated — run auth setup or check E2E_AGENT_EMAIL/PASSWORD");
  }
  if (!response.ok() || payload.exc) {
    throw new Error(payload.message || payload.exc || `API ${method} failed`);
  }
  return payload.message ?? payload;
}
