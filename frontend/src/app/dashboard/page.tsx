"use client";

import { useEffect, useState } from "react";
import { CheckCircle2, Home, Sparkles } from "lucide-react";
import { ProtectedRoute } from "@/components/auth/ProtectedRoute";
import { authController } from "@/controllers/authController";
import { useAuth } from "@/context/AuthContext";
import type { ProtectedOverview } from "@/types/auth";

function formatFeatureStatus(status: string): string {
  if (status === "ready_next") return "Up next";
  if (status === "planned") return "Coming soon";
  return status.replace(/_/g, " ");
}

function DashboardContent() {
  const { user, accessToken } = useAuth();
  const [overview, setOverview] = useState<ProtectedOverview | null>(null);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    if (!accessToken) return;
    let cancelled = false;

    authController
      .fetchDashboardOverview(accessToken)
      .then((data) => {
        if (!cancelled) setOverview(data);
      })
      .catch((err) => {
        if (!cancelled) {
          setError(
            err instanceof Error
              ? err.message
              : "Unable to load your home overview. Please try again."
          );
        }
      });

    return () => {
      cancelled = true;
    };
  }, [accessToken]);

  return (
    <div className="mx-auto max-w-5xl px-4 py-10 sm:px-6">
      <div className="rounded-2xl border border-slate-200 bg-white p-6 shadow-sm">
        <div className="flex flex-wrap items-center justify-between gap-4">
          <div>
            <div className="inline-flex items-center gap-1.5 rounded-full bg-emerald-50 px-2.5 py-1 text-xs font-medium text-emerald-700">
              <Home className="h-3.5 w-3.5" />
              My Household
            </div>
            <h1 className="mt-2 text-2xl font-bold text-slate-900">
              Hello, {user?.full_name || user?.email}
            </h1>
            <p className="mt-1 text-sm text-slate-600">
              Signed in as{" "}
              <span className="font-medium text-slate-800">{user?.email}</span>
            </p>
          </div>
          {user?.avatar_url && (
            // eslint-disable-next-line @next/next/no-img-element
            <img
              src={user.avatar_url}
              alt={user.full_name || "Profile avatar"}
              className="h-12 w-12 rounded-full border border-slate-200 object-cover"
            />
          )}
        </div>
      </div>

      <div className="mt-6 rounded-2xl border border-slate-200 bg-white p-6 shadow-sm">
        <div className="flex items-center gap-2 text-sm font-semibold text-slate-900">
          <Sparkles className="h-4 w-4 text-emerald-600" />
          Air-Quality Tools &amp; Upcoming Features
        </div>

        {error && (
          <div className="mt-4 rounded-lg border border-red-200 bg-red-50 px-3.5 py-2.5 text-sm text-red-700">
            {error}
          </div>
        )}

        {!overview && !error && (
          <p className="mt-4 text-sm text-slate-500">
            Loading your household overview...
          </p>
        )}

        {overview && (
          <div className="mt-4 grid gap-3 sm:grid-cols-2 lg:grid-cols-3">
            {overview.modules.map((mod) => (
              <div
                key={mod.key}
                className="flex items-start justify-between rounded-xl border border-slate-200 bg-slate-50 p-4"
              >
                <div>
                  <p className="text-sm font-medium text-slate-900">
                    {mod.label}
                  </p>
                  <p className="mt-1 text-xs font-medium text-emerald-700">
                    {formatFeatureStatus(mod.status)}
                  </p>
                </div>
                <CheckCircle2 className="h-4 w-4 shrink-0 text-emerald-600" />
              </div>
            ))}
          </div>
        )}
      </div>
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
