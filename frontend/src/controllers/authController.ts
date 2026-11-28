import { authService } from "@/services/authService";
import type {
  AuthResponse,
  LoginPayload,
  ProtectedOverview,
  SignupPayload,
} from "@/types/auth";

export const authController = {
  async login(payload: LoginPayload): Promise<AuthResponse> {
    const email = payload.email.trim();
    if (!email || !payload.password) {
      throw new Error("Email and password are required.");
    }
    return authService.login({
      email,
      password: payload.password,
    });
  },

  async signup(payload: SignupPayload): Promise<AuthResponse> {
    const email = payload.email.trim();
    if (!email || payload.password.length < 8) {
      throw new Error("Please enter a valid email and a password of at least 8 characters.");
    }
    return authService.signup({
      email,
      password: payload.password,
      full_name: payload.full_name?.trim() || undefined,
    });
  },

  async loginWithGoogle(credential: string): Promise<AuthResponse> {
    if (!credential) {
      throw new Error("Could not complete Google Sign-In. Please try again.");
    }
    return authService.googleAuth({ credential });
  },

  async logout(): Promise<void> {
    try {
      await authService.logout();
    } catch {
      // Clear local session even if backend cookie deletion fails
    }
    await authService.clearSessionCookie();
  },

  async fetchDashboardOverview(): Promise<ProtectedOverview> {
    return authService.getProtectedOverview();
  },
};
