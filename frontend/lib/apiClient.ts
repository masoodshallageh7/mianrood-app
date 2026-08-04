/**
 * تنها نقطه‌ی ورود برای صحبت با Backend. کامپوننت‌ها نباید مستقیم
 * fetch بزنند؛ همه از این کلاینت استفاده کنند تا مدیریت توکن،
 * خطا و base URL در یک‌جا متمرکز بماند.
 */

const API_BASE_URL = process.env.NEXT_PUBLIC_API_BASE_URL ?? "http://localhost:8000";

function getAccessToken(): string | null {
  if (typeof window === "undefined") return null;
  return window.localStorage.getItem("access_token");
}

export async function apiFetch<T>(path: string, options: RequestInit = {}): Promise<T> {
  const token = getAccessToken();

  const response = await fetch(`${API_BASE_URL}${path}`, {
    ...options,
    headers: {
      "Content-Type": "application/json",
      ...(token ? { Authorization: `Bearer ${token}` } : {}),
      ...options.headers,
    },
  });

  if (!response.ok) {
    const errorBody = await response.json().catch(() => ({}));
    throw new Error(errorBody.detail ?? `درخواست با خطا مواجه شد: ${response.status}`);
  }

  if (response.status === 204) return undefined as T;
  return response.json() as Promise<T>;
}

export function setTokens(accessToken: string, refreshToken: string): void {
  window.localStorage.setItem("access_token", accessToken);
  window.localStorage.setItem("refresh_token", refreshToken);
}

export function clearTokens(): void {
  window.localStorage.removeItem("access_token");
  window.localStorage.removeItem("refresh_token");
}
