import type { CSSProperties, ReactNode } from "react";
import { Wind } from "lucide-react";
import { TiltCard } from "@/components/landing/TiltCard";

interface AuthShellProps {
  form: ReactNode;
  eyebrow: string;
  title: string;
  description: string;
  rows: ReactNode;
}

export function AuthShell({
  form,
  eyebrow,
  title,
  description,
  rows,
}: AuthShellProps) {
  return (
    <div className="landing-shell relative">
      <div className="relative mx-auto grid min-h-[calc(100vh-65px)] max-w-6xl items-center gap-8 px-4 py-10 sm:px-6 lg:grid-cols-12">
        <div
          className="hero-rise lg:col-span-7"
          style={{ animationDelay: "90ms" } as CSSProperties}
        >
          {form}
        </div>

        <aside
          className="hero-rise hidden lg:col-span-5 lg:block"
          style={{ animationDelay: "220ms" } as CSSProperties}
        >
          <TiltCard className="relative rounded-3xl border border-emerald-100 bg-white p-7 shadow-sm">
            <div
              className="absolute inset-x-10 top-0 h-px bg-emerald-200"
              aria-hidden="true"
            />

            <div className="relative flex items-center gap-2 text-xs font-semibold uppercase tracking-[0.16em] text-emerald-700">
              <span className="relative flex h-2 w-2" aria-hidden="true">
                <span className="pulse-ring" />
                <span className="pulse-ring" style={{ animationDelay: "1.05s" }} />
                <span className="relative h-2 w-2 rounded-full bg-emerald-600" />
              </span>
              <Wind aria-hidden="true" className="h-4 w-4" />
              {eyebrow}
            </div>

            <h2 className="relative mt-4 text-2xl font-semibold tracking-tight text-slate-900">
              {title}
            </h2>
            <p className="relative mt-2 text-sm leading-relaxed text-slate-600">
              {description}
            </p>

            <ol className="relative mt-6 divide-y divide-emerald-100 rounded-2xl bg-white px-4 ring-1 ring-emerald-100">
              {rows}
            </ol>
          </TiltCard>
        </aside>
      </div>
    </div>
  );
}
