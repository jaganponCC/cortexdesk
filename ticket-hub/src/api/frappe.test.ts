import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import { FrappeApiError, frappeCall, frappeGet, frappePut, getBoot } from "./frappe";

describe("frappe API gateway", () => {
  beforeEach(() => {
    window.boot = {
      site_name: "test",
      csrf_token: "csrf-test",
      session_user: "Administrator",
    };
    vi.stubGlobal("fetch", vi.fn());
  });

  afterEach(() => {
    vi.unstubAllGlobals();
  });

  it("exposes boot session", () => {
    expect(getBoot().session_user).toBe("Administrator");
  });

  it("POSTs RPC by default", async () => {
    const fetchMock = vi.mocked(fetch).mockResolvedValue({
      ok: true,
      json: async () => ({ message: { ok: true } }),
    } as Response);

    const result = await frappeCall("frappe.ping");
    expect(result).toEqual({ ok: true });
    expect(fetchMock).toHaveBeenCalledWith(
      "/api/method/frappe.ping",
      expect.objectContaining({ method: "POST" })
    );
  });

  it("GETs whitelisted loaders with query string", async () => {
    const fetchMock = vi.mocked(fetch).mockResolvedValue({
      ok: true,
      json: async () => ({ message: { enabled: true } }),
    } as Response);

    await frappeGet("helpdesk.api.settings.email_notifications.get_data", {
      notification: "acknowledgement",
    });

    expect(fetchMock).toHaveBeenCalledWith(
      "/api/method/helpdesk.api.settings.email_notifications.get_data?notification=acknowledgement",
      expect.objectContaining({ method: "GET" })
    );
  });

  it("PUTs whitelisted updates with JSON body", async () => {
    const fetchMock = vi.mocked(fetch).mockResolvedValue({
      ok: true,
      json: async () => ({ message: { enabled: false } }),
    } as Response);

    await frappePut("helpdesk.api.settings.email_notifications.update_acknowledgement", {
      enabled: false,
      content: "Hello",
    });

    expect(fetchMock).toHaveBeenCalledWith(
      "/api/method/helpdesk.api.settings.email_notifications.update_acknowledgement",
      expect.objectContaining({
        method: "PUT",
        body: JSON.stringify({ enabled: false, content: "Hello" }),
      })
    );
  });

  it("throws FrappeApiError on server failure", async () => {
    vi.mocked(fetch).mockResolvedValue({
      ok: false,
      json: async () => ({ message: "Permission denied" }),
    } as Response);

    await expect(frappeCall("frappe.ping")).rejects.toBeInstanceOf(FrappeApiError);
  });
});
