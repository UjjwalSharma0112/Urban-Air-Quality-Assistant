export interface User {
  id: string;
  email: string;
  full_name: string | null;
  auth_provider: string;
  avatar_url: string | null;
  is_active: boolean;
  created_at: string;
}

export interface AuthResponse {
  token_type: string;
  user: User;
}

export interface LoginPayload {
  email: string;
  password: string;
}

export interface SignupPayload {
  email: string;
  password: string;
  full_name?: string;
}

export interface GoogleAuthPayload {
  credential: string;
}

export interface ProtectedOverview {
  authenticated: boolean;
  user: User;
  household_configured?: boolean;
  overdue_maintenance_count?: number;
  due_maintenance_count?: number;
  modules: Array<{
    key: string;
    label: string;
    status: string;
  }>;
}
