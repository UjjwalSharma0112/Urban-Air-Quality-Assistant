"use client";

import { useState } from "react";
import { Leaf, Plus, Sparkles } from "lucide-react";
import { airvanaService } from "@/services/airvanaService";
import type { PlantTaskSuggestion } from "@/types/airvana";
import { PlantRecords } from "@/components/plants/PlantRecords";

type IndoorPlantGuideProps = {
  onTaskAdded?: () => void | Promise<void>;
};

export function IndoorPlantGuide({ onTaskAdded }: IndoorPlantGuideProps) {
  const [plantQuestion, setPlantQuestion] = useState("");
  const [askedPlantQuestion, setAskedPlantQuestion] = useState("");
  const [plantAnswer, setPlantAnswer] = useState<string | null>(null);
  const [plantNotice, setPlantNotice] = useState<string | null>(null);
  const [plantError, setPlantError] = useState<string | null>(null);
  const [plantLoading, setPlantLoading] = useState(false);
  const [plantTask, setPlantTask] = useState<PlantTaskSuggestion | null>(null);
  const [plantTaskAdding, setPlantTaskAdding] = useState(false);
  const [plantTaskAdded, setPlantTaskAdded] = useState(false);
  const [plantTaskError, setPlantTaskError] = useState<string | null>(null);

  const handlePlantQuestion = async () => {
    const question = plantQuestion.trim();
    if (question.length < 2 || plantLoading) return;
    setPlantError(null);
    setPlantNotice(null);
    setPlantTask(null);
    setPlantTaskAdded(false);
    setPlantTaskError(null);
    setPlantLoading(true);
    try {
      const result = await airvanaService.suggestPlantCare(question);
      setAskedPlantQuestion(question);
      setPlantAnswer(result.answer);
      setPlantNotice(result.notice);
      setPlantTask(result.task_suggestion);
    } catch (err) {
      setPlantError(
        err instanceof Error ? err.message : "Could not answer your question.",
      );
    } finally {
      setPlantLoading(false);
    }
  };

  const handleAddPlantTask = async () => {
    if (!plantTask || plantTaskAdding || plantTaskAdded) return;
    setPlantTaskAdding(true);
    setPlantTaskError(null);
    try {
      await airvanaService.createMaintenanceTask({
        task_type: plantTask.task_type,
        title: plantTask.title,
        interval_days: plantTask.interval_days,
        notes: plantTask.notes,
      });
      setPlantTaskAdded(true);
      await onTaskAdded?.();
    } catch (err) {
      setPlantTaskError(
        err instanceof Error ? err.message : "Could not add this as a wellness task.",
      );
    } finally {
      setPlantTaskAdding(false);
    }
  };

  return (
    <section
      id="indoor-plants"
      className="scroll-mt-6 rounded-3xl bg-white p-5 ring-1 ring-slate-200 sm:p-6"
    >
      <div className="flex items-center gap-2 text-base font-semibold text-slate-900">
        <Leaf className="h-5 w-5 text-emerald-600" />
        Indoor plant guidance
      </div>
      <p className="mt-1 text-xs text-slate-500">
        Ask about plant choice, light, or watering. Airvana answers from general
        plant-care knowledge and your saved rooms.
      </p>

      <div className="mt-4">
        <label
          htmlFor="plant-question"
          className="block text-xs font-medium text-slate-600"
        >
          Your question
        </label>
        <textarea
          id="plant-question"
          rows={2}
          value={plantQuestion}
          onChange={(e) => setPlantQuestion(e.target.value)}
          onKeyDown={(e) => {
            if (e.key === "Enter" && (e.metaKey || e.ctrlKey)) {
              e.preventDefault();
              void handlePlantQuestion();
            }
          }}
          placeholder="e.g. Which low-light plant suits my Bedroom, and how often should I water it?"
          className="mt-1 w-full resize-none rounded-xl border border-slate-300 bg-white px-3 py-2.5 text-sm shadow-sm outline-none transition placeholder:text-slate-400 focus:border-emerald-400 focus:ring-2 focus:ring-emerald-100"
        />
        <div className="mt-3 flex justify-end">
          <button
            type="button"
            aria-busy={plantLoading}
            onClick={() => void handlePlantQuestion()}
            disabled={plantLoading || plantQuestion.trim().length < 2}
            className="inline-flex items-center justify-center gap-1.5 rounded-xl bg-emerald-600 px-3 py-2.5 text-xs font-semibold text-white transition hover:bg-emerald-700 disabled:cursor-not-allowed disabled:opacity-50 sm:text-sm"
          >
            <Sparkles className="h-4 w-4 shrink-0" />
            {plantLoading ? "Thinking..." : "Ask Airvana"}
          </button>
        </div>
        {plantError && (
          <p role="alert" aria-live="assertive" className="mt-2 text-xs text-red-700">
            {plantError}
          </p>
        )}
      </div>

      {plantAnswer && (
        <div aria-live="polite" className="mt-4 space-y-3">
          <div className="flex justify-end">
            <div className="max-w-[92%] break-words rounded-2xl rounded-br-sm bg-emerald-600 px-3 py-2 text-sm text-white">
              {askedPlantQuestion}
            </div>
          </div>
          <div className="flex justify-start">
            <div className="w-full max-w-[94%] rounded-2xl rounded-bl-sm bg-slate-50 p-3 text-sm leading-relaxed text-slate-700 ring-1 ring-slate-200">
              {plantAnswer}
              {plantNotice && (
                <p className="mt-2 text-xs text-amber-700">{plantNotice}</p>
              )}
            </div>
          </div>
          {plantTask && (
            <div className="flex flex-wrap items-center gap-2 pt-1">
              <button
                type="button"
                onClick={() => void handleAddPlantTask()}
                disabled={plantTaskAdding || plantTaskAdded}
                className="inline-flex items-center justify-center gap-1.5 rounded-xl border border-emerald-300 bg-white px-3 py-2 text-xs font-semibold text-emerald-700 transition hover:bg-emerald-50 disabled:cursor-not-allowed disabled:opacity-60 sm:text-sm"
              >
                <Plus className="h-4 w-4 shrink-0" />
                {plantTaskAdded
                  ? "Added to wellness"
                  : plantTaskAdding
                    ? "Adding..."
                    : "Add as wellness task"}
              </button>
              <span className="text-xs text-slate-500">
                Creates a {plantTask.interval_days}-day plant care check-in;
                adjust the interval later.
              </span>
            </div>
          )}
          {plantTaskError && (
            <p role="alert" aria-live="assertive" className="text-xs text-red-700">
              {plantTaskError}
            </p>
          )}
        </div>
      )}

      <PlantRecords />
    </section>
  );
}
