"use client";

import { useCallback, useEffect, useState } from "react";
import { AlertCircle, CheckCircle2, Info, Shield, Wind } from "lucide-react";
import { ProtectedRoute } from "@/components/auth/ProtectedRoute";
import { airvanaService } from "@/services/airvanaService";
import type { MaskAdvice } from "@/types/airvana";

const STAGES = ["Activity", "Recommendation", "Fit & limits"] as const;

function MasksContent() {
  const [activity, setActivity] = useState<"commute" | "exercise" | "errands">(
    "commute"
  );
  const [hasFacialHair, setHasFacialHair] = useState(false);
  const [advice, setAdvice] = useState<MaskAdvice | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const loadAdvice = useCallback(async () => {
    setError(null);
    try {
      const res = await airvanaService.getMaskAdvice(activity, hasFacialHair);
      setAdvice(res);
    } catch (err) {
      setError(
        err instanceof Error ? err.message : "Could not load mask guidance."
      );
    } finally {
      setLoading(false);
    }
  }, [activity, hasFacialHair]);

  useEffect(() => {
    void loadAdvice();
  }, [loadAdvice]);

  return (
    <div className="mx-auto max-w-5xl space-y-6 px-4 py-8 sm:px-6">
      <div className="flex flex-wrap items-end justify-between gap-4">
        <div>
          <p className="text-[11px] font-semibold uppercase tracking-[0.16em] text-emerald-700">
            Mask guide
          </p>
          <h1 className="mt-1 text-2xl font-semibold tracking-tight text-slate-900">
            Match the mask to the air outside.
          </h1>
          <p className="mt-1.5 max-w-2xl text-sm leading-relaxed text-slate-600">
            Based on your latest outdoor pollutant reading and what you plan to
            do. No guesswork, no gas protection claims for particulate masks.
          </p>
        </div>
        <div className="flex items-center gap-1.5 rounded-full bg-white p-1 ring-1 ring-slate-200">
          {STAGES.map((stage, index) => (
            <span
              key={stage}
              className={`inline-flex items-center gap-1.5 rounded-full px-3 py-1 text-[11px] font-medium ${
                index === 0
                  ? "bg-emerald-50 text-emerald-700"
                  : "text-slate-500"
              }`}
            >
              <span
                className={`flex h-4 w-4 items-center justify-center rounded-full text-[9px] ${
                  index === 0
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
      </div>

      <section className="rounded-3xl bg-white p-5 ring-1 ring-slate-200 sm:p-6">
        <div className="flex flex-wrap items-center justify-between gap-4">
          <div className="flex flex-wrap items-center gap-2">
            <span className="text-sm font-medium text-slate-700">
              Planned outdoor activity
            </span>
            {(
              [
                ["commute", "Commute"],
                ["errands", "Errands"],
                ["exercise", "Outdoor exercise"],
              ] as const
            ).map(([key, label]) => (
              <button
                key={key}
                type="button"
                onClick={() => setActivity(key)}
                className={`rounded-lg px-3 py-1.5 text-sm font-medium transition ${
                  activity === key
                    ? "bg-emerald-100 text-emerald-800"
                    : "bg-slate-50 text-slate-600 hover:bg-slate-100"
                }`}
              >
                {label}
              </button>
            ))}
          </div>

          <label className="inline-flex items-center gap-2 text-sm text-slate-700">
            <input
              type="checkbox"
              checked={hasFacialHair}
              onChange={(e) => setHasFacialHair(e.target.checked)}
              className="h-4 w-4 rounded border-slate-300 text-emerald-600"
            />
            Facial hair crosses mask seal
          </label>
        </div>
      </section>

      {error && (
        <div className="rounded-xl border border-red-200 bg-red-50 px-4 py-3 text-sm text-red-700">
          {error}
        </div>
      )}

      {loading && (
        <p className="text-sm text-slate-500">Loading mask guidance...</p>
      )}

      {advice && (
        <>
          <section className="overflow-hidden rounded-3xl bg-gradient-to-br from-emerald-50 via-white to-sky-50 ring-1 ring-emerald-100">
            <div className="grid gap-0 lg:grid-cols-12">
              <div className="p-6 sm:p-7 lg:col-span-8">
                <div className="flex items-center gap-2 text-xs font-semibold uppercase tracking-[0.14em] text-emerald-700">
                  <Shield className="h-4 w-4" />
                  Recommendation
                </div>
                <h2 className="mt-3 text-2xl font-semibold tracking-tight text-slate-900">
                  {advice.headline}
                </h2>
                <p className="mt-2 max-w-2xl text-sm leading-relaxed text-slate-700">
                  {advice.summary}
                </p>

                <div className="mt-5 rounded-2xl bg-white p-4 shadow-sm ring-1 ring-emerald-100">
                  <p className="text-xs font-semibold text-slate-900">
                    Recommended options
                  </p>
                  <ul className="mt-2.5 divide-y divide-slate-100">
                    {advice.recommended_options.map((item, idx) => (
                      <li
                        key={idx}
                        className="flex items-start gap-2.5 py-2 text-sm text-slate-700"
                      >
                        <CheckCircle2 className="mt-0.5 h-4 w-4 shrink-0 text-emerald-600" />
                        <span>{item}</span>
                      </li>
                    ))}
                  </ul>
                </div>

                {advice.source && advice.observed_at && (
                  <p className="mt-3 text-xs text-slate-500">
                    Based on {advice.main_pollutant} · Source: {advice.source} ·
                    Observed {new Date(advice.observed_at).toLocaleString()}
                  </p>
                )}
              </div>

              <div className="bg-white/60 p-6 sm:p-7 lg:col-span-4 lg:border-l lg:border-emerald-100">
                <div className="flex items-center gap-2 text-xs font-medium text-slate-500">
                  <Wind className="h-4 w-4" />
                  Outdoor reading
                </div>
                {advice.aqi_value !== null ? (
                  <>
                    <p className="mt-3 text-4xl font-semibold tracking-tight text-slate-900">
                      {advice.aqi_value}
                    </p>
                    <p className="mt-1 text-sm text-slate-600">
                      {advice.category}
                    </p>
                    <span className="mt-4 inline-flex rounded-full bg-white px-3 py-1 text-xs font-medium text-slate-700 ring-1 ring-slate-200">
                      {advice.aqi_standard_label}
                    </span>
                  </>
                ) : (
                  <p className="mt-3 text-sm text-slate-600">
                    No saved outdoor reading yet. Refresh the dashboard to load
                    one.
                  </p>
                )}
              </div>
            </div>
          </section>

          <section className="rounded-3xl bg-white p-6 ring-1 ring-slate-200">
            <h2 className="text-base font-semibold text-slate-900">
              Fit &amp; seal checklist
            </h2>
            <div className="mt-3 divide-y divide-slate-100">
              {advice.fit_and_use_checklist.map((item, idx) => (
                <div
                  key={idx}
                  className="grid gap-1 py-3 sm:grid-cols-12 sm:gap-4"
                >
                  <p className="text-xs font-semibold text-emerald-700 sm:col-span-3">
                    {String(idx + 1).padStart(2, "0")}
                  </p>
                  <div className="sm:col-span-9">
                    <p className="text-sm font-medium text-slate-900">
                      {item.title}
                    </p>
                    <p className="mt-0.5 text-xs leading-relaxed text-slate-600">
                      {item.detail}
                    </p>
                  </div>
                </div>
              ))}
            </div>
          </section>

          <section className="rounded-3xl bg-amber-50/70 p-6 ring-1 ring-amber-100">
            <div className="flex items-center gap-2 text-sm font-semibold text-amber-950">
              <AlertCircle className="h-4 w-4" />
              Important limitations
            </div>
            <ul className="mt-2.5 space-y-1.5 text-sm text-amber-900">
              {advice.limitations_and_safety.map((lim, idx) => (
                <li key={idx}>• {lim}</li>
              ))}
            </ul>
            <div className="mt-4 flex items-start gap-2 border-t border-amber-200 pt-3 text-xs text-amber-900">
              <Info className="mt-0.5 h-4 w-4 shrink-0" />
              <span>{advice.medical_disclaimer}</span>
            </div>
          </section>
        </>
      )}
    </div>
  );
}

export default function MasksPage() {
  return (
    <ProtectedRoute>
      <MasksContent />
    </ProtectedRoute>
  );
}
