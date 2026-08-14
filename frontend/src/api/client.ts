import type { ApiProblem, AuthToken, User } from "./types";

export const API_BASE = import.meta.env.VITE_API_BASE_URL?.replace(/\/$/, "") || "";
export const DOWNLOAD_BASE = API_BASE || "http://127.0.0.1:8000";

function authHeaders(): HeadersInit {
  const token = localStorage.getItem("access_token");
  return token ? { Authorization: `Bearer ${token}` } : {};
}

async function parseResponse<T>(response: Response, endpoint: string): Promise<T> {
  if (response.status === 204) {
    return undefined as T;
  }

  const contentType = response.headers.get("content-type") || "";
  const payload = contentType.includes("application/json") ? await response.json() : await response.text();

  if (typeof payload === "string" && payload.trim().startsWith("<")) {
    const problem: ApiProblem = {
      status: 404,
      message: "API endpoint unavailable",
      endpoint
    };
    throw problem;
  }

  if (!response.ok) {
    if (response.status === 401) {
      localStorage.removeItem("access_token");
    }
    const detail = typeof payload === "object" && payload && "detail" in payload ? String(payload.detail) : String(payload);
    const problem: ApiProblem = {
      status: response.status,
      message: detail || response.statusText,
      endpoint
    };
    throw problem;
  }

  return payload as T;
}

export async function apiRequest<T>(endpoint: string, init: RequestInit = {}): Promise<T> {
  const headers: HeadersInit = {
    ...authHeaders(),
    ...init.headers
  };

  const hasBody = Boolean(init.body);
  if (hasBody && !(init.body instanceof FormData) && !("Content-Type" in headers)) {
    headers["Content-Type" as keyof HeadersInit] = "application/json";
  }

  const response = await fetch(`${API_BASE}/api${endpoint}`, {
    ...init,
    headers
  });

  return parseResponse<T>(response, endpoint);
}

export async function login(email: string, password: string): Promise<AuthToken> {
  const form = new URLSearchParams();
  form.set("username", email);
  form.set("password", password);

  return apiRequest<AuthToken>("/auth/login", {
    method: "POST",
    headers: { "Content-Type": "application/x-www-form-urlencoded" },
    body: form
  });
}

export async function register(email: string, password: string, fullName: string): Promise<User> {
  return apiRequest<User>("/auth/register", {
    method: "POST",
    body: JSON.stringify({ email, password, full_name: fullName })
  });
}

export function storeSession(token: AuthToken): void {
  localStorage.setItem("access_token", token.access_token);
  localStorage.setItem("organization_id", token.organization_id);
}

export function clearSession(): void {
  localStorage.removeItem("access_token");
  localStorage.removeItem("organization_id");
}

export function isApiUnavailable(error: unknown): boolean {
  if (!error || typeof error !== "object") {
    return false;
  }
  const problem = error as Partial<ApiProblem>;
  return problem.status === 404 || problem.status === 501;
}

/**
 * Downloads a protected file from the backend by fetching it with the
 * Authorization header (which window.open / <a href> cannot send), then
 * triggering a browser save-dialog via a temporary blob URL.
 */
export async function downloadFile(endpoint: string, filename: string): Promise<void> {
  const token = localStorage.getItem("access_token");
  const headers: HeadersInit = token ? { Authorization: `Bearer ${token}` } : {};

  const response = await fetch(`${DOWNLOAD_BASE}/api${endpoint}`, { headers });

  if (!response.ok) {
    const text = await response.text().catch(() => response.statusText);
    throw new Error(`Download failed (${response.status}): ${text}`);
  }

  const blob = await response.blob();
  const url = URL.createObjectURL(blob);
  const a = document.createElement("a");
  a.href = url;
  a.download = filename;
  document.body.appendChild(a);
  a.click();
  a.remove();
  URL.revokeObjectURL(url);
}

