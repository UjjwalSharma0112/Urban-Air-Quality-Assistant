"use client";

import React, {
  createContext,
  useCallback,
  useContext,
  useEffect,
  useState,
} from "react";
import { GoogleOAuthProvider } from "@react-oauth/google";
import { authController } from "@/controllers/authController";
import { authService } from "@/services/authService";
import { getGoogleClientId } from "@/lib/env";
import type { LoginPayload, SignupPayload, User } from "@/types/auth";

interface AuthContextValue {
  user: User | null;
  accessToken: string | null;
  isLoading: boolean;
  isAuthenticated: boolean;
  login: (payload: LoginPayload) => Promise<User>;
  signup: (payload: SignupPayload) => Promise<User>;
  loginWithGoogle: (credential: string) => Promise<User>;
  logout: () => Promise<void>;
  refreshSession: () => Promise<void>;
}

const AuthContext = createContext<AuthContextValue | undefined>(undefined);

export function AuthProvider({ children }: { children: React.ReactNode }) {
  const [user, setUser] = useState<User | null>(null);
  const [accessToken, setAccessToken] = useState<string | null>(null);
  const [isLoading, setIsLoading] = useState<boolean>(true);

  const refreshSession = useCallback(async () => {
    setIsLoading(true);
    try {
      const session = await authService.restoreSession();
      setUser(session.user);
      setAccessToken(session.accessToken);
    } catch {
      setUser(null);
      setAccessToken(null);
    } finally {
      setIsLoading(false);
    }
  }, []);

  useEffect(() => {
    void refreshSession();
  }, [refreshSession]);

  const login = useCallback(async (payload: LoginPayload) => {
    const res = await authController.login(payload);
    setUser(res.user);
    setAccessToken(res.access_token);
    return res.user;
  }, []);

  const signup = useCallback(async (payload: SignupPayload) => {
    const res = await authController.signup(payload);
    setUser(res.user);
    setAccessToken(res.access_token);
    return res.user;
  }, []);

  const loginWithGoogle = useCallback(async (credential: string) => {
    const res = await authController.loginWithGoogle(credential);
    setUser(res.user);
    setAccessToken(res.access_token);
    return res.user;
  }, []);

  const logout = useCallback(async () => {
    await authController.logout();
    setUser(null);
    setAccessToken(null);
  }, []);

  const value: AuthContextValue = {
    user,
    accessToken,
    isLoading,
    isAuthenticated: Boolean(user && accessToken),
    login,
    signup,
    loginWithGoogle,
    logout,
    refreshSession,
  };

  const googleClientId = getGoogleClientId();

  const content = (
    <AuthContext.Provider value={value}>{children}</AuthContext.Provider>
  );

  if (googleClientId) {
    return (
      <GoogleOAuthProvider clientId={googleClientId}>
        {content}
      </GoogleOAuthProvider>
    );
  }

  return content;
}

export function useAuth(): AuthContextValue {
  const ctx = useContext(AuthContext);
  if (!ctx) {
    throw new Error("useAuth must be used within an AuthProvider.");
  }
  return ctx;
}
