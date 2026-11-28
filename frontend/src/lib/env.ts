export function getServerApiUrl(): string {
  const configured =
    process.env.BACKEND_API_URL || process.env.NEXT_PUBLIC_API_URL;
  const loopbackHost =
    "(?:localhost|127\\.0\\.0\\.1|0\\.0\\.0\\.0|\\[::1\\]|::1)";
  const isLocal =
    configured !== undefined &&
    new RegExp(`^https?://${loopbackHost}(:\\d+)?(/|$)`, "i").test(configured);

  if (!configured || (process.env.NODE_ENV === "production" && isLocal)) {
    if (process.env.NODE_ENV === "production") {
      throw new Error(
        "BACKEND_API_URL must point to the deployed backend in production."
      );
    }
    return "http://localhost:8000";
  }

  return configured.replace(/\/+$/, "");
}

export function getGoogleClientId(): string {
  return (process.env.NEXT_PUBLIC_GOOGLE_CLIENT_ID || "").trim();
}
