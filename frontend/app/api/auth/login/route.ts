import { NextRequest, NextResponse } from "next/server";
import { ACCESS_COOKIE, REFRESH_COOKIE, backendBaseUrl } from "@/lib/server-auth";

export async function POST(request: NextRequest) {
  const { username, password } = await request.json().catch(() => ({}));
  if (typeof username !== "string" || typeof password !== "string" || !username.trim() || !password) {
    return NextResponse.json({ detail: "Enter your username and password." }, { status: 400 });
  }
  try {
    const upstream = await fetch(`${backendBaseUrl}/api/v1/auth/token/`, {
      method: "POST", headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ username: username.trim(), password }), cache: "no-store",
    });
    const data = await upstream.json();
    if (!upstream.ok) return NextResponse.json({ detail: "The username or password is incorrect." }, { status: 401 });
    const response = NextResponse.json({ authenticated: true });
    const secure = process.env.NODE_ENV === "production";
    response.cookies.set(ACCESS_COOKIE, data.access, { httpOnly: true, secure, sameSite: "lax", path: "/", maxAge: 15 * 60 });
    response.cookies.set(REFRESH_COOKIE, data.refresh, { httpOnly: true, secure, sameSite: "lax", path: "/", maxAge: 7 * 24 * 60 * 60 });
    return response;
  } catch {
    return NextResponse.json({ detail: "BrowserPilot could not reach its API. Check the server configuration." }, { status: 503 });
  }
}
