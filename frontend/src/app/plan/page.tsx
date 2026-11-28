"use client";

import { useCallback, useEffect, useState } from "react";
import Link from "next/link";
import { ArrowRight, CalendarDays, RefreshCw } from "lucide-react";
import { ProtectedRoute } from "@/components/auth/ProtectedRoute";
import { DailyPlanCard } from "@/components/plans/DailyPlanCard";
import { airvanaService } from "@/services/airvanaService";
import type { DailyPlan, DailyPlanToday } from "@/types/airvana";

const STAGES = ["Saved context", "Generate", "Today's actions"] as const;

function PlanContent() {
  const [result, setResult] = useState<DailyPlanToday | null>(null);
  const [plan, setPlan] = useState<DailyPlan | null>(null);
  const [loading, setLoading] = useState(true);
  const [generating, setGenerating] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const loadPlan = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const data = await airvanaService.getTodayPlan();
      setResult(data);
      setPlan(data.plan);
    } catch (err) {
      setError(
        err instanceof Error ? err.message : "Could not load your daily plan."
      );
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    void loadPlan();
  }, [loadPlan]);

  const handleGenerate = async () => {
    setGenerating(true);
    setError(null);
    try {
      const generated = await airvanaService.generateDailyPlan();
      setPlan(generated);
      setResult((current) =>
        current ? { ...current, configured: true, plan: generated } : current
      );
    } catch (err) {
      setError(
        err instanceof Error ? err.message : "Could not generate your plan."
      );
    } finally {
      setGenerating(false);
    }
  };

  const activeStage = plan ? 2 : 1;

  return (
    <div className="mx-auto max-w-6xl space-y-6 px-3 py-6 sm:px-6 sm:py-8">
      <div className="flex flex-wrap items-end justify-between gap-5">
        <div>
          <p className="text-[11px] font-semibold uppercase tracking-[0.16em] text-emerald-700">
            Daily plan
          </p>
          <h1 className="mt-1 text-2xl font-semibold tracking-tight text-slate-900 sm:text-3xl">
            A short plan for today&apos;s air and home.
          </h1>
          <p className="mt-2 max-w-2xl text-sm leading-relaxed text-slate-600">
            Uses your latest saved outdoor air quality, family routines, rooms,
            appliances, and maintenance dates. Generate again any time to refresh
            it.
          </p>
        </div>
        <div className="flex flex-wrap items-center gap-2">
          <div className="flex items-center gap-1.5 rounded-full bg-white p-1 ring-1 ring-slate-200">
            {STAGES.map((stage, index) => (
              <span
                key={stage}
                className={`inline-flex items-center gap-1.5 rounded-full px-2.5 py-1 text-[11px] font-medium ${
                  index === activeStage
                    ? "bg-emerald-50 text-emerald-700"
                    : "text-slate-500"
                }`}
              >
                <span
                  className={`flex h-4 w-4 items-center justify-center rounded-full text-[9px] ${
                    index === activeStage
                      ? "bg-emerald-600 text-white"
                      : "bg-slate-100 text-slate-500"
                  }`}
                >
                  {index + 1}
                </span>
                {stage}
              </span>
            ))}
          </div>
          <Link
            href="/dashboard"
            className="inline-flex items-center gap-1.5 rounded-xl border border-slate-200 bg-white px-3.5 py-2 text-sm font-medium text-slate-700 transition hover:bg-slate-50"
          >
            <RefreshCw className="h-4 w-4" />
            Refresh AQI
          </Link>
        </div>
      </div>

      <DailyPlanCard
        plan={plan}
        configured={result?.configured ?? false}
        loading={loading}
        generating={generating}
        error={error}
        onGenerate={handleGenerate}
      />

      {!result?.configured && !loading && (
        <div className="rounded-3xl bg-white p-6 ring-1 ring-slate-200">
          <div className="flex flex-wrap items-center justify-between gap-4">
            <div className="flex items-start gap-3">
              <CalendarDays className="mt-0.5 h-5 w-5 text-emerald-600" />
              <div>
                <h2 className="text-lg font-semibold text-slate-900">
                  Your plan needs a little setup
                </h2>
                <p className="mt-1 text-sm leading-relaxed text-slate-600">
                  Add your city and household details once, then come back to
                  generate a personalized plan.
                </p>
              </div>
            </div>
            <Link
              href="/household"
              className="inline-flex items-center gap-1.5 rounded-xl bg-emerald-600 px-3.5 py-2 text-sm font-semibold text-white transition hover:bg-emerald-700"
            >
              Set up My Home
              <ArrowRight className="h-4 w-4" />
            </Link>
          </div>
        </div>
      )}
    </div>
  );
}

export default function PlanPage() {
  return (
    <ProtectedRoute>
      <PlanContent />
    </ProtectedRoute>
  );
}
