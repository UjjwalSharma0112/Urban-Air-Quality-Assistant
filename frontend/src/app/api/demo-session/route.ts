import { NextRequest, NextResponse } from "next/server";
import { getServerApiUrl } from "@/lib/env";

const SESSION_COOKIE = "bw_access_token";
const SESSION_MAX_AGE = 60 * 60 * 24 * 7;

function safeRedirect(request: NextRequest): string {
  const requested = request.nextUrl.searchParams.get("redirect") || "/dashboard";
  if (
    !requested.startsWith("/") ||
    requested.includes("\\") ||
    /[\u0000-\u001F]/.test(requested)
  ) {
    return "/dashboard";
  }
  try {
    const parsed = new URL(requested, request.url);
    if (parsed.origin !== request.nextUrl.origin) {
      return "/dashboard";
    }
    return `${parsed.pathname}${parsed.search}${parsed.hash}`;
  } catch {
    return "/dashboard";
  }
}

export async function GET(request: NextRequest) {
  const redirectTarget = safeRedirect(request);

  try {
    const response = await fetch(
      `${getServerApiUrl()}/api/auth/demo-session`,
      { method: "POST", cache: "no-store" }
    );
    if (!response.ok) {
      return NextResponse.redirect(new URL("/preview", request.url));
    }

    const data = (await response.json()) as { access_token?: unknown };
    if (typeof data.access_token !== "string" || !data.access_token) {
      return NextResponse.redirect(new URL("/preview", request.url));
    }

    const redirect = NextResponse.redirect(new URL(redirectTarget, request.url));
    redirect.cookies.set(SESSION_COOKIE, data.access_token, {
      httpOnly: true,
      secure: request.nextUrl.protocol === "https:",
      sameSite: "lax",
      maxAge: SESSION_MAX_AGE,
      path: "/",
    });
    return redirect;
  } catch {
    return NextResponse.redirect(new URL("/preview", request.url));
  }
}
