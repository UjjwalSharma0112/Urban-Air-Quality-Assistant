import { apiRequest } from "@/services/apiClient";
import type {
  AuthResponse,
  GoogleAuthPayload,
  LoginPayload,
  ProtectedOverview,
  SignupPayload,
  User,
} from "@/types/auth";

export const authService = {
  signup(payload: SignupPayload): Promise<AuthResponse> {
    return apiRequest<AuthResponse>("/api/auth/signup", {
      method: "POST",
      body: JSON.stringify(payload),
    });
  },

  login(payload: LoginPayload): Promise<AuthResponse> {
    return apiRequest<AuthResponse>("/api/auth/login", {
      method: "POST",
      body: JSON.stringify(payload),
    });
  },

  googleAuth(payload: GoogleAuthPayload): Promise<AuthResponse> {
    return apiRequest<AuthResponse>("/api/auth/google", {
      method: "POST",
      body: JSON.stringify(payload),
    });
  },

  logout(): Promise<{ message: string }> {
    return apiRequest<{ message: string }>("/api/auth/logout", {
      method: "POST",
    });
  },

  getMe(token: string): Promise<User> {
    return apiRequest<User>("/api/auth/me", {
      method: "GET",
      token,
    });
  },

  getProtectedOverview(token: string): Promise<ProtectedOverview> {
    return apiRequest<ProtectedOverview>("/api/protected/overview", {
      method: "GET",
      token,
    });
  },

  async saveSessionCookie(accessToken: string): Promise<void> {
    const res = await fetch("/api/auth/session", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ access_token: accessToken }),
    });
    if (!res.ok) {
      throw new Error("Unable to complete sign-in. Please try again.");
    }
  },

  async clearSessionCookie(): Promise<void> {
    await fetch("/api/auth/session", { method: "DELETE" });
  },

  async restoreSession(): Promise<{
    authenticated: boolean;
    user: User | null;
    accessToken: string | null;
  }> {
    const res = await fetch("/api/auth/session", {
      method: "GET",
      cache: "no-store",
    });
    if (!res.ok) {
      return { authenticated: false, user: null, accessToken: null };
    }
    const data = await res.json();
    return {
      authenticated: Boolean(data.authenticated),
      user: data.user ?? null,
      accessToken: data.access_token ?? null,
    };
  },
};
