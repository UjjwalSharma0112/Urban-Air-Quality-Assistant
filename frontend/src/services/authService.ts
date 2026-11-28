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

  getMe(): Promise<User> {
    return apiRequest<User>("/api/auth/me");
  },

  getProtectedOverview(): Promise<ProtectedOverview> {
    return apiRequest<ProtectedOverview>("/api/protected/overview");
  },

  async clearSessionCookie(): Promise<void> {
    await fetch("/api/auth/session", { method: "DELETE" });
  },

  async restoreSession(): Promise<{
    authenticated: boolean;
    user: User | null;
  }> {
    const res = await fetch("/api/auth/session", {
      cache: "no-store",
    });
    if (!res.ok) {
      return { authenticated: false, user: null };
    }
    const data = await res.json();
    return {
      authenticated: Boolean(data.authenticated),
      user: data.user ?? null,
    };
  },
};
