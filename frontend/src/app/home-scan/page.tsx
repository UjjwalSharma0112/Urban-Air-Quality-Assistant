"use client";

import { useCallback, useEffect, useState } from "react";
import { Camera, CheckCircle2, ScanLine } from "lucide-react";
import { ProtectedRoute } from "@/components/auth/ProtectedRoute";
import { airvanaService } from "@/services/airvanaService";
import type { HomeScan } from "@/types/airvana";

function HomeScanContent() {
  const [file, setFile] = useState<File | null>(null);
  const [roomHint, setRoomHint] = useState("");
  const [scans, setScans] = useState<HomeScan[]>([]);
  const [loading, setLoading] = useState(true);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const loadScans = useCallback(async () => {
    setError(null);
    try {
      setScans(await airvanaService.listHomeScans());
    } catch (err) {
      setError(
        err instanceof Error
          ? err.message
          : "Could not load saved room scans."
      );
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    void loadScans();
  }, [loadScans]);

  const handleSubmit = async () => {
    if (!file) {
      setError("Choose a room photo first.");
      return;
    }
    setBusy(true);
    setError(null);
    try {
      const scan = await airvanaService.analyzeHomeScan(file, roomHint);
      setScans((current) => [scan, ...current]);
      setFile(null);
      setRoomHint("");
    } catch (err) {
      setError(
        err instanceof Error
          ? err.message
          : "Could not scan this room photo."
      );
    } finally {
      setBusy(false);
    }
  };

  return (
    <div className="mx-auto max-w-5xl space-y-6 px-4 py-8 sm:px-6">
      <div>
        <p className="text-[11px] font-semibold uppercase tracking-[0.16em] text-emerald-700">
          Home air scan
        </p>
        <h1 className="mt-1 text-2xl font-semibold tracking-tight text-slate-900">
          Turn a room photo into a checklist.
        </h1>
        <p className="mt-1.5 max-w-2xl text-sm leading-relaxed text-slate-600">
          Upload a photo to get structured room observations with confidence
          flags. The photo is analyzed and discarded; only the confirmed details
          are saved.
        </p>
      </div>

      {error && (
        <div
          role="alert"
          aria-live="assertive"
          className="rounded-xl border border-red-200 bg-red-50 px-4 py-3 text-sm text-red-700"
        >
          {error}
        </div>
      )}

      <section className="rounded-3xl bg-white p-5 ring-1 ring-slate-200 sm:p-6">
        <div className="grid gap-4 sm:grid-cols-2">
          <div>
            <label
              htmlFor="scan-room-hint"
              className="block text-sm font-medium text-slate-700"
            >
              Room hint (optional)
            </label>
            <input
              id="scan-room-hint"
              type="text"
              value={roomHint}
              onChange={(event) => setRoomHint(event.target.value)}
              placeholder="e.g. Bedroom"
              className="mt-1 w-full rounded-xl border border-slate-300 bg-white px-3 py-2.5 text-sm shadow-sm outline-none transition placeholder:text-slate-400 focus:border-emerald-400 focus:ring-2 focus:ring-emerald-100"
            />
          </div>
          <div>
            <label
              htmlFor="scan-file"
              className="block text-sm font-medium text-slate-700"
            >
              Room photo
            </label>
            <input
              id="scan-file"
              type="file"
              accept="image/*"
              onChange={(event) => setFile(event.target.files?.[0] ?? null)}
              className="mt-1 block w-full text-sm text-slate-600 file:mr-3 file:rounded-lg file:border-0 file:bg-emerald-50 file:px-3 file:py-2 file:text-sm file:font-medium file:text-emerald-700 hover:file:bg-emerald-100"
            />
          </div>
        </div>
        <button
          type="button"
          aria-busy={busy}
          disabled={busy}
          onClick={() => void handleSubmit()}
          className="mt-4 inline-flex items-center gap-2 rounded-xl bg-emerald-600 px-4 py-2.5 text-sm font-semibold text-white shadow-sm transition hover:bg-emerald-700 disabled:cursor-not-allowed disabled:opacity-60"
        >
          <Camera aria-hidden="true" className="h-4 w-4" />
          {busy ? "Scanning..." : "Scan room"}
        </button>
      </section>

      {loading ? (
        <p role="status" aria-live="polite" className="text-sm text-slate-500">
          Loading saved room scans...
        </p>
      ) : scans.length === 0 ? (
        <div className="rounded-3xl bg-white p-6 ring-1 ring-emerald-100">
          <ScanLine aria-hidden="true" className="h-5 w-5 text-emerald-600" />
          <p className="mt-3 text-sm font-semibold text-slate-900">
            No room scans yet.
          </p>
          <p className="mt-1 text-sm text-slate-600">
            Add one photo to start a reviewable list of room details.
          </p>
        </div>
      ) : (
        <div className="space-y-4">
          {scans.map((scan) => (
            <section
              key={scan.id}
              className="rounded-3xl bg-white p-5 ring-1 ring-slate-200 sm:p-6"
            >
              <div className="flex flex-wrap items-center justify-between gap-3">
                <div>
                  <h2 className="text-lg font-semibold text-slate-900">
                    {scan.room_label}
                  </h2>
                  <p className="mt-0.5 text-xs text-slate-500">
                    {scan.source === "gemini"
                      ? "AI-assisted observations"
                      : "Structured observations; confirm details"}
                  </p>
                </div>
                <span className="rounded-full bg-emerald-50 px-2.5 py-1 text-xs font-medium text-emerald-700 ring-1 ring-emerald-100">
                  Photo not retained
                </span>
              </div>
              <ul className="mt-4 grid gap-2 sm:grid-cols-2">
                {scan.observations.map((observation) => {
                  const needsConfirmation = scan.needs_confirmation.includes(
                    observation.label
                  );
                  return (
                    <li
                      key={observation.label}
                      className="rounded-xl border border-slate-200 bg-slate-50 px-3 py-2.5"
                    >
                      <div className="flex items-center justify-between gap-2">
                        <span className="text-xs font-medium text-slate-600">
                          {observation.label}
                        </span>
                        <span className="text-xs text-slate-500">
                          {Math.round(observation.confidence * 100)}%
                        </span>
                      </div>
                      <p className="mt-1 text-sm text-slate-900">
                        {observation.value}
                      </p>
                      {needsConfirmation && (
                        <p className="mt-1 text-xs text-amber-700">
                          Confirm this detail before using it.
                        </p>
                      )}
                    </li>
                  );
                })}
              </ul>
            </section>
          ))}
        </div>
      )}

      <p className="flex items-center gap-2 text-xs text-slate-500">
        <CheckCircle2 aria-hidden="true" className="h-4 w-4 text-emerald-600" />
        Low-confidence observations stay flagged instead of becoming saved facts.
      </p>
    </div>
  );
}

export default function HomeScanPage() {
  return (
    <ProtectedRoute>
      <HomeScanContent />
    </ProtectedRoute>
  );
}
