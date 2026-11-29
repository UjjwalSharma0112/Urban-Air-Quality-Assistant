"use client";

import Link from "next/link";
import {
  AlertCircle,
  CalendarDays,
  CheckCircle2,
  RefreshCw,
  Sparkles,
} from "lucide-react";
import type {
  DailyPlan,
  DailyPlanCategory,
  DailyPlanPriority,
  DailyPlanSource,
} from "@/types/airvana";

interface DailyPlanCardProps {
  plan: DailyPlan | null;
  configured: boolean;
  loading?: boolean;
  generating?: boolean;
  error?: string | null;
  compact?: boolean;
  onGenerate: () => void;
}

const CATEGORY_LABELS: Record<DailyPlanCategory, string> = {
  air_quality: "Air quality",
  outdoor_activity: "Outdoor activity",
  mask_guidance: "Mask guidance",
  ventilation: "Ventilation",
  maintenance: "Maintenance",
  household_routine: "Household routine",
};

const SOURCE_LABELS: Record<DailyPlanSource, string> = {
  live_aqi: "live AQI",
  saved_profile: "saved profile",
  maintenance_calendar: "maintenance calendar",
  user_observation: "your observation",
  estimate: "general estimate",
};

function priorityClasses(priority: DailyPlanPriority): string {
  if (priority === "high") {
    return "bg-red-50 text-red-700 ring-red-200";
  }
  if (priority === "normal") {
    return "bg-emerald-50 text-emerald-700 ring-emerald-200";
  }
  return "bg-slate-50 text-slate-600 ring-slate-200";
}

function formatPlanDate(value: string): string {
  const date = new Date(`${value}T00:00:00`);
  if (Number.isNaN(date.getTime())) return value;
  return date.toLocaleDateString([], {
    weekday: "short",
    month: "short",
    day: "numeric",
  });
}

function formatGeneratedAt(value: string): string {
  const date = new Date(value);
  if (Number.isNaN(date.getTime())) return value;
  return date.toLocaleString([], {
    hour: "numeric",
    minute: "2-digit",
    month: "short",
    day: "numeric",
  });
}

export function DailyPlanCard({
  plan,
  configured,
  loading = false,
  generating = false,
  error,
  compact = false,
  onGenerate,
}: DailyPlanCardProps) {
  const recommendations = compact
    ? plan?.recommendations.slice(0, 3) ?? []
    : plan?.recommendations ?? [];

  return (
    <section className="overflow-hidden rounded-3xl bg-gradient-to-br from-emerald-50 via-white to-teal-50 ring-1 ring-emerald-100">
      <div className="flex flex-wrap items-center justify-between gap-4 border-b border-emerald-100 bg-white/70 p-5 sm:p-6">
        <div className="flex items-start gap-3">
          <span className="flex h-10 w-10 shrink-0 items-center justify-center rounded-xl bg-emerald-600 text-white">
            <CalendarDays className="h-5 w-5" />
          </span>
          <div>
            <p className="text-[11px] font-semibold uppercase tracking-[0.16em] text-emerald-700">
              Personalized daily plan
            </p>
            <h2 className="mt-1 text-xl font-semibold tracking-tight text-slate-900">
              {plan ? `Plan for ${formatPlanDate(plan.plan_date)}` : "Plan your day"}
            </h2>
            <p className="mt-1 text-xs text-slate-600">
              Core actions from your saved AQI, home details, and maintenance.
            </p>
          </div>
        </div>
        <button
          type="button"
          onClick={onGenerate}
          disabled={!configured || generating}
          className="inline-flex items-center gap-1.5 rounded-xl bg-emerald-600 px-3.5 py-2 text-sm font-semibold text-white transition hover:bg-emerald-700 disabled:cursor-not-allowed disabled:opacity-60"
        >
          <RefreshCw
            className={`h-4 w-4 ${generating ? "animate-spin" : ""}`}
          />
          {generating
            ? "Generating..."
            : plan
              ? "Generate again"
              : "Generate Plan"}
        </button>
      </div>

      <div className="p-5 sm:p-6">
        {error && (
          <div className="mb-4 flex items-start gap-2 rounded-xl border border-red-200 bg-red-50 px-3.5 py-2.5 text-sm text-red-700">
            <AlertCircle className="mt-0.5 h-4 w-4 shrink-0" />
            <span>{error}</span>
          </div>
        )}

        {!configured ? (
          <div className="rounded-2xl bg-white p-5 shadow-sm ring-1 ring-emerald-100">
            <p className="text-sm font-medium text-slate-900">
              Finish My Home setup first.
            </p>
            <p className="mt-1 text-sm leading-relaxed text-slate-600">
              Your city, family, rooms, and appliances make the plan specific to
              your household.
            </p>
            <Link
              href="/household"
              className="mt-3 inline-flex items-center gap-1 text-sm font-semibold text-emerald-700 hover:underline"
            >
              Set up My Home
              <ArrowRightIcon />
            </Link>
          </div>
        ) : loading ? (
          <div
            role="status"
            aria-live="polite"
            className="rounded-2xl bg-white p-5 text-sm text-slate-600 shadow-sm ring-1 ring-emerald-100"
          >
            Loading today&apos;s plan...
          </div>
        ) : !plan ? (
          <div className="rounded-2xl bg-white p-5 shadow-sm ring-1 ring-emerald-100">
            <div className="flex items-start gap-2.5">
              <Sparkles className="mt-0.5 h-4 w-4 shrink-0 text-emerald-600" />
              <div>
                <p className="text-sm font-medium text-slate-900">
                  No plan saved for today yet.
                </p>
                <p className="mt-1 text-sm leading-relaxed text-slate-600">
                  Generate a short list of practical actions based on the latest
                  saved information.
                </p>
              </div>
            </div>
          </div>
        ) : (
          <>
            <div className="rounded-2xl bg-white p-5 shadow-sm ring-1 ring-emerald-100">
              <div className="flex flex-wrap items-center justify-between gap-2">
                <p className="text-xs font-semibold uppercase tracking-wide text-emerald-700">
                  Today&apos;s focus
                </p>
                <span className="rounded-full bg-slate-50 px-2.5 py-1 text-[11px] font-medium text-slate-600 ring-1 ring-slate-200">
                  {plan.provider === "gemini" ? "Smart plan" : "Standard plan"}
                </span>
              </div>
              <p className="mt-2 text-sm leading-relaxed text-slate-800">
                {plan.summary}
              </p>
              {(plan.stale_notice || plan.notice) && (
                <div className="mt-3 space-y-1.5">
                  {plan.stale_notice && (
                    <p className="text-xs text-amber-700">{plan.stale_notice}</p>
                  )}
                  {plan.notice && (
                    <p className="text-xs text-slate-500">{plan.notice}</p>
                  )}
                </div>
              )}
            </div>

            {recommendations.length > 0 && (
              <div className="mt-4 grid gap-3 lg:grid-cols-2">
                {recommendations.map((item, index) => (
                  <article
                    key={`${item.category}-${index}`}
                    className="rounded-2xl bg-white p-4 shadow-sm ring-1 ring-slate-100"
                  >
                    <div className="flex flex-wrap items-center gap-2">
                      <span
                        className={`rounded-full px-2 py-0.5 text-[10px] font-semibold uppercase tracking-wide ring-1 ${priorityClasses(
                          item.priority
                        )}`}
                      >
                        {item.priority}
                      </span>
                      <span className="text-[11px] font-medium text-emerald-700">
                        {CATEGORY_LABELS[item.category]}
                      </span>
                    </div>
                    <p className="mt-2.5 flex items-start gap-2 text-sm font-medium leading-relaxed text-slate-900">
                      <CheckCircle2 className="mt-0.5 h-4 w-4 shrink-0 text-emerald-600" />
                      <span>{item.action}</span>
                    </p>
                    <p className="mt-2 pl-6 text-xs leading-relaxed text-slate-600">
                      {item.reason}
                    </p>
                    <p className="mt-2 pl-6 text-[11px] text-slate-400">
                      Basis: {SOURCE_LABELS[item.source]}
                    </p>
                  </article>
                ))}
              </div>
            )}

            <div className="mt-4 flex flex-wrap items-center justify-between gap-3 text-xs text-slate-500">
              <span>
                Generated {formatGeneratedAt(plan.updated_at)} ·{" "}
                {plan.recommendations.length} actions
              </span>
              {compact && (
                <Link
                  href="/plan"
                  className="inline-flex items-center gap-1 font-semibold text-emerald-700 hover:underline"
                >
                  Open full plan
                  <ArrowRightIcon />
                </Link>
              )}
            </div>
          </>
        )}
      </div>
    </section>
  );
}

function ArrowRightIcon() {
  return (
    <svg
      viewBox="0 0 16 16"
      fill="none"
      aria-hidden="true"
      className="h-3.5 w-3.5"
    >
      <path
        d="M3 8h9m-3.5-3.5L12 8l-3.5 3.5"
        stroke="currentColor"
        strokeWidth="1.5"
        strokeLinecap="round"
        strokeLinejoin="round"
      />
    </svg>
  );
}
