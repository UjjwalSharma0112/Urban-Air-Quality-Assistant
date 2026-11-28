import { CheckCircle2, Home, MapPin, Users, Wrench } from "lucide-react";
import { AuthShell } from "@/components/auth/AuthShell";
import { SignupForm } from "@/components/auth/SignupForm";

export default function SignupPage() {
  return (
    <AuthShell
      eyebrow="Four small stages"
      title="Set up the home behind the advice."
      description="Add what you know. Airvana turns it into daily guidance and maintenance reminders."
      form={<SignupForm />}
      rows={
        <>
          <li className="flex items-center gap-3 py-3">
            <MapPin aria-hidden="true" className="h-4 w-4 shrink-0 text-emerald-600" />
            <span className="flex-1 text-sm text-slate-700">Choose your location</span>
            <span className="text-[11px] font-semibold text-emerald-700">01</span>
          </li>
          <li className="flex items-center gap-3 py-3">
            <Users aria-hidden="true" className="h-4 w-4 shrink-0 text-emerald-600" />
            <span className="flex-1 text-sm text-slate-700">Add your family</span>
            <span className="text-[11px] font-semibold text-emerald-700">02</span>
          </li>
          <li className="flex items-center gap-3 py-3">
            <Home aria-hidden="true" className="h-4 w-4 shrink-0 text-emerald-600" />
            <span className="flex-1 text-sm text-slate-700">Map your rooms</span>
            <span className="text-[11px] font-semibold text-emerald-700">03</span>
          </li>
          <li className="flex items-center gap-3 py-3">
            <Wrench aria-hidden="true" className="h-4 w-4 shrink-0 text-emerald-600" />
            <span className="flex-1 text-sm text-slate-700">Track appliances</span>
            <CheckCircle2 aria-hidden="true" className="h-4 w-4 text-emerald-600" />
          </li>
        </>
      }
    />
  );
}
