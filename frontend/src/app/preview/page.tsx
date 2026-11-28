import type { Metadata } from "next";
import Link from "next/link";
import {
  Activity,
  ArrowLeft,
  ArrowRight,
  CheckCircle2,
  Clock3,
  Home,
  MapPin,
  ShieldCheck,
  Wind,
  Wrench,
} from "lucide-react";

export const metadata: Metadata = {
  title: "Airvana public preview",
  description:
    "See a sample Airvana daily air-quality plan without signing in.",
};

const PLAN_ACTIONS = [
  {
    icon: Wind,
    title: "Keep the bedroom window closed until the evening",
    detail:
      "The sample outdoor reading is unhealthy, so short, well-timed ventilation is safer than leaving windows open all day.",
  },
  {
    icon: ShieldCheck,
    title: "Use an N95 for the school run",
    detail:
      "A child in the household has an outdoor window at 07:45. A well-fitted mask lowers inhaled particulate exposure during the commute.",
  },
  {
    icon: Home,
    title: "Run the bedroom purifier on high for 30 minutes",
    detail:
      "The room already has a purifier. A short high-speed cycle clears indoor particles before the family settles in.",
  },
  {
    icon: Clock3,
    title: "Move damp dusting to after 20:00",
    detail:
      "The sample forecast drops later in the day. Gentle damp cleaning then avoids stirring dust during peak outdoor pollution.",
  },
];

const MAINTENANCE = [
  {
    icon: Wrench,
    title: "Kitchen chimney deep clean",
    detail: "Overdue by 12 days · tied to the kitchen and its saved interval.",
  },
  {
    icon: Activity,
    title: "Air purifier pre-filter check",
    detail: "Due in 11 days · inspect the mesh if the bedroom looks dusty.",
  },
  {
    icon: CheckCircle2,
    title: "Clean AC filters",
    detail: "Due in 20 days · mesh filters in the living room unit.",
  },
];

export default function PreviewPage() {
  return (
    <div className="landing-shell relative">
      <section className="mx-auto max-w-6xl px-4 py-12 sm:px-6 sm:py-16">
        <Link
          href="/"
          className="inline-flex items-center gap-2 text-sm font-medium text-slate-600 hover:text-emerald-700"
        >
          <ArrowLeft aria-hidden="true" className="h-4 w-4" />
          Back to home
        </Link>

        <div
          className="hero-rise mt-10 inline-flex items-center gap-2 rounded-full border border-emerald-100 bg-white px-3 py-1 text-xs font-semibold uppercase tracking-[0.16em] text-emerald-700 shadow-sm"
          style={{ animationDelay: "60ms" }}
        >
          <span className="relative h-2 w-2 rounded-full bg-emerald-600" aria-hidden="true" />
          Public preview · no sign in required
        </div>

        <h1
          className="hero-rise mt-5 max-w-3xl text-[clamp(2rem,5vw,3.25rem)] font-semibold leading-tight tracking-tight text-slate-900"
          style={{ animationDelay: "140ms" }}
        >
          What Airvana gives a family on a smoggy day.
        </h1>
        <p
          className="hero-rise mt-4 max-w-2xl text-base leading-relaxed text-slate-600"
          style={{ animationDelay: "220ms" }}
        >
          This read-only preview uses sample data from a Bengaluru household.
          It shows the kind of practical, traceable guidance Airvana produces
          once a family saves its own rooms, routines, and appliances.
        </p>

        <div className="hero-rise mt-7 flex flex-wrap gap-3" style={{ animationDelay: "300ms" }}>
          <Link
            href="/signup"
            className="ripple inline-flex items-center gap-2 rounded-xl bg-emerald-600 px-5 py-2.5 text-sm font-semibold text-white shadow-sm transition hover:bg-emerald-700"
          >
            Create your household
            <ArrowRight aria-hidden="true" className="h-4 w-4" />
          </Link>
          <Link
            href="/"
            className="rounded-xl border border-slate-300 bg-white px-5 py-2.5 text-sm font-semibold text-slate-700 transition hover:bg-slate-50"
          >
            How it works
          </Link>
        </div>

        <div className="mt-12 grid gap-5 lg:grid-cols-12">
          <section className="rounded-3xl border border-emerald-100 bg-white p-6 shadow-sm lg:col-span-5">
            <div className="flex items-center gap-2 text-xs font-semibold uppercase tracking-[0.16em] text-emerald-700">
              <MapPin aria-hidden="true" className="h-4 w-4" />
              Sample outdoor air
            </div>
            <p className="mt-5 text-6xl font-semibold tracking-tight text-slate-900">168</p>
            <p className="mt-1 text-sm font-semibold text-rose-700">Unhealthy · Indian CPCb scale</p>
            <dl className="mt-6 grid grid-cols-2 gap-3 text-sm">
              <div className="rounded-xl border border-slate-200 p-3">
                <dt className="text-slate-500">PM2.5</dt>
                <dd className="mt-1 font-semibold text-slate-900">78 µg/m³</dd>
              </div>
              <div className="rounded-xl border border-slate-200 p-3">
                <dt className="text-slate-500">PM10</dt>
                <dd className="mt-1 font-semibold text-slate-900">112 µg/m³</dd>
              </div>
              <div className="rounded-xl border border-slate-200 p-3">
                <dt className="text-slate-500">Outdoor hours</dt>
                <dd className="mt-1 font-semibold text-slate-900">2.5 hours saved</dd>
              </div>
              <div className="rounded-xl border border-slate-200 p-3">
                <dt className="text-slate-500">Trend</dt>
                <dd className="mt-1 font-semibold text-slate-900">Improves after 20:00</dd>
              </div>
            </dl>
          </section>

          <section className="rounded-3xl border border-emerald-100 bg-white p-6 shadow-sm lg:col-span-7">
            <div className="flex items-center gap-2 text-xs font-semibold uppercase tracking-[0.16em] text-emerald-700">
              <ShieldCheck aria-hidden="true" className="h-4 w-4" />
              Today&apos;s plan
            </div>
            <div className="mt-5 grid gap-3">
              {PLAN_ACTIONS.map((action) => {
                const Icon = action.icon;
                return (
                  <article
                    key={action.title}
                    className="card-lift rounded-2xl border border-slate-200 p-4"
                  >
                    <div className="flex gap-3">
                      <span className="flex h-9 w-9 shrink-0 items-center justify-center rounded-xl bg-emerald-50 text-emerald-700">
                        <Icon aria-hidden="true" className="h-4 w-4" />
                      </span>
                      <div>
                        <h2 className="text-sm font-semibold text-slate-900">{action.title}</h2>
                        <p className="mt-1 text-sm leading-relaxed text-slate-600">
                          {action.detail}
                        </p>
                      </div>
                    </div>
                  </article>
                );
              })}
            </div>
          </section>
        </div>

        <section className="mt-5 rounded-3xl border border-emerald-100 bg-white p-6 shadow-sm">
          <div className="flex items-center gap-2 text-xs font-semibold uppercase tracking-[0.16em] text-emerald-700">
            <Wrench aria-hidden="true" className="h-4 w-4" />
            Maintenance tied to saved devices
          </div>
          <div className="mt-5 grid gap-3 md:grid-cols-3">
            {MAINTENANCE.map((item) => {
              const Icon = item.icon;
              return (
                <article key={item.title} className="rounded-2xl border border-slate-200 p-4">
                  <Icon aria-hidden="true" className="h-5 w-5 text-emerald-700" />
                  <h2 className="mt-3 text-sm font-semibold text-slate-900">{item.title}</h2>
                  <p className="mt-1 text-sm leading-relaxed text-slate-600">{item.detail}</p>
                </article>
              );
            })}
          </div>
        </section>

        <p className="mt-8 text-xs leading-relaxed text-slate-500">
          Preview data is illustrative only. Live readings, household-specific
          plans, and saved maintenance history require an account.
        </p>
      </section>
    </div>
  );
}
