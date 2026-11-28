import { NextRequest, NextResponse } from "next/server";
import { cookies } from "next/headers";
import { ACCESS_COOKIE, REFRESH_COOKIE, backendBaseUrl } from "@/lib/server-auth";

async function proxy(request: NextRequest, context: { params: Promise<{ path: string[] }> }) {
  const { path } = await context.params;
  const allowed = path[0] === "workspaces" || (path[0] === "auth" && path[1] === "me");
  if (!allowed) return NextResponse.json({ detail: "This API route is not available through the browser gateway." }, { status: 404 });
  const store = await cookies();
  let access = store.get(ACCESS_COOKIE)?.value;
  const refresh = store.get(REFRESH_COOKIE)?.value;
  const requestBody = request.method !== "GET" && request.method !== "HEAD" ? await request.text() : undefined;
  const url = new URL(`/api/v1/${path.map(encodeURIComponent).join("/")}/`, backendBaseUrl);
  request.nextUrl.searchParams.forEach((value, key) => url.searchParams.set(key, value));
  const send = (token?: string) => fetch(url, {
    method: request.method,
    headers: {
      ...(request.headers.get("content-type") ? { "Content-Type": request.headers.get("content-type")! } : {}),
      ...(token ? { Authorization: `Bearer ${token}` } : {}),
      ...(request.headers.get("range") ? { Range: request.headers.get("range")! } : {}),
    },
    ...(requestBody !== undefined ? { body: requestBody } : {}),
    cache: "no-store",
  });
  let upstream = await send(access);
  let rotated: { access: string; refresh?: string } | null = null;
  if (upstream.status === 401 && refresh) {
    const refreshed = await fetch(`${backendBaseUrl}/api/v1/auth/token/refresh/`, {
      method: "POST", headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ refresh }), cache: "no-store",
    });
    if (refreshed.ok) {
      const tokenData = await refreshed.json();
      rotated = tokenData;
      access = tokenData.access;
      upstream = await send(access);
    }
  }
  const contentType = upstream.headers.get("content-type") || "application/json";
  const isMedia = contentType.startsWith("image/") || contentType.startsWith("video/");
  const body = isMedia ? await upstream.arrayBuffer() : await upstream.text();
  const responseHeaders = new Headers({ "Content-Type": contentType });
  for (const header of ["content-range", "accept-ranges", "content-length"]) {
    const value = upstream.headers.get(header);
    if (value) responseHeaders.set(header, value);
  }
  const response = new NextResponse(body, { status: upstream.status, headers: responseHeaders });
  if (rotated) {
    const secure = process.env.NODE_ENV === "production";
    response.cookies.set(ACCESS_COOKIE, rotated.access, { httpOnly: true, secure, sameSite: "lax", path: "/", maxAge: 15 * 60 });
    if (rotated.refresh) response.cookies.set(REFRESH_COOKIE, rotated.refresh, { httpOnly: true, secure, sameSite: "lax", path: "/", maxAge: 7 * 24 * 60 * 60 });
  }
  return response;
}
export const GET = proxy;
export const POST = proxy;
export const PATCH = proxy;
export const DELETE = proxy;
