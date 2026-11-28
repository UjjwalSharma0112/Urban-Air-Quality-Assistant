import { cookies } from "next/headers";
import { NextRequest, NextResponse } from "next/server";
import { getServerApiUrl } from "@/lib/env";

const SESSION_COOKIE = "bw_access_token";

type RouteContext = { params: Promise<{ path: string[] }> };

async function forward(request: NextRequest, context: RouteContext) {
  const { path } = await context.params;
  const segments = path.map((segment) => encodeURIComponent(segment)).join("/");

  let target: string;
  try {
    target = `${getServerApiUrl()}/api/${segments}${request.nextUrl.search}`;
  } catch (err) {
    const detail =
      err instanceof Error ? err.message : "Backend service is not configured.";
    return NextResponse.json({ detail }, { status: 503 });
  }

  const headers = new Headers();
  const contentType = request.headers.get("content-type");
  if (contentType) {
    headers.set("content-type", contentType);
  }

  const token = (await cookies()).get(SESSION_COOKIE)?.value;
  if (token) {
    headers.set("authorization", `Bearer ${token}`);
  }

  const body =
    request.method === "GET" || request.method === "HEAD"
      ? undefined
      : await request.arrayBuffer();

  let upstream: Response;
  try {
    upstream = await fetch(target, {
      method: request.method,
      headers,
      body,
      cache: "no-store",
    });
  } catch {
    return NextResponse.json(
      { detail: "Cannot reach the Airvana backend. Check the deployed backend URL." },
      { status: 502 }
    );
  }

  const text = await upstream.text();
  let response: NextResponse;

  if (!text) {
    response = new NextResponse(null, { status: upstream.status });
  } else if ((upstream.headers.get("content-type") || "").includes("application/json")) {
    try {
      const parsed: unknown = JSON.parse(text);
      if (parsed && typeof parsed === "object" && !Array.isArray(parsed)) {
        const safe = { ...(parsed as Record<string, unknown>) };
        delete safe.access_token;
        response = NextResponse.json(safe, { status: upstream.status });
      } else {
        response = NextResponse.json(parsed, { status: upstream.status });
      }
    } catch {
      response = new NextResponse(text, { status: upstream.status });
    }
  } else {
    response = new NextResponse(text, { status: upstream.status });
  }

  const setCookie = upstream.headers.get("set-cookie");
  if (setCookie) {
    response.headers.set("set-cookie", setCookie);
  }

  return response;
}

export const GET = forward;
export const POST = forward;
export const PUT = forward;
export const PATCH = forward;
export const DELETE = forward;
