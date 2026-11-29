function normalizeDetail(value: unknown, status: number): string {
  const fallback = "Something went wrong. Please try again.";
  if (status === 0 || status >= 500) return fallback;
  if (typeof value !== "string") return fallback;
  const detail = value.trim();
  if (!detail || detail === "[object Object]" || detail.length > 300) {
    return fallback;
  }
  return detail;
}

export class ApiError extends Error {
  status: number;
  detail: string;

  constructor(status: number, detail: string) {
    super(detail);
    this.name = "ApiError";
    this.status = status;
    this.detail = detail;
  }
}

export async function apiRequest<T>(
  path: string,
  options: RequestInit = {}
): Promise<T> {
  const { headers, ...rest } = options;
  const normalizedPath = path.startsWith("/") ? path : `/${path}`;

  const requestHeaders = new Headers(headers);
  if (
    !requestHeaders.has("Content-Type") &&
    rest.body &&
    !(rest.body instanceof FormData)
  ) {
    requestHeaders.set("Content-Type", "application/json");
  }

  let response: Response;
  try {
    response = await fetch(normalizedPath, {
      ...rest,
      headers: requestHeaders,
      credentials: "include",
    });
  } catch {
    throw new ApiError(
      0,
      "Cannot reach the Airvana service. Check your connection and try again."
    );
  }

  const contentType = response.headers.get("content-type") || "";
  const isJson = contentType.includes("application/json");
  const data = isJson ? await response.json() : null;

  if (!response.ok) {
    const detail =
      (data && (data.detail || data.message)) ||
      "Something went wrong. Please try again.";
    throw new ApiError(response.status, normalizeDetail(detail, response.status));
  }

  return data as T;
}
