"use client";

import { useCallback, useEffect, useState } from "react";
import Link from "next/link";
import {
  AlertTriangle,
  ArrowRight,
  CheckCircle2,
  CloudRain,
  Droplets,
  Home,
  RefreshCw,
  Shield,
  Thermometer,
  Wind,
  Wrench,
} from "lucide-react";
import { ProtectedRoute } from "@/components/auth/ProtectedRoute";
import { DailyPlanCard } from "@/components/plans/DailyPlanCard";
import { useAuth } from "@/context/AuthContext";
import { authController } from "@/controllers/authController";
import { airvanaService } from "@/services/airvanaService";
import type { ProtectedOverview } from "@/types/auth";
import type {
  AqiOverview,
  AqiStandard,
  DailyPlan,
  DailyPlanToday,
  MaintenanceTask,
  MaskAdvice,
} from "@/types/airvana";

function aqiBadgeClasses(value: number): string {
  if (value <= 50) return "bg-emerald-50 text-emerald-700 ring-emerald-200";
  if (value <= 100) return "bg-lime-50 text-lime-700 ring-lime-200";
  if (value <= 200) return "bg-amber-50 text-amber-800 ring-amber-200";
  if (value <= 300) return "bg-orange-50 text-orange-800 ring-orange-200";
  return "bg-red-50 text-red-700 ring-red-200";
}

function formatHour(isoTime: string): string {
  const date = new Date(isoTime);
  if (Number.isNaN(date.getTime())) return isoTime;
  return date.toLocaleTimeString([], { hour: "numeric", minute: "2-digit" });
}

function maskQuickLabel(advice: MaskAdvice | null): string {
  if (!advice || advice.aqi_value === null) return "Quick mask check";
  if (advice.primary_concern_type === "gas_or_vapour") {
    return "Gas/vapour — don't rely on N95 alone";
  }
  if (advice.aqi_value <= 50) return "Mask usually not needed";
  return "Wear a well-fitted N95/FFP2";
}

function maskQuickClasses(advice: MaskAdvice | null): string {
  if (!advice || advice.aqi_value === null) {
    return "bg-slate-50 ring-slate-200";
  }
  if (advice.primary_concern_type === "gas_or_vapour") {
    return "bg-amber-50 ring-amber-200";
  }
  if (advice.aqi_value <= 50) {
    return "bg-emerald-50 ring-emerald-100";
  }
  return "bg-orange-50 ring-orange-100";
}

function maskQuickRecommendation(advice: MaskAdvice | null): string {
  if (!advice) return "Open the mask guide for full guidance.";
  return (
    advice.recommended_options.find((option) => /N95|FFP2/i.test(option)) ??
    advice.recommended_options[0] ??
    advice.summary
  );
}

function DashboardContent() {
  const { user } = useAuth();
  const [overview, setOverview] = useState<ProtectedOverview | null>(null);
  const [aqiOverview, setAqiOverview] = useState<AqiOverview | null>(null);
  const [maskAdvice, setMaskAdvice] = useState<MaskAdvice | null>(null);
  const [dueTasks, setDueTasks] = useState<MaintenanceTask[]>([]);
  const [planResult, setPlanResult] = useState<DailyPlanToday | null>(null);
  const [dailyPlan, setDailyPlan] = useState<DailyPlan | null>(null);
  const [refreshingAqi, setRefreshingAqi] = useState(false);
  const [loading, setLoading] = useState(true);
  const [planLoading, setPlanLoading] = useState(true);
  const [planGenerating, setPlanGenerating] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [planError, setPlanError] = useState<string | null>(null);

  const loadMaskAdvice = useCallback(async () => {
    try {
      const advice = await airvanaService.getMaskAdvice("commute", false);
      setMaskAdvice(advice);
    } catch {
      setMaskAdvice(null);
    }
  }, []);

  const loadPlan = useCallback(async () => {
    setPlanLoading(true);
    setPlanError(null);
    try {
      const result = await airvanaService.getTodayPlan();
      setPlanResult(result);
      setDailyPlan(result.plan);
    } catch (err) {
      setPlanError(
        err instanceof Error ? err.message : "Could not load your daily plan."
      );
    } finally {
      setPlanLoading(false);
    }
  }, []);

  const loadDashboard = useCallback(async () => {
    setError(null);
    try {
      const [ov, aqi, maint] = await Promise.all([
        authController.fetchDashboardOverview(),
        airvanaService.getLatestAqi(),
        airvanaService.listMaintenanceTasks(),
      ]);
      setOverview(ov);
      setAqiOverview(aqi);
      setDueTasks(
        maint.tasks.filter((t) => t.status === "overdue" || t.status === "due")
      );
      void loadMaskAdvice();

      if (aqi.configured && !aqi.snapshot) {
        setRefreshingAqi(true);
        try {
          const fresh = await airvanaService.refreshAqi(false);
          setAqiOverview(fresh);
          void loadMaskAdvice();
        } catch {
          // Handled cleanly via AQI card state
        } finally {
          setRefreshingAqi(false);
        }
      }
    } catch (err) {
      setError(
        err instanceof Error
          ? err.message
          : "Unable to load your home overview. Please try again."
      );
    } finally {
      setLoading(false);
    }
  }, [loadMaskAdvice]);

  useEffect(() => {
    void loadDashboard();
    void loadPlan();
  }, [loadDashboard, loadPlan]);

  const handleRefreshAqi = async () => {
    setRefreshingAqi(true);
    setError(null);
    try {
      const fresh = await airvanaService.refreshAqi(true);
      setAqiOverview(fresh);
      void loadMaskAdvice();
    } catch (err) {
      setError(
        err instanceof Error
          ? err.message
          : "Could not refresh outdoor air quality right now."
      );
    } finally {
      setRefreshingAqi(false);
    }
  };

  const handleStandardChange = async (standard: AqiStandard) => {
    setRefreshingAqi(true);
    try {
      const updated = await airvanaService.switchAqiStandard(standard);
      setAqiOverview(updated);
      void loadMaskAdvice();
    } catch (err) {
      setError(
        err instanceof Error ? err.message : "Could not update air-quality scale."
      );
    } finally {
      setRefreshingAqi(false);
    }
  };

  const handleCompleteTask = async (taskId: string) => {
    try {
      await airvanaService.completeMaintenanceTask(taskId);
      const maint = await airvanaService.listMaintenanceTasks();
      setDueTasks(
        maint.tasks.filter((t) => t.status === "overdue" || t.status === "due")
      );
      const ov = await authController.fetchDashboardOverview();
      setOverview(ov);
    } catch (err) {
      setError(
        err instanceof Error ? err.message : "Could not mark task complete."
      );
    }
  };

  const handleGeneratePlan = async () => {
    setPlanGenerating(true);
    setPlanError(null);
    try {
      const generated = await airvanaService.generateDailyPlan();
      setDailyPlan(generated);
      setPlanResult((current) =>
        current ? { ...current, configured: true, plan: generated } : current
      );
    } catch (err) {
      setPlanError(
        err instanceof Error ? err.message : "Could not generate your plan."
      );
    } finally {
      setPlanGenerating(false);
    }
  };

  const snapshot = aqiOverview?.snapshot ?? null;

  return (
    <div className="mx-auto max-w-6xl space-y-5 px-3 py-6 sm:space-y-6 sm:px-6 sm:py-8">
      <div className="overflow-hidden rounded-3xl bg-gradient-to-br from-emerald-50 via-white to-sky-50 p-6 ring-1 ring-emerald-100 sm:p-7">
        <div className="flex flex-wrap items-start justify-between gap-5">
          <div className="max-w-xl">
            <div className="inline-flex items-center gap-1.5 rounded-full bg-white px-2.5 py-1 text-xs font-medium text-emerald-700 ring-1 ring-emerald-100">
              <Home className="h-3.5 w-3.5" />
              My Household
            </div>
            <h1 className="mt-3 text-2xl font-semibold tracking-tight text-slate-900 sm:text-3xl">
              Hello, {user?.full_name || user?.email}
            </h1>
            <p className="mt-1.5 text-sm leading-relaxed text-slate-600">
              {aqiOverview?.configured && aqiOverview.location
                ? `Monitoring outdoor conditions for ${aqiOverview.location}`
                : "Set up your city and home details to unlock outdoor air tracking and maintenance reminders."}
            </p>
          </div>
          <div className="flex flex-wrap items-center gap-2">
            <Link
              href="/household"
              className="inline-flex items-center gap-1.5 rounded-xl border border-slate-200 bg-white px-3.5 py-2 text-sm font-medium text-slate-700 transition hover:bg-slate-50"
            >
              <Home className="h-4 w-4" />
              {aqiOverview?.configured ? "Edit My Home" : "Set up My Home"}
            </Link>
            <Link
              href="/masks"
              className="inline-flex items-center gap-1.5 rounded-xl bg-emerald-600 px-3.5 py-2 text-sm font-semibold text-white transition hover:bg-emerald-700"
            >
              <Shield className="h-4 w-4" />
              Mask Guide
            </Link>
          </div>
        </div>

        {maskAdvice && (
          <div
            className={`mt-5 flex flex-col gap-3 rounded-2xl p-4 sm:flex-row sm:items-center sm:justify-between ${maskQuickClasses(maskAdvice)}`}
          >
            <div className="flex items-start gap-2.5">
              <Shield className="mt-0.5 h-4 w-4 shrink-0 text-slate-700" />
              <div className="min-w-0">
                <p className="text-sm font-semibold text-slate-900">
                  {maskQuickLabel(maskAdvice)}
                </p>
                <p className="mt-0.5 break-words text-xs text-slate-600">
                  {maskQuickRecommendation(maskAdvice)}
                </p>
                {maskAdvice.aqi_value !== null && (
                  <p className="mt-1 text-[11px] text-slate-500">
                    Based on AQI {maskAdvice.aqi_value} · {maskAdvice.category}{" "}
                    · {maskAdvice.aqi_standard_label}
                  </p>
                )}
              </div>
            </div>
            <Link
              href="/masks"
              className="inline-flex w-full items-center justify-center gap-1 rounded-lg border border-slate-200 bg-white px-3 py-1.5 text-xs font-semibold text-slate-700 transition hover:bg-slate-50 sm:w-auto"
            >
              Full mask guide
              <ArrowRight className="h-3.5 w-3.5" />
            </Link>
          </div>
        )}
      </div>

      {overview && (
        <div className="rounded-3xl bg-white p-6 ring-1 ring-slate-200">
          <h2 className="text-sm font-semibold text-slate-900">
            Airvana features
          </h2>
          <div className="mt-3 divide-y divide-slate-100">
            {overview.modules.map((mod) => (
              <div
                key={mod.key}
                className="grid gap-1 py-2.5 sm:grid-cols-12 sm:items-center sm:gap-4"
              >
                <p className="text-sm font-medium text-slate-900 sm:col-span-5">
                  {mod.label}
                </p>
                <p className="text-xs font-medium text-emerald-700 sm:col-span-5">
                  {mod.status === "active"
                    ? "Available"
                    : mod.status === "ready_next"
                    ? "Set up now"
                    : "Coming soon"}
                </p>
                <div className="flex justify-end sm:col-span-2">
                  <CheckCircle2
                    className={`h-4 w-4 shrink-0 ${
                      mod.status === "planned"
                        ? "text-slate-300"
                        : "text-emerald-600"
                    }`}
                  />
                </div>
              </div>
            ))}
          </div>
        </div>
      )}

      {error && (
        <div className="rounded-xl border border-red-200 bg-red-50 px-4 py-3 text-sm text-red-700">
          {error}
        </div>
      )}

      {!loading && aqiOverview && !aqiOverview.configured && (
        <div className="grid gap-4 rounded-3xl bg-white p-6 ring-1 ring-emerald-100 sm:p-7 lg:grid-cols-12">
          <div className="lg:col-span-7">
            <p className="text-[11px] font-semibold uppercase tracking-[0.16em] text-emerald-700">
              Home setup
            </p>
            <h2 className="mt-1 text-xl font-semibold tracking-tight text-slate-900">
              Finish setting up your home
            </h2>
            <p className="mt-1.5 max-w-xl text-sm leading-relaxed text-slate-600">
              Add your city, household members, rooms, and appliances once so
              Airvana can track local outdoor air quality and appliance
              maintenance for you.
            </p>
            <Link
              href="/household"
              className="mt-4 inline-flex items-center gap-2 rounded-xl bg-emerald-600 px-4 py-2 text-sm font-semibold text-white transition hover:bg-emerald-700"
            >
              Start Home Setup
              <ArrowRight className="h-4 w-4" />
            </Link>
          </div>
          <div className="divide-y divide-slate-100 rounded-2xl bg-slate-50/70 px-4 lg:col-span-5">
            <div className="flex items-center gap-3 py-2.5 text-sm text-slate-700">
              <span className="text-xs font-semibold text-emerald-700">01</span>
              Location
            </div>
            <div className="flex items-center gap-3 py-2.5 text-sm text-slate-700">
              <span className="text-xs font-semibold text-emerald-700">02</span>
              Family
            </div>
            <div className="flex items-center gap-3 py-2.5 text-sm text-slate-700">
              <span className="text-xs font-semibold text-emerald-700">03</span>
              Rooms
            </div>
            <div className="flex items-center gap-3 py-2.5 text-sm text-slate-700">
              <span className="text-xs font-semibold text-emerald-700">04</span>
              Appliances
            </div>
          </div>
        </div>
      )}

      {aqiOverview?.configured && (
        <div className="rounded-3xl bg-white p-6 ring-1 ring-slate-200">
          <div className="flex flex-wrap items-center justify-between gap-3">
            <div>
              <h2 className="text-lg font-semibold text-slate-900">
                Outdoor Air Quality &amp; Weather
              </h2>
              <p className="text-xs text-slate-500">
                Outdoor conditions only — indoor air quality requires an indoor
                sensor.
              </p>
            </div>
            <div className="flex flex-wrap items-center gap-2">
              <select
                aria-label="Air quality scale"
                value={aqiOverview.aqi_standard}
                onChange={(e) =>
                  handleStandardChange(e.target.value as AqiStandard)
                }
                className="rounded-lg border border-slate-300 bg-white px-3 py-1.5 text-sm text-slate-700"
              >
                <option value="indian_cpcb">Indian AQI (CPCB)</option>
                <option value="us_epa">US AQI (EPA)</option>
              </select>
              <button
                type="button"
                onClick={handleRefreshAqi}
                disabled={refreshingAqi}
                className="inline-flex items-center gap-1.5 rounded-lg border border-slate-300 bg-white px-3 py-1.5 text-sm font-medium text-slate-700 hover:bg-slate-50 disabled:opacity-60"
              >
                <RefreshCw
                  className={`h-4 w-4 ${refreshingAqi ? "animate-spin" : ""}`}
                />
                {refreshingAqi ? "Refreshing..." : "Refresh"}
              </button>
            </div>
          </div>

          {aqiOverview.stale_notice && (
            <div className="mt-4 rounded-lg border border-amber-200 bg-amber-50 px-3.5 py-2 text-sm text-amber-800">
              {aqiOverview.stale_notice}
            </div>
          )}

          {snapshot ? (
            <div className="mt-5 grid gap-4 lg:grid-cols-12">
              <div className="rounded-2xl bg-slate-50 p-5 ring-1 ring-slate-100 lg:col-span-5">
                <div className="flex items-baseline justify-between">
                  <span className="text-xs font-semibold uppercase tracking-wide text-slate-500">
                    {aqiOverview.aqi_standard_label}
                  </span>
                  <span
                    className={`rounded-full px-2.5 py-0.5 text-xs font-semibold ring-1 ${aqiBadgeClasses(
                      snapshot.aqi_value
                    )}`}
                  >
                    {snapshot.category}
                  </span>
                </div>
                <div className="mt-3 flex items-baseline gap-3">
                  <span className="text-5xl font-semibold tracking-tight text-slate-900">
                    {snapshot.aqi_value}
                  </span>
                  <span className="text-sm text-slate-600">
                    Main pollutant: <strong>{snapshot.main_pollutant}</strong>
                  </span>
                </div>
                {aqiOverview.explanation && (
                  <p className="mt-3 text-sm leading-relaxed text-slate-700">
                    {aqiOverview.explanation}
                  </p>
                )}
                <p className="mt-4 border-t border-slate-200 pt-3 text-xs text-slate-500">
                  Source: {snapshot.source} · Updated{" "}
                  {new Date(snapshot.observed_at).toLocaleString()}
                </p>
              </div>

              <div className="rounded-2xl bg-white p-5 ring-1 ring-slate-100 lg:col-span-4">
                <h3 className="text-sm font-semibold text-slate-900">
                  Pollutants &amp; weather
                </h3>
                <div className="mt-2 divide-y divide-slate-100 text-sm">
                  {[
                    ["PM2.5", snapshot.pollutants_json["PM2.5"] ?? "—", "µg/m³"],
                    ["PM10", snapshot.pollutants_json["PM10"] ?? "—", "µg/m³"],
                    ["NO₂", snapshot.pollutants_json["NO2"] ?? "—", "µg/m³"],
                    ["Ozone", snapshot.pollutants_json["O3"] ?? "—", "µg/m³"],
                  ].map(([label, value, unit]) => (
                    <div
                      key={label}
                      className="flex items-baseline justify-between gap-3 py-2"
                    >
                      <span className="text-slate-500">{label}</span>
                      <span className="font-medium text-slate-900">
                        {value} {unit}
                      </span>
                    </div>
                  ))}
                </div>
                <div className="mt-3 flex flex-wrap gap-x-4 gap-y-2 border-t border-slate-100 pt-3 text-xs text-slate-600">
                  <span className="inline-flex items-center gap-1">
                    <Thermometer className="h-3.5 w-3.5" />
                    {snapshot.weather_json.temperature_c ?? "—"}°C
                  </span>
                  <span className="inline-flex items-center gap-1">
                    <Droplets className="h-3.5 w-3.5" />
                    {snapshot.weather_json.humidity_pct ?? "—"}% humidity
                  </span>
                  <span className="inline-flex items-center gap-1">
                    <Wind className="h-3.5 w-3.5" />
                    {snapshot.weather_json.wind_kmh ?? "—"} km/h
                  </span>
                  <span className="inline-flex items-center gap-1">
                    <CloudRain className="h-3.5 w-3.5" />
                    {snapshot.weather_json.precipitation_mm ?? 0} mm
                  </span>
                </div>
              </div>

              <div className="rounded-2xl bg-white p-5 ring-1 ring-slate-100 lg:col-span-3">
                <h3 className="text-sm font-semibold text-slate-900">
                  Cleaner outdoor windows
                </h3>
                {aqiOverview.best_outdoor_windows.length > 0 ? (
                  <div className="mt-2 divide-y divide-slate-100">
                    {aqiOverview.best_outdoor_windows.map((w, idx) => (
                      <div key={idx} className="py-2.5">
                        <div className="flex items-center justify-between gap-2 text-sm font-medium text-slate-900">
                          <span>
                            {formatHour(w.start_time)} – {formatHour(w.end_time)}
                          </span>
                          <span className="text-emerald-700">
                            ~{w.estimated_aqi}
                          </span>
                        </div>
                        <p className="mt-0.5 text-xs text-slate-500">
                          Expected: {w.category}
                        </p>
                      </div>
                    ))}
                  </div>
                ) : (
                  <p className="mt-3 text-sm text-slate-500">
                    Click Refresh to load hourly forecast windows for your city.
                  </p>
                )}
              </div>
            </div>
          ) : (
            <p className="mt-4 text-sm text-slate-500">
              No reading saved yet. Click Refresh to fetch current outdoor air
              quality and weather for {aqiOverview.location}.
            </p>
          )}
        </div>
      )}

      <div className="rounded-3xl bg-white p-6 ring-1 ring-slate-200">
        <div className="flex flex-wrap items-center justify-between gap-3">
          <div className="flex items-center gap-2">
            <Wrench className="h-5 w-5 text-emerald-600" />
            <h2 className="text-lg font-semibold text-slate-900">
              Maintenance reminders
            </h2>
          </div>
          <Link
            href="/maintenance"
            className="inline-flex items-center gap-1 text-sm font-medium text-emerald-700 hover:underline"
          >
            Manage all tasks
            <ArrowRight className="h-4 w-4" />
          </Link>
        </div>

        {dueTasks.length === 0 ? (
          <div className="mt-4 flex items-center gap-2 text-sm text-slate-600">
            <CheckCircle2 className="h-4 w-4 text-emerald-600" />
            No overdue or due tasks right now.
          </div>
        ) : (
          <div className="mt-4 divide-y divide-slate-100 rounded-2xl bg-slate-50/70 px-4">
            {dueTasks.slice(0, 5).map((task) => (
              <div
                key={task.id}
                className="flex flex-wrap items-center justify-between gap-3 py-3"
              >
                <div className="flex items-center gap-3">
                  <AlertTriangle
                    className={`h-4 w-4 shrink-0 ${
                      task.status === "overdue"
                        ? "text-red-600"
                        : "text-amber-600"
                    }`}
                  />
                  <div>
                    <p className="text-sm font-medium text-slate-900">
                      {task.title}
                    </p>
                    <p className="text-xs text-slate-500">
                      {task.status === "overdue" ? "Overdue" : "Due today"} ·
                      Due {new Date(task.next_due_at).toLocaleDateString()}
                    </p>
                  </div>
                </div>
                <button
                  type="button"
                  onClick={() => handleCompleteTask(task.id)}
                  className="rounded-lg bg-emerald-600 px-3 py-1.5 text-xs font-semibold text-white transition hover:bg-emerald-700"
                >
                  Mark done
                </button>
              </div>
            ))}
          </div>
        )}
      </div>

      <DailyPlanCard
        plan={dailyPlan}
        configured={planResult?.configured ?? Boolean(aqiOverview?.configured)}
        loading={planLoading}
        generating={planGenerating}
        error={planError}
        compact
        onGenerate={handleGeneratePlan}
      />
    </div>
  );
}

export default function DashboardPage() {
  return (
    <ProtectedRoute>
      <DashboardContent />
    </ProtectedRoute>
  );
}
