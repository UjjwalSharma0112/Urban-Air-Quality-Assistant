import { Suspense } from "react";
import { LoginForm } from "@/components/auth/LoginForm";

export default function LoginPage() {
  return (
    <div className="flex min-h-[calc(100vh-65px)] items-center justify-center px-4 py-12">
      <Suspense
        fallback={
          <div className="text-sm text-slate-500">Loading...</div>
        }
      >
        <LoginForm />
      </Suspense>
    </div>
  );
}
