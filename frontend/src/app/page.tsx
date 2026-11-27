import Link from "next/link";
import { Sparkles } from "lucide-react";

export default function HomePage() {
  return (
    <div className="mx-auto max-w-6xl px-4 py-16 sm:px-6">
      <div className="max-w-2xl">
        <span className="inline-flex items-center gap-1.5 rounded-full bg-emerald-50 px-3 py-1 text-xs font-semibold text-emerald-700 ring-1 ring-emerald-200">
          <Sparkles className="h-3.5 w-3.5" />
          Personal &amp; Family Air-Quality Assistant
        </span>
        <h1 className="mt-4 text-4xl font-bold tracking-tight text-slate-900 sm:text-5xl">
          Practical daily air-quality plans tailored to your home.
        </h1>
        <p className="mt-4 text-lg text-slate-600">
          Save your home profile once—including your rooms, appliances, and
          plants—and combine it with live outdoor air quality to get clear,
          practical actions every day.
        </p>

        <div className="mt-8 flex flex-wrap gap-3">
          <Link
            href="/signup"
            className="rounded-lg bg-emerald-600 px-5 py-2.5 text-sm font-semibold text-white shadow-sm hover:bg-emerald-700"
          >
            Get started
          </Link>
          <Link
            href="/login"
            className="rounded-lg border border-slate-300 bg-white px-5 py-2.5 text-sm font-semibold text-slate-700 hover:bg-slate-50"
          >
            Sign in
          </Link>
          <Link
            href="/dashboard"
            className="rounded-lg px-4 py-2.5 text-sm font-medium text-emerald-700 hover:bg-emerald-50"
          >
            Open Dashboard →
          </Link>
        </div>
      </div>
    </div>
  );
}
