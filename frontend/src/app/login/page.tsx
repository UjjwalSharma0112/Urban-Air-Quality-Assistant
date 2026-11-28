import { Suspense } from "react";
import { CheckCircle2, Home, MapPin, Users } from "lucide-react";
import { AuthShell } from "@/components/auth/AuthShell";
import { LoginForm } from "@/components/auth/LoginForm";

export default function LoginPage() {
  return (
    <AuthShell
      eyebrow="Airvana home plan"
      title="Pick up where you left off."
      description="Your location, family, rooms, and maintenance schedule stay in one quiet place."
      form={
        <Suspense fallback={<div className="text-sm text-slate-500">Loading...</div>}>
          <LoginForm />
        </Suspense>
      }
      rows={
        <>
          <li className="flex items-center gap-3 py-3">
            <MapPin aria-hidden="true" className="h-4 w-4 shrink-0 text-emerald-600" />
            <span className="flex-1 text-sm text-slate-700">Location &amp; AQI scale</span>
            <CheckCircle2 aria-hidden="true" className="h-4 w-4 text-emerald-600" />
          </li>
          <li className="flex items-center gap-3 py-3">
            <Users aria-hidden="true" className="h-4 w-4 shrink-0 text-emerald-600" />
            <span className="flex-1 text-sm text-slate-700">Family routines</span>
            <CheckCircle2 aria-hidden="true" className="h-4 w-4 text-emerald-600" />
          </li>
          <li className="flex items-center gap-3 py-3">
            <Home aria-hidden="true" className="h-4 w-4 shrink-0 text-emerald-600" />
            <span className="flex-1 text-sm text-slate-700">Rooms &amp; appliances</span>
            <CheckCircle2 aria-hidden="true" className="h-4 w-4 text-emerald-600" />
          </li>
        </>
      }
    />
  );
}
