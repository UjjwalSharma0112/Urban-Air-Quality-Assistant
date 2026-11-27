import { cookies } from "next/headers";
import { NextRequest, NextResponse } from "next/server";
import { getServerApiUrl } from "@/lib/env";

const SESSION_COOKIE = "bw_session";
const MAX_AGE_SECONDS = 60 * 60 * 24 * 7;

export async function GET() {
  const cookieStore = await cookies();
  const token = cookieStore.get(SESSION_COOKIE)?.value;

  if (!token) {
    return NextResponse.json(
      { authenticated: false, user: null, access_token: null },
      { status: 401 }
    );
  }

  try {
    const backendUrl = getServerApiUrl();
    const res = await fetch(`${backendUrl}/api/auth/me`, {
      method: "GET",
      headers: { Authorization: `Bearer ${token}` },
      cache: "no-store",
    });

    if (!res.ok) {
      const response = NextResponse.json(
        { authenticated: false, user: null, access_token: null },
        { status: 401 }
      );
      response.cookies.delete(SESSION_COOKIE);
      return response;
    }

    const user = await res.json();
    return NextResponse.json({
      authenticated: true,
      user,
      access_token: token,
    });
  } catch {
    return NextResponse.json(
      { authenticated: false, user: null, access_token: null, error: "Backend unreachable" },
      { status: 503 }
    );
  }
}

export async function POST(request: NextRequest) {
  const body = (await request.json().catch(() => ({}))) as {
    access_token?: string;
  };
  if (!body.access_token || typeof body.access_token !== "string") {
    return NextResponse.json({ error: "access_token is required" }, { status: 400 });
  }

  const response = NextResponse.json({ ok: true });
  response.cookies.set(SESSION_COOKIE, body.access_token, {
    httpOnly: true,
    sameSite: "lax",
    secure: process.env.NODE_ENV === "production",
    path: "/",
    maxAge: MAX_AGE_SECONDS,
  });
  return response;
}

export async function DELETE() {
  const response = NextResponse.json({ ok: true });
  response.cookies.delete(SESSION_COOKIE);
  return response;
}
