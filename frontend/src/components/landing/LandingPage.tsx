"use client";

import Link from "next/link";
import { useRouter } from "next/navigation";
import * as React from "react";
import {
  Activity,
  ArrowRight,
  CalendarDays,
  CheckCircle2,
  Clock3,
  Home,
  MapPin,
  Shield,
  Wind,
  Wrench,
} from "lucide-react";
import { useAuth } from "@/context/AuthContext";
import { DEMO_ACCOUNT } from "@/lib/demoAccount";
import { CountUp } from "./CountUp";
import { MagneticLink } from "./MagneticLink";
import { Reveal } from "./Reveal";
import { TiltCard } from "./TiltCard";

const STAGGER = [0, 90, 180, 300, 440, 580, 720] as const;

const rise = (index: number) =>
  ({ animationDelay: `${STAGGER[index] ?? 0}ms` }) as React.CSSProperties;

const PILLARS = [
  {
    title: "Describe your space",
    body: "Add rooms, members, devices, and the routines that already shape your day.",
    icon: Home,
  },
  {
    title: "Read the air around you",
    body: "Outdoor conditions become advice that fits your household, not a generic city average.",
    icon: Activity,
  },
  {
    title: "Know what to do next",
    body: "Get mask guidance, ventilation prompts, and maintenance reminders in one daily plan.",
    icon: CheckCircle2,
  },
  {
    title: "Keep reminders specific",
    body: "Every task stays tied to a room, a device, and the interval you actually use.",
    icon: Wrench,
  },
] as const;

const STATS = [
  { label: "Setup steps", value: 3, suffix: "" },
  { label: "Daily plan per day", value: 1, suffix: "" },
  { label: "Context sources", value: 4, suffix: "" },
] as const;

export function LandingPage() {
  const { login } = useAuth();
  const router = useRouter();
  const [demoLoading, setDemoLoading] = React.useState(false);
  const [demoError, setDemoError] = React.useState<string | null>(null);
  const demoInFlight = React.useRef(false);

  async function handleDemoLogin() {
    if (demoInFlight.current) return;
    demoInFlight.current = true;
    setDemoError(null);
    setDemoLoading(true);
    try {
      await login(DEMO_ACCOUNT);
      router.push("/dashboard");
      router.refresh();
    } catch (err) {
      setDemoError(
        err instanceof Error
          ? err.message
          : "Unable to open the demo account. Please try again."
      );
      setDemoLoading(false);
      demoInFlight.current = false;
    }
  }

  return (
    <div className="landing-shell">
      <section aria-label="Airvana overview" className="hero-viewport relative flex items-center">

        <div className="relative mx-auto w-full max-w-6xl px-4 pb-16 pt-14 sm:px-6 sm:pt-20">
          <div className="grid items-center gap-12 lg:grid-cols-12 lg:gap-10">
            <div className="max-w-2xl lg:col-span-6">
              <span
                className="hero-rise inline-flex items-center gap-2 rounded-full border border-emerald-100 bg-white/80 px-3 py-1 text-xs font-semibold text-emerald-700 shadow-sm backdrop-blur"
                style={rise(0)}
              >
                <span className="relative flex h-2 w-2" aria-hidden="true">
                  <span className="pulse-ring" />
                  <span className="pulse-ring" style={{ animationDelay: "1.05s" }} />
                  <span className="relative h-2 w-2 rounded-full bg-emerald-600" />
                </span>
                Personal &amp; family air-quality assistant
              </span>

              <h1 className="mt-6 text-[clamp(2.6rem,7vw,4.75rem)] font-semibold leading-[1.05] tracking-tight text-slate-900">
                <span className="hero-rise block" style={rise(1)}>
                  A daily air-quality plan
                </span>
                <span className="hero-rise block" style={rise(2)}>
                  that knows your home.
                </span>
              </h1>

              <p
                className="hero-rise mt-5 max-w-xl text-lg leading-relaxed text-slate-600"
                style={rise(3)}
              >
                Save your rooms, routines, and appliances once. Airvana pairs
                them with local outdoor conditions and tells you what to do
                next.
              </p>

              <div className="hero-rise mt-8 flex flex-wrap items-center gap-3" style={rise(4)}>
                <button
                  type="button"
                  onClick={handleDemoLogin}
                  disabled={demoLoading}
                  aria-busy={demoLoading}
                  className="group ripple inline-flex items-center gap-2 rounded-xl bg-emerald-600 px-5 py-2.5 text-sm font-semibold text-white shadow-lg shadow-emerald-600/20 transition hover:bg-emerald-700 disabled:cursor-not-allowed disabled:opacity-60"
                >
                  {demoLoading ? "Opening demo..." : "Test product"}
                  <ArrowRight aria-hidden="true" className="h-4 w-4 transition-transform duration-200 group-hover:translate-x-1" />
                </button>
                <MagneticLink
                  href="/signup"
                  className="ripple inline-flex items-center gap-2 rounded-xl border border-slate-200 bg-white/90 px-5 py-2.5 text-sm font-semibold text-slate-700 shadow-sm backdrop-blur transition hover:-translate-y-0.5 hover:bg-white"
                >
                  Get started
                  <ArrowRight aria-hidden="true" className="h-4 w-4 transition-transform duration-200 group-hover:translate-x-1" />
                </MagneticLink>
                <Link
                  href="/preview"
                  className="inline-flex items-center rounded-xl px-4 py-2.5 text-sm font-medium text-emerald-700 transition hover:bg-emerald-50"
                >
                  Public preview →
                </Link>
              </div>

              {demoError && (
                <p role="alert" className="mt-3 text-sm text-red-700">
                  {demoError}
                </p>
              )}

              <p className="hero-rise mt-5 text-sm text-slate-500" style={rise(5)}>
                Start with the rooms and routines you already know.
              </p>
            </div>

            <div className="hero-rise lg:col-span-6" style={rise(4)}>
              <TiltCard className="relative h-[390px] overflow-hidden rounded-[24px] border border-emerald-100 bg-white/75 shadow-xl shadow-emerald-900/10 backdrop-blur-xl sm:h-[470px] sm:rounded-[28px]">
                <div className="absolute inset-x-10 top-0 h-px bg-emerald-200" aria-hidden="true" />
                <div className="absolute left-5 top-5 w-[112%] rounded-2xl border border-slate-200 bg-white shadow-lg shadow-emerald-900/5 sm:left-8 sm:top-7 sm:w-[108%]">
                  <div className="flex items-center justify-between border-b border-slate-100 px-5 py-3">
                    <div className="flex items-center gap-2 text-slate-900">
                      <span className="flex h-7 w-7 items-center justify-center rounded-lg bg-emerald-500 text-white">
                        <Wind aria-hidden="true" className="h-4 w-4" />
                      </span>
                      <div className="h-2 w-24 rounded-full bg-slate-200" />
                    </div>
                    <div className="h-6 w-20 rounded-full bg-emerald-50" />
                  </div>

                  <div className="px-5 py-5">
                    <div className="flex items-start justify-between gap-4">
                      <div>
                        <p className="mt-1 text-4xl font-semibold tracking-tight text-slate-900">
                          52
                        </p>
                        <p className="mt-1 flex items-center gap-1 text-xs text-slate-600">
                          <MapPin aria-hidden="true" className="h-3.5 w-3.5 text-emerald-600" />
                          Moderate · Bengaluru
                        </p>
                      </div>
                      <div className="rounded-xl bg-emerald-50 p-3 text-emerald-700">
                        <Home aria-hidden="true" className="h-5 w-5" />
                      </div>
                    </div>

                    <div className="mt-5 divide-y divide-slate-100">
                      <div className="flex items-center gap-3 py-3">
                        <Shield aria-hidden="true" className="h-4 w-4 shrink-0 text-emerald-600" />
                        <p className="min-w-0 flex-1 text-sm text-slate-700">Well-fitted N95</p>
                        <span className="text-xs font-medium text-emerald-700">Advised</span>
                      </div>
                      <div className="flex items-center gap-3 py-3">
                        <Wrench aria-hidden="true" className="h-4 w-4 shrink-0 text-emerald-600" />
                        <p className="min-w-0 flex-1 text-sm text-slate-700">Bedroom AC filter</p>
                        <span className="text-xs font-medium text-slate-500">In 6 days</span>
                      </div>
                      <div className="flex items-center gap-3 py-3">
                        <Clock3 aria-hidden="true" className="h-4 w-4 shrink-0 text-emerald-600" />
                        <div className="h-2 w-2/3 rounded-full bg-slate-100">
                          <div className="metric-bar h-full w-2/3 rounded-full bg-emerald-200" />
                        </div>
                        <div className="h-2 w-12 rounded-full bg-slate-100" />
                      </div>
                    </div>

                    <div className="mt-6 space-y-3" aria-hidden="true">
                      <div className="h-2 w-[62%] rounded-full bg-slate-100" />
                      <div className="h-2 w-[46%] rounded-full bg-slate-100" />
                      <div className="h-2 w-[71%] rounded-full bg-slate-100" />
                    </div>
                  </div>
                </div>

                <div className="float-slow absolute bottom-4 left-4 right-4 rounded-2xl border border-emerald-100 bg-white/95 p-3.5 text-slate-900 shadow-lg shadow-emerald-900/10 backdrop-blur sm:bottom-9 sm:-left-3 sm:right-auto sm:w-[18rem] sm:p-4">
                  <p className="text-[11px] font-semibold uppercase tracking-[0.14em] text-emerald-700">
                    Next step
                  </p>
                  <p className="mt-2 text-[13px] leading-relaxed text-slate-700 sm:text-sm">
                    Add your rooms once. Airvana handles the reminders.
                  </p>
                </div>
              </TiltCard>
            </div>
          </div>

          <div className="hero-rise mt-12 flex justify-center" style={rise(6)}>
            <span className="scroll-cue flex items-center gap-2 text-xs font-medium uppercase tracking-[0.18em] text-slate-400">
              Scroll to explore
              <ArrowRight aria-hidden="true" className="h-3.5 w-3.5 rotate-90" />
            </span>
          </div>
        </div>
      </section>

      <section
        aria-label="Product summary"
        className="relative border-y border-emerald-100 bg-white/70 backdrop-blur-sm"
      >
        <div className="mx-auto max-w-6xl px-4 py-10 sm:px-6 sm:py-12">
          <dl className="grid gap-8 sm:grid-cols-3">
            {STATS.map((stat, index) => (
              <Reveal key={stat.label} delay={index * 90} duration={620}>
                <div className="text-center sm:text-left">
                  <dt className="text-xs font-semibold uppercase tracking-[0.16em] text-emerald-700">
                    {stat.label}
                  </dt>
                  <dd className="mt-2 text-4xl font-semibold tracking-tight text-slate-900">
                    <CountUp value={stat.value} suffix={stat.suffix} />
                  </dd>
                </div>
              </Reveal>
            ))}
          </dl>
        </div>
      </section>

      <section
        aria-label="How Airvana works"
        className="mx-auto max-w-6xl px-4 py-20 sm:px-6 sm:py-24"
      >
        <Reveal>
          <p className="text-xs font-semibold uppercase tracking-[0.16em] text-emerald-700">
            How it works
          </p>
          <h2 className="mt-3 max-w-2xl text-[clamp(1.75rem,5vw,3rem)] font-semibold tracking-tight text-slate-900">
            Three steps. Then a clear next move every day.
          </h2>
        </Reveal>

        <div className="mt-10 grid gap-5 sm:grid-cols-2 lg:grid-cols-4">
          {PILLARS.map((item, index) => {
            const Icon = item.icon;
            return (
              <Reveal key={item.title} delay={index * 100} duration={680}>
                <article className="card-lift group relative h-full overflow-hidden rounded-2xl border border-slate-200 bg-white p-6 shadow-sm">
                  <div className="relative">
                    <div className="flex h-10 w-10 items-center justify-center rounded-xl bg-emerald-50 text-emerald-700">
                      <Icon aria-hidden="true" className="h-5 w-5" />
                    </div>
                    <p className="mt-5 text-xs font-semibold text-emerald-700">
                      {String(index + 1).padStart(2, "0")} / Airvana
                    </p>
                    <h3 className="mt-1 text-lg font-semibold text-slate-900">
                      {item.title}
                    </h3>
                    <p className="mt-2 text-sm leading-relaxed text-slate-600">
                      {item.body}
                    </p>
                  </div>
                </article>
              </Reveal>
            );
          })}
        </div>
      </section>

      <section
        aria-label="Inside Airvana"
        className="border-y border-slate-200 bg-white/80 py-20 backdrop-blur-sm sm:py-24"
      >
        <div className="mx-auto max-w-6xl px-4 sm:px-6">
          <div className="flex flex-wrap items-end justify-between gap-6">
            <Reveal>
              <p className="text-xs font-semibold uppercase tracking-[0.16em] text-emerald-700">
                Inside Airvana
              </p>
              <h2 className="mt-3 max-w-2xl text-[clamp(1.75rem,5vw,3rem)] font-semibold tracking-tight text-slate-900">
                A dashboard that explains the day, not just the number.
              </h2>
            </Reveal>
            <Reveal delay={120}>
              <Link
                href="/preview"
                className="inline-flex items-center gap-2 text-sm font-semibold text-emerald-700 hover:text-emerald-800"
              >
                Open public preview
                <ArrowRight aria-hidden="true" className="h-4 w-4" />
              </Link>
            </Reveal>
          </div>

          <div className="mt-10 grid gap-5 lg:grid-cols-12">
            <Reveal direction="left" className="lg:col-span-7">
              <div className="h-full overflow-hidden rounded-3xl border border-slate-200 bg-white shadow-sm">
                <div className="flex items-center justify-between border-b border-slate-100 px-5 py-3">
                  <div className="flex items-center gap-2 text-sm font-semibold text-slate-900">
                    <CalendarDays aria-hidden="true" className="h-4 w-4 text-emerald-600" />
                    Today
                  </div>
                  <span className="rounded-full bg-emerald-50 px-2.5 py-1 text-[11px] font-medium text-emerald-700">
                    Plan ready
                  </span>
                </div>
                <div className="grid sm:grid-cols-[0.9fr,1.1fr]">
                  <div className="border-b border-slate-100 px-5 py-6 sm:border-b-0 sm:border-r">
                    <p className="text-xs text-slate-500">Outdoor AQI</p>
                    <p className="mt-1 text-5xl font-semibold tracking-tight text-slate-900">52</p>
                    <p className="mt-2 text-sm text-slate-600">Moderate · Bengaluru</p>
                  </div>
                  <div className="divide-y divide-slate-100">
                    <div className="flex items-center gap-3 px-5 py-4">
                      <Shield aria-hidden="true" className="h-4 w-4 shrink-0 text-emerald-600" />
                      <p className="min-w-0 flex-1 text-sm text-slate-700">
                        Well-fitted N95 for the commute
                      </p>
                      <span className="text-xs font-medium text-emerald-700">Advised</span>
                    </div>
                    <div className="flex items-center gap-3 px-5 py-4">
                      <Wind aria-hidden="true" className="h-4 w-4 shrink-0 text-emerald-600" />
                      <p className="min-w-0 flex-1 text-sm text-slate-700">Living room windows</p>
                      <span className="text-xs font-medium text-slate-500">Short opening</span>
                    </div>
                    <div className="flex items-center gap-3 px-5 py-4">
                      <Wrench aria-hidden="true" className="h-4 w-4 shrink-0 text-emerald-600" />
                      <p className="min-w-0 flex-1 text-sm text-slate-700">Bedroom AC filter</p>
                      <span className="text-xs font-medium text-slate-500">In 6 days</span>
                    </div>
                  </div>
                </div>
              </div>
            </Reveal>

            <div className="grid gap-5 sm:grid-cols-2 lg:col-span-5 lg:grid-cols-1">
              <Reveal direction="right" delay={120}>
                <div className="h-full rounded-3xl bg-emerald-50 p-6 text-slate-900 ring-1 ring-emerald-100">
                  <div className="flex items-center gap-2 text-emerald-700">
                    <Shield aria-hidden="true" className="h-4 w-4" />
                    <p className="text-xs font-semibold uppercase tracking-[0.14em]">Mask guide</p>
                  </div>
                  <p className="mt-4 text-2xl font-semibold">N95 recommended</p>
                  <p className="mt-2 text-sm leading-relaxed text-slate-600">
                    Matched to today&apos;s outdoor conditions and your commute.
                  </p>
                </div>
              </Reveal>
              <Reveal direction="right" delay={220}>
                <div className="h-full rounded-3xl border border-slate-200 bg-white p-6">
                  <div className="flex items-center gap-2 text-emerald-700">
                    <Home aria-hidden="true" className="h-4 w-4" />
                    <p className="text-xs font-semibold uppercase tracking-[0.14em]">My Home</p>
                  </div>
                  <div className="mt-4 flex items-center justify-between">
                    <p className="text-2xl font-semibold text-slate-900">4 rooms</p>
                    <CheckCircle2 aria-hidden="true" className="h-5 w-5 text-emerald-600" />
                  </div>
                  <p className="mt-2 text-sm leading-relaxed text-slate-600">
                    Room context keeps every reminder specific.
                  </p>
                </div>
              </Reveal>
            </div>
          </div>
        </div>
      </section>

      <section
        aria-label="Grounded recommendations"
        className="mx-auto max-w-6xl px-4 py-20 sm:px-6 sm:py-24"
      >
        <div className="grid gap-6 lg:grid-cols-[0.85fr,1.15fr] lg:items-center">
          <Reveal direction="left">
            <div>
              <p className="text-xs font-semibold uppercase tracking-[0.16em] text-emerald-700">
                Grounded by default
              </p>
              <h2 className="mt-3 text-[clamp(1.75rem,5vw,3rem)] font-semibold tracking-tight text-slate-900">
                Advice you can trace back to something you saved.
              </h2>
              <p className="mt-4 max-w-xl text-base leading-relaxed text-slate-600">
                AI proposes the wording. Deterministic checks keep numbers,
                rooms, devices, dates, and intervals tied to your household
                context.
              </p>
            </div>
          </Reveal>

          <Reveal direction="right" delay={120}>
            <div className="relative overflow-hidden rounded-3xl border border-emerald-100 bg-white p-8 shadow-sm">
              <span className="relative inline-flex text-6xl font-semibold tracking-tight text-emerald-700">
                <CountUp value={0} />
              </span>
              <span className="relative ml-3 inline-flex h-3 w-3" aria-hidden="true">
                <span className="pulse-ring border-emerald-500" />
                <span className="pulse-ring border-emerald-500" style={{ animationDelay: "1.05s" }} />
                <span className="relative h-3 w-3 rounded-full bg-emerald-500" />
              </span>
              <p className="relative mt-4 text-lg font-medium text-slate-900">
                invented device specifications
              </p>
              <div className="relative mt-6 grid gap-3 sm:grid-cols-2">
                {[
                  "Saved AQI only",
                  "Saved room names only",
                  "Saved device models only",
                  "Saved intervals only",
                ].map((item) => (
                  <div
                    key={item}
                    className="flex items-center gap-2 rounded-xl border border-slate-200 bg-white/80 px-3 py-2 text-sm text-slate-700"
                  >
                    <CheckCircle2 aria-hidden="true" className="h-4 w-4 text-emerald-600" />
                    {item}
                  </div>
                ))}
              </div>
            </div>
          </Reveal>
        </div>
      </section>

      <section aria-label="Start using Airvana" className="mx-auto max-w-6xl px-4 pb-20 sm:px-6">
        <Reveal>
          <div className="relative rounded-3xl border border-emerald-100 bg-white px-5 py-10 text-slate-900 sm:px-10 sm:py-14">
            <div className="relative max-w-2xl">
              <p className="text-xs font-semibold uppercase tracking-[0.16em] text-emerald-700">
                Start with your home
              </p>
              <h2 className="mt-3 text-[clamp(1.75rem,5vw,3rem)] font-semibold tracking-tight">
                Give your family a plan for the air around them.
              </h2>
              <p className="mt-4 text-base leading-relaxed text-slate-600">
                Create your household, add what you already know, and get a
                daily plan that makes sense at home.
              </p>
              <div className="mt-8 flex flex-wrap gap-3">
                <button
                  type="button"
                  onClick={handleDemoLogin}
                  disabled={demoLoading}
                  aria-busy={demoLoading}
                  className="group ripple inline-flex items-center gap-2 rounded-xl bg-emerald-600 px-5 py-2.5 text-sm font-semibold text-white shadow-lg shadow-emerald-600/20 transition hover:bg-emerald-700 disabled:cursor-not-allowed disabled:opacity-60"
                >
                  {demoLoading ? "Opening demo..." : "Test product"}
                  <ArrowRight aria-hidden="true" className="h-4 w-4 transition-transform duration-200 group-hover:translate-x-1" />
                </button>
                <MagneticLink
                  href="/preview"
                  className="inline-flex items-center gap-2 rounded-xl border border-slate-300 bg-white px-5 py-2.5 text-sm font-semibold text-slate-700 transition hover:bg-slate-50"
                >
                  View public preview
                  <ArrowRight aria-hidden="true" className="h-4 w-4" />
                </MagneticLink>
                <Link
                  href="/signup"
                  className="rounded-xl px-5 py-2.5 text-sm font-semibold text-slate-600 transition hover:text-emerald-700"
                >
                  Create your household
                </Link>
              </div>
              {demoError && (
                <p role="alert" className="mt-3 text-sm text-red-700">
                  {demoError}
                </p>
              )}
            </div>
          </div>
        </Reveal>
      </section>

      <footer className="border-t border-slate-200 bg-white/80">
        <div className="mx-auto flex max-w-6xl flex-col gap-6 px-4 py-10 sm:px-6 md:flex-row md:items-center md:justify-between">
          <div>
            <p className="flex items-center gap-2 text-base font-semibold tracking-tight text-slate-900">
              <span className="flex h-8 w-8 items-center justify-center rounded-lg bg-emerald-500 text-white">
                <Wind aria-hidden="true" className="h-4 w-4" />
              </span>
              Airvana
            </p>
            <p className="mt-2 max-w-md text-sm text-slate-500">
              Daily air-quality guidance built around the home you actually
              live in.
            </p>
          </div>
          <nav aria-label="Footer" className="flex flex-wrap gap-x-5 gap-y-2 text-sm text-slate-600">
            <Link href="/preview" className="hover:text-emerald-700">Public preview</Link>
            <Link href="/signup" className="hover:text-emerald-700">Get started</Link>
            <Link href="/login" className="hover:text-emerald-700">Sign in</Link>
          </nav>
          <p className="text-xs text-slate-400">© 2026 Airvana</p>
        </div>
      </footer>
    </div>
  );
}
