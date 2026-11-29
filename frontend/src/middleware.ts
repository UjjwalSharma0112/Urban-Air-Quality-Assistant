import { NextRequest, NextResponse } from "next/server";

const SESSION_COOKIE = "bw_access_token";
const PROTECTED_PREFIXES = [
  "/dashboard",
  "/home-scan",
  "/plan",
  "/household",
  "/wellness",
  "/masks",
];
const AUTH_PAGES = ["/login", "/signup"];

function hasUnexpiredJwt(token: string | undefined): boolean {
  if (!token) return false;
  const parts = token.split(".");
  if (parts.length !== 3) return false;

  try {
    const base64 = parts[1].replace(/-/g, "+").replace(/_/g, "/");
    const padded = base64.padEnd(base64.length + ((4 - (base64.length % 4)) % 4), "=");
    const payload = JSON.parse(atob(padded)) as { exp?: number; sub?: string };
    if (!payload.sub) return false;
    if (typeof payload.exp === "number" && payload.exp * 1000 <= Date.now()) {
      return false;
    }
    return true;
  } catch {
    return false;
  }
}

export function middleware(request: NextRequest) {
  const { pathname } = request.nextUrl;
  const token = request.cookies.get(SESSION_COOKIE)?.value;
  const isAuthenticated = hasUnexpiredJwt(token);

  const isProtectedRoute = PROTECTED_PREFIXES.some(
    (prefix) => pathname === prefix || pathname.startsWith(`${prefix}/`)
  );
  const isAuthPage = AUTH_PAGES.some(
    (route) => pathname === route || pathname.startsWith(`${route}/`)
  );

  if (isProtectedRoute && !isAuthenticated) {
    const demoUrl = new URL("/api/demo-session", request.url);
    demoUrl.searchParams.set("redirect", `${pathname}${request.nextUrl.search}`);
    const response = NextResponse.redirect(demoUrl);
    if (token) {
      response.cookies.delete(SESSION_COOKIE);
    }
    return response;
  }

  if (isAuthPage && isAuthenticated) {
    return NextResponse.redirect(new URL("/dashboard", request.url));
  }

  return NextResponse.next();
}

export const config = {
  matcher: [
    "/dashboard/:path*",
    "/home-scan/:path*",
    "/plan/:path*",
    "/household/:path*",
    "/wellness/:path*",
    "/masks/:path*",
    "/login",
    "/signup",
  ],
};
