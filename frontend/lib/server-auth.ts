import { cookies } from "next/headers";

export const ACCESS_COOKIE = "bp_access";
export const REFRESH_COOKIE = "bp_refresh";
export const backendBaseUrl = (process.env.DJANGO_API_URL || "http://127.0.0.1:8000").replace(/\/$/, "");

export async function backendRequest(path: string, init: RequestInit = {}) {
  const store = await cookies();
  let access = store.get(ACCESS_COOKIE)?.value;
  const refresh = store.get(REFRESH_COOKIE)?.value;
  const send = (token?: string) => fetch(`${backendBaseUrl}/api/v1/${path.replace(/^\//, "")}`, {
    ...init,
    headers: {
      ...(init.body ? { "Content-Type": "application/json" } : {}),
      ...(init.headers || {}),
      ...(token ? { Authorization: `Bearer ${token}` } : {}),
    },
    cache: "no-store",
  });
  let response = await send(access);
  let rotated: { access: string; refresh?: string } | null = null;
  if (response.status === 401 && refresh && !path.startsWith("auth/token")) {
    const refreshed = await fetch(`${backendBaseUrl}/api/v1/auth/token/refresh/`, {
      method: "POST", headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ refresh }), cache: "no-store",
    });
    if (refreshed.ok) {
      const tokenData = await refreshed.json();
      rotated = tokenData;
      access = tokenData.access;
      response = await send(access);
    }
  }
  return { response, rotated };
}
