"use client";

import { FormEvent, useCallback, useEffect, useState } from "react";
import Link from "next/link";
import {
  ArrowLeft,
  CheckCircle2,
  Clock,
  History,
  Leaf,
  Plus,
  Sparkles,
  Trash2,
  Wrench,
} from "lucide-react";
import { ProtectedRoute } from "@/components/auth/ProtectedRoute";
import { airvanaService } from "@/services/airvanaService";
import type {
  Device,
  MaintenanceDefaultItem,
  MaintenanceHistoryItem,
  MaintenanceSuggestion,
  MaintenanceTask,
  Room,
} from "@/types/airvana";

type AddStep = "choose" | "suggestions" | "form";
type FormMode = "manual" | "ai";

const fieldClass =
  "mt-1 w-full rounded-lg border border-slate-300 bg-white px-3 py-2 text-sm";
const primaryButtonClass =
  "inline-flex w-full items-center justify-center gap-1.5 rounded-lg bg-emerald-600 px-4 py-2.5 text-sm font-semibold text-white hover:bg-emerald-700 sm:w-auto";
const secondaryButtonClass =
  "inline-flex w-full items-center justify-center gap-1.5 rounded-lg border border-slate-300 bg-white px-4 py-2.5 text-sm font-medium text-slate-700 hover:bg-slate-50 sm:w-auto";

function statusBadge(status: MaintenanceTask["status"]) {
  if (status === "overdue") {
    return (
      <span className="rounded-full bg-red-50 px-2.5 py-0.5 text-xs font-semibold text-red-700 ring-1 ring-red-200">
        Overdue
      </span>
    );
  }
  if (status === "due") {
    return (
      <span className="rounded-full bg-amber-50 px-2.5 py-0.5 text-xs font-semibold text-amber-800 ring-1 ring-amber-200">
        Due today
      </span>
    );
  }
  return (
    <span className="rounded-full bg-emerald-50 px-2.5 py-0.5 text-xs font-semibold text-emerald-700 ring-1 ring-emerald-200">
      Upcoming
    </span>
  );
}

function MaintenanceContent() {
  const [configured, setConfigured] = useState(true);
  const [tasks, setTasks] = useState<MaintenanceTask[]>([]);
  const [counts, setCounts] = useState({ overdue: 0, due: 0, upcoming: 0 });
  const [history, setHistory] = useState<MaintenanceHistoryItem[]>([]);
  const [defaults, setDefaults] = useState<MaintenanceDefaultItem[]>([]);
  const [rooms, setRooms] = useState<Room[]>([]);
  const [devices, setDevices] = useState<Device[]>([]);
  const [filter, setFilter] = useState<"all" | "overdue" | "due" | "upcoming">(
    "all",
  );
  const [error, setError] = useState<string | null>(null);
  const [loading, setLoading] = useState(true);

  const [addStep, setAddStep] = useState<AddStep>("choose");
  const [formMode, setFormMode] = useState<FormMode>("manual");
  const [taskType, setTaskType] = useState("damp_dusting");
  const [customTitle, setCustomTitle] = useState("");
  const [intervalDays, setIntervalDays] = useState(7);
  const [lastCompletedDate, setLastCompletedDate] = useState("");
  const [roomId, setRoomId] = useState("");
  const [deviceId, setDeviceId] = useState("");
  const [notes, setNotes] = useState("");

  const [aiPrompt, setAiPrompt] = useState("");
  const [aiSuggestions, setAiSuggestions] = useState<MaintenanceSuggestion[]>(
    [],
  );
  const [aiNotice, setAiNotice] = useState<string | null>(null);
  const [aiLoading, setAiLoading] = useState(false);

  const [plantQuestion, setPlantQuestion] = useState("");
  const [askedPlantQuestion, setAskedPlantQuestion] = useState("");
  const [plantAnswer, setPlantAnswer] = useState<string | null>(null);
  const [plantNotice, setPlantNotice] = useState<string | null>(null);
  const [plantError, setPlantError] = useState<string | null>(null);
  const [plantLoading, setPlantLoading] = useState(false);

  const [editingTaskId, setEditingTaskId] = useState<string | null>(null);
  const [editInterval, setEditInterval] = useState<number>(7);

  const loadData = useCallback(async () => {
    setError(null);
    try {
      const [bundle, maintRes, histRes, defRes, roomList, devList] =
        await Promise.all([
          airvanaService.getOnboardingProfile(),
          airvanaService.listMaintenanceTasks(),
          airvanaService.listMaintenanceHistory(),
          airvanaService.getMaintenanceDefaults(),
          airvanaService.listRooms(),
          airvanaService.listDevices(),
        ]);
      setConfigured(bundle.configured);
      setTasks(maintRes.tasks);
      setCounts({
        overdue: maintRes.overdue_count,
        due: maintRes.due_count,
        upcoming: maintRes.upcoming_count,
      });
      setHistory(histRes);
      setDefaults(defRes);
      setRooms(roomList);
      setDevices(devList);
    } catch (err) {
      setError(
        err instanceof Error
          ? err.message
          : "Unable to load maintenance tasks.",
      );
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    void loadData();
  }, [loadData]);

  const selectedDefault = defaults.find((d) => d.task_type === taskType);

  const resetTaskForm = () => {
    setTaskType("damp_dusting");
    setCustomTitle("");
    setIntervalDays(7);
    setLastCompletedDate("");
    setRoomId("");
    setDeviceId("");
    setNotes("");
  };

  const startManual = () => {
    setError(null);
    resetTaskForm();
    setFormMode("manual");
    setAddStep("form");
  };

  const goBack = () => {
    setError(null);
    if (addStep === "form" && formMode === "ai") {
      setAddStep("suggestions");
    } else {
      setAddStep("choose");
    }
  };

  const handlePresetChange = (nextType: string) => {
    setTaskType(nextType);
    const match = defaults.find((d) => d.task_type === nextType);
    if (match) {
      setIntervalDays(match.default_interval_days);
    }
  };

  const handleCreateTask = async (e: FormEvent) => {
    e.preventDefault();
    setError(null);
    try {
      await airvanaService.createMaintenanceTask({
        task_type: taskType,
        title: customTitle.trim() || undefined,
        interval_days: intervalDays,
        room_id: roomId || null,
        device_id: deviceId || null,
        last_completed_at: lastCompletedDate
          ? new Date(`${lastCompletedDate}T12:00:00Z`).toISOString()
          : undefined,
        notes: notes.trim() || undefined,
      });
      resetTaskForm();
      setAiPrompt("");
      setAiSuggestions([]);
      setAiNotice(null);
      setFormMode("manual");
      setAddStep("choose");
      await loadData();
    } catch (err) {
      setError(
        err instanceof Error ? err.message : "Could not add maintenance task.",
      );
    }
  };

  const handleAiSuggest = async () => {
    if (aiPrompt.trim().length < 2) return;
    setError(null);
    setAiNotice(null);
    setAiLoading(true);
    try {
      const result = await airvanaService.suggestMaintenanceTasks(
        aiPrompt.trim(),
      );
      setAiSuggestions(result.suggestions);
      setAiNotice(result.notice);
      if (result.suggestions.length > 0) {
        setAddStep("suggestions");
      }
    } catch (err) {
      setError(
        err instanceof Error ? err.message : "Could not generate suggestions.",
      );
    } finally {
      setAiLoading(false);
    }
  };

  const handlePlantQuestion = async () => {
    const question = plantQuestion.trim();
    if (question.length < 2 || plantLoading) return;
    setPlantError(null);
    setPlantNotice(null);
    setPlantLoading(true);
    try {
      const result = await airvanaService.suggestPlantCare(question);
      setAskedPlantQuestion(question);
      setPlantAnswer(result.answer);
      setPlantNotice(result.notice);
    } catch (err) {
      setPlantError(
        err instanceof Error ? err.message : "Could not answer your question.",
      );
    } finally {
      setPlantLoading(false);
    }
  };

  const applySuggestion = (suggestion: MaintenanceSuggestion) => {
    setTaskType(suggestion.task_type);
    setCustomTitle(suggestion.title);
    setIntervalDays(suggestion.interval_days);
    setNotes(suggestion.notes || "");
    setRoomId(
      suggestion.room_id && rooms.some((r) => r.id === suggestion.room_id)
        ? suggestion.room_id
        : "",
    );
    setDeviceId(
      suggestion.device_id && devices.some((d) => d.id === suggestion.device_id)
        ? suggestion.device_id
        : "",
    );
    setLastCompletedDate("");
    setFormMode("ai");
    setAddStep("form");
  };

  const handleComplete = async (taskId: string) => {
    try {
      await airvanaService.completeMaintenanceTask(taskId);
      await loadData();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Could not complete task.");
    }
  };

  const handleSaveInterval = async (taskId: string) => {
    try {
      await airvanaService.updateMaintenanceTask(taskId, {
        interval_days: editInterval,
      });
      setEditingTaskId(null);
      await loadData();
    } catch (err) {
      setError(
        err instanceof Error ? err.message : "Could not update interval.",
      );
    }
  };

  const handleDelete = async (taskId: string) => {
    await airvanaService.deleteMaintenanceTask(taskId);
    await loadData();
  };

  const visibleTasks =
    filter === "all" ? tasks : tasks.filter((t) => t.status === filter);

  const activeStep =
    addStep === "choose" ? 0 : addStep === "suggestions" ? 1 : 2;
  const stepLabel =
    activeStep === 0
      ? "Describe or add manually"
      : activeStep === 1
        ? " Pick a suggestion"
        : formMode === "ai"
          ? "Review and add"
          : "Enter the details";

  if (loading) {
    return (
      <div className="mx-auto max-w-5xl px-4 py-10 text-sm text-slate-500">
        Loading wellness schedule...
      </div>
    );
  }

  return (
    <div className="mx-auto max-w-5xl space-y-5 px-3 py-6 sm:space-y-6 sm:px-6 sm:py-8">
      <div className="flex flex-wrap items-end justify-between gap-4">
        <div>
          <p className="text-[11px] font-semibold uppercase tracking-[0.16em] text-emerald-700">
            Home wellness
          </p>
          <h1 className="mt-1 text-2xl font-semibold tracking-tight text-slate-900">
            Keep the home running.
          </h1>
          <p className="mt-1.5 max-w-2xl text-sm leading-relaxed text-slate-600">
            Cleaning, filters, and checks on intervals tailored to your usage
            and manufacturer guidance.
          </p>
        </div>
      </div>

      {error && (
        <div className="rounded-xl border border-red-200 bg-red-50 px-4 py-3 text-sm text-red-700">
          {error}
        </div>
      )}

      {!configured ? (
        <div className="rounded-3xl bg-white p-6 ring-1 ring-emerald-100">
          <p className="text-sm text-slate-700">
            Save your household location in{" "}
            <Link
              href="/household"
              className="font-semibold text-emerald-700 underline"
            >
              My Home
            </Link>{" "}
            first to start tracking wellness tasks.
          </p>
        </div>
      ) : (
        <>
          <section className="rounded-3xl bg-gradient-to-br from-emerald-50 via-white to-sky-50 p-5 ring-1 ring-emerald-100 sm:p-6">
            <div className="flex flex-wrap items-start justify-between gap-2">
              <div className="flex items-center gap-2 text-base font-semibold text-slate-900">
                <Wrench className="h-5 w-5 text-emerald-600" />
                Add Wellness Task
              </div>
              <span className="rounded-full bg-slate-100 px-2.5 py-1 text-[11px] font-medium text-slate-600">
                {stepLabel}
              </span>
            </div>

            {addStep === "choose" && (
              <div className="mt-4">
                <label
                  htmlFor="task-description"
                  className="block text-xs font-medium text-slate-600"
                >
                  Describe what you want to remember
                </label>
                <textarea
                  id="task-description"
                  rows={3}
                  value={aiPrompt}
                  onChange={(e) => setAiPrompt(e.target.value)}
                  onKeyDown={(e) => {
                    if (e.key === "Enter" && (e.metaKey || e.ctrlKey)) {
                      e.preventDefault();
                      void handleAiSuggest();
                    }
                  }}
                  placeholder="e.g. Check the purifier filter every 3 months and clean the Bedroom AC filter monthly"
                  className="mt-1 w-full resize-none rounded-xl border border-slate-300 bg-white px-3 py-2.5 text-sm shadow-sm outline-none transition placeholder:text-slate-400 focus:border-emerald-400 focus:ring-2 focus:ring-emerald-100"
                />
                <div className="mt-3 flex flex-wrap justify-end gap-2">
                  <button
                    type="button"
                    onClick={() => void handleAiSuggest()}
                    disabled={aiLoading || aiPrompt.trim().length < 2}
                    className="inline-flex items-center justify-center gap-1.5 rounded-xl bg-emerald-600 px-3 py-2.5 text-xs font-semibold text-white transition hover:bg-emerald-700 disabled:cursor-not-allowed disabled:opacity-50 sm:text-sm"
                  >
                    <Sparkles className="h-4 w-4 shrink-0" />
                    {aiLoading ? "Thinking..." : "Describe task (AI)"}
                  </button>
                  <button
                    type="button"
                    onClick={startManual}
                    className="inline-flex items-center justify-center gap-1.5 rounded-xl border border-slate-200 bg-white px-3 py-2.5 text-xs font-semibold text-slate-700 transition hover:bg-slate-50 sm:text-sm"
                  >
                    <Wrench className="h-4 w-4 shrink-0" />
                    Add task manually
                  </button>
                </div>
                {aiNotice && (
                  <p className="mt-2 text-xs text-amber-700">{aiNotice}</p>
                )}
              </div>
            )}

            {addStep === "suggestions" && (
              <div className="mt-4 space-y-3">
                <div className="flex justify-end">
                  <div className="max-w-[92%] break-words rounded-2xl rounded-br-sm bg-emerald-600 px-3 py-2 text-sm text-white">
                    {aiPrompt}
                  </div>
                </div>
                <div className="flex justify-start">
                  <div className="w-full max-w-[94%] rounded-2xl rounded-bl-sm bg-slate-50 p-3 ring-1 ring-slate-200">
                    <p className="text-xs font-semibold text-slate-700">
                      Suggested tasks
                    </p>
                    <div className="mt-2 space-y-2">
                      {aiSuggestions.map((suggestion, index) => (
                        <button
                          key={`${suggestion.title}-${index}`}
                          type="button"
                          onClick={() => applySuggestion(suggestion)}
                          className="w-full rounded-xl border border-emerald-200 bg-white p-3 text-left transition hover:border-emerald-400 hover:bg-emerald-50/50"
                        >
                          <div className="flex flex-wrap items-start justify-between gap-2">
                            <div className="min-w-0">
                              <p className="text-sm font-semibold text-slate-900">
                                {suggestion.title}
                              </p>
                              <p className="mt-0.5 text-xs text-slate-500">
                                {suggestion.task_type.replaceAll("_", " ")} ·
                                every {suggestion.interval_days} days
                              </p>
                            </div>
                            <span className="rounded-full bg-emerald-50 px-2.5 py-1 text-xs font-semibold text-emerald-700">
                              Use this
                            </span>
                          </div>
                          {suggestion.reason && (
                            <p className="mt-2 break-words text-xs text-slate-500">
                              {suggestion.reason}
                            </p>
                          )}
                        </button>
                      ))}
                    </div>
                    {aiNotice && (
                      <p className="mt-2 text-xs text-amber-700">{aiNotice}</p>
                    )}
                  </div>
                </div>
                <button
                  type="button"
                  onClick={goBack}
                  className="inline-flex items-center gap-1 text-xs font-medium text-slate-600 hover:text-slate-900"
                >
                  <ArrowLeft className="h-3.5 w-3.5" />
                  Describe again
                </button>
              </div>
            )}

            {addStep === "form" && (
              <form onSubmit={handleCreateTask} className="mt-4">
                <div className="flex flex-wrap items-center justify-between gap-2">
                  <p className="text-sm font-medium text-slate-800">
                    {formMode === "ai"
                      ? "Review the details, change anything you like, then add the task."
                      : "Enter the task details."}
                  </p>
                  <button
                    type="button"
                    onClick={goBack}
                    className="inline-flex items-center gap-1 text-xs font-medium text-slate-600 hover:text-slate-900"
                  >
                    <ArrowLeft className="h-3.5 w-3.5" />
                    {formMode === "ai" ? "Other suggestions" : "Back"}
                  </button>
                </div>

                <div className="mt-3 grid gap-3 sm:grid-cols-2 lg:grid-cols-3">
                  <div>
                    <label className="block text-xs font-medium text-slate-600">
                      Task type
                    </label>
                    <select
                      value={taskType}
                      onChange={(e) => handlePresetChange(e.target.value)}
                      className={fieldClass}
                    >
                      {defaults.map((d) => (
                        <option key={d.task_type} value={d.task_type}>
                          {d.label}
                        </option>
                      ))}
                      <option value="custom">Custom task</option>
                    </select>
                  </div>
                  <div>
                    <label className="block text-xs font-medium text-slate-600">
                      Task name
                    </label>
                    <input
                      type="text"
                      value={customTitle}
                      onChange={(e) => setCustomTitle(e.target.value)}
                      placeholder={selectedDefault?.label || "Task name"}
                      className={fieldClass}
                    />
                  </div>
                  <div>
                    <label className="block text-xs font-medium text-slate-600">
                      Repeat every (days)
                    </label>
                    <input
                      type="number"
                      min={1}
                      max={1095}
                      value={intervalDays}
                      onChange={(e) =>
                        setIntervalDays(
                          Math.max(1, Number(e.target.value) || 1),
                        )
                      }
                      className={fieldClass}
                    />
                  </div>
                  <div>
                    <label className="block text-xs font-medium text-slate-600">
                      Last completed date (optional)
                    </label>
                    <input
                      type="date"
                      value={lastCompletedDate}
                      onChange={(e) => setLastCompletedDate(e.target.value)}
                      className={fieldClass}
                    />
                  </div>
                  <div>
                    <label className="block text-xs font-medium text-slate-600">
                      Room (optional)
                    </label>
                    <select
                      value={roomId}
                      onChange={(e) => setRoomId(e.target.value)}
                      className={fieldClass}
                    >
                      <option value="">Any / whole home</option>
                      {rooms.map((r) => (
                        <option key={r.id} value={r.id}>
                          {r.name}
                        </option>
                      ))}
                    </select>
                  </div>
                  <div>
                    <label className="block text-xs font-medium text-slate-600">
                      Appliance (optional)
                    </label>
                    <select
                      value={deviceId}
                      onChange={(e) => setDeviceId(e.target.value)}
                      className={fieldClass}
                    >
                      <option value="">None</option>
                      {devices.map((d) => (
                        <option key={d.id} value={d.id}>
                          {d.device_type.replaceAll("_", " ")}
                          {d.brand_model ? ` (${d.brand_model})` : ""}
                        </option>
                      ))}
                    </select>
                  </div>
                </div>

                {selectedDefault && (
                  <p className="mt-2 text-xs leading-relaxed text-slate-500">
                    Suggested starting interval:{" "}
                    {selectedDefault.default_interval_days} days —{" "}
                    {selectedDefault.guidance}
                  </p>
                )}

                <div className="mt-3">
                  <label className="block text-xs font-medium text-slate-600">
                    Notes (optional)
                  </label>
                  <input
                    type="text"
                    value={notes}
                    onChange={(e) => setNotes(e.target.value)}
                    placeholder="Notes or manufacturer guidance"
                    className={fieldClass}
                  />
                </div>

                <div className="mt-4 flex flex-col gap-2 sm:flex-row">
                  <button type="submit" className={primaryButtonClass}>
                    <Plus className="h-4 w-4" />
                    Add task
                  </button>
                  <button
                    type="button"
                    onClick={goBack}
                    className={secondaryButtonClass}
                  >
                    Cancel
                  </button>
                </div>
              </form>
            )}
          </section>

          <section
            id="indoor-plants"
            className="scroll-mt-6 rounded-3xl bg-white p-5 ring-1 ring-slate-200 sm:p-6"
          >
            <div className="flex items-center gap-2 text-base font-semibold text-slate-900">
              <Leaf className="h-5 w-5 text-emerald-600" />
              Indoor plant guidance
            </div>
            <p className="mt-1 text-xs text-slate-500">
              Ask about plant choice, light, or watering. Airvana answers from
              general plant-care knowledge and your saved rooms.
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
                  onClick={() => void handlePlantQuestion()}
                  disabled={plantLoading || plantQuestion.trim().length < 2}
                  className="inline-flex items-center justify-center gap-1.5 rounded-xl bg-emerald-600 px-3 py-2.5 text-xs font-semibold text-white transition hover:bg-emerald-700 disabled:cursor-not-allowed disabled:opacity-50 sm:text-sm"
                >
                  <Sparkles className="h-4 w-4 shrink-0" />
                  {plantLoading ? "Thinking..." : "Ask Airvana"}
                </button>
              </div>
              {plantError && (
                <p className="mt-2 text-xs text-red-700">{plantError}</p>
              )}
            </div>

            {plantAnswer && (
              <div className="mt-4 space-y-3">
                <div className="flex justify-end">
                  <div className="max-w-[92%] break-words rounded-2xl rounded-br-sm bg-emerald-600 px-3 py-2 text-sm text-white">
                    {askedPlantQuestion}
                  </div>
                </div>
                <div className="flex justify-start">
                  <div className="w-full max-w-[94%] rounded-2xl rounded-bl-sm bg-slate-50 p-3 text-sm leading-relaxed text-slate-700 ring-1 ring-slate-200">
                    {plantAnswer}
                    {plantNotice && (
                      <p className="mt-2 text-xs text-amber-700">
                        {plantNotice}
                      </p>
                    )}
                  </div>
                </div>
              </div>
            )}
          </section>

          <section className="rounded-3xl bg-white p-5 ring-1 ring-slate-200 sm:p-6">
            <div className="flex flex-wrap gap-2">
              {(
                [
                  ["all", `All (${tasks.length})`],
                  ["overdue", `Overdue (${counts.overdue})`],
                  ["due", `Due today (${counts.due})`],
                  ["upcoming", `Upcoming (${counts.upcoming})`],
                ] as const
              ).map(([key, label]) => (
                <button
                  key={key}
                  type="button"
                  onClick={() => setFilter(key)}
                  className={`rounded-lg px-3 py-1.5 text-sm font-medium ${
                    filter === key
                      ? "bg-emerald-50 text-emerald-700 ring-1 ring-emerald-100"
                      : "bg-slate-50 text-slate-600 hover:bg-slate-100"
                  }`}
                >
                  {label}
                </button>
              ))}
            </div>

            {visibleTasks.length === 0 ? (
              <p className="mt-5 text-sm text-slate-500">
                No tasks in this view. Add one above to get started.
              </p>
            ) : (
              <div className="mt-4 divide-y divide-slate-100 rounded-2xl bg-slate-50/60 px-4">
                {visibleTasks.map((task) => {
                  const room = rooms.find((r) => r.id === task.room_id);
                  return (
                    <div key={task.id} className="py-4 first:pt-3 last:pb-3">
                      <div className="flex flex-wrap items-start justify-between gap-2">
                        <div className="flex flex-wrap items-center gap-2">
                          <span className="text-sm font-semibold text-slate-900">
                            {task.title}
                          </span>
                          {statusBadge(task.status)}
                        </div>
                        {room && (
                          <span className="rounded bg-white px-2 py-0.5 text-xs text-slate-600 ring-1 ring-slate-200">
                            {room.name}
                          </span>
                        )}
                      </div>
                      <div className="mt-2 flex flex-wrap gap-x-3 gap-y-1 text-xs text-slate-600">
                        <span className="inline-flex items-center gap-1">
                          <Clock className="h-3.5 w-3.5" />
                          Next due:{" "}
                          {new Date(task.next_due_at).toLocaleDateString()}
                        </span>
                        <span>Every {task.interval_days} days</span>
                        <span>
                          Last done:{" "}
                          {new Date(
                            task.last_completed_at,
                          ).toLocaleDateString()}
                        </span>
                      </div>
                      {task.notes && (
                        <p className="mt-2 break-words text-xs text-slate-500">
                          {task.notes}
                        </p>
                      )}

                      <div className="mt-3 flex flex-wrap gap-2">
                        {editingTaskId === task.id ? (
                          <div className="flex w-full flex-wrap items-center gap-2">
                            <input
                              type="number"
                              min={1}
                              max={1095}
                              value={editInterval}
                              onChange={(e) =>
                                setEditInterval(
                                  Math.max(1, Number(e.target.value) || 1),
                                )
                              }
                              className="w-20 rounded-lg border border-slate-300 bg-white px-2 py-1 text-xs"
                            />
                            <button
                              type="button"
                              onClick={() => handleSaveInterval(task.id)}
                              className="rounded-lg bg-emerald-600 px-2.5 py-1 text-xs font-medium text-white"
                            >
                              Save
                            </button>
                            <button
                              type="button"
                              onClick={() => setEditingTaskId(null)}
                              className="rounded-lg px-2 py-1 text-xs text-slate-600"
                            >
                              Cancel
                            </button>
                          </div>
                        ) : (
                          <button
                            type="button"
                            onClick={() => {
                              setEditingTaskId(task.id);
                              setEditInterval(task.interval_days);
                            }}
                            className="flex-1 rounded-lg border border-slate-300 bg-white px-3 py-1.5 text-xs font-medium text-slate-700 hover:bg-slate-100 sm:flex-none"
                          >
                            Edit interval
                          </button>
                        )}
                        <button
                          type="button"
                          onClick={() => handleComplete(task.id)}
                          className="inline-flex flex-1 items-center justify-center gap-1 rounded-lg bg-emerald-600 px-3 py-1.5 text-xs font-semibold text-white hover:bg-emerald-700 sm:flex-none"
                        >
                          <CheckCircle2 className="h-3.5 w-3.5" />
                          Mark done
                        </button>
                        <button
                          type="button"
                          onClick={() => handleDelete(task.id)}
                          aria-label={`Delete ${task.title}`}
                          className="rounded-lg border border-slate-300 bg-white p-1.5 text-slate-400 hover:bg-red-50 hover:text-red-600"
                        >
                          <Trash2 className="h-4 w-4" />
                        </button>
                      </div>
                    </div>
                  );
                })}
              </div>
            )}
          </section>

          <section className="rounded-3xl bg-white p-5 ring-1 ring-slate-200 sm:p-6">
            <div className="flex items-center gap-2 text-base font-semibold text-slate-900">
              <History className="h-5 w-5 text-emerald-600" />
              Completion history
            </div>
            {history.length === 0 ? (
              <p className="mt-3 text-sm text-slate-500">
                Completed tasks will appear here as a log.
              </p>
            ) : (
              <div className="mt-3 divide-y divide-slate-100 rounded-2xl bg-slate-50/60 px-4">
                {history.slice(0, 15).map((item) => {
                  const task = tasks.find((t) => t.id === item.task_id);
                  return (
                    <div
                      key={item.id}
                      className="flex flex-wrap items-baseline justify-between gap-2 py-2.5 text-sm"
                    >
                      <span className="font-medium text-slate-800">
                        {task ? task.title : "Completed task"}
                        {item.notes ? ` — ${item.notes}` : ""}
                      </span>
                      <span className="text-xs text-slate-500">
                        {new Date(item.completed_at).toLocaleString()}
                      </span>
                    </div>
                  );
                })}
              </div>
            )}
          </section>
        </>
      )}
    </div>
  );
}

export default function MaintenancePage() {
  return (
    <ProtectedRoute>
      <MaintenanceContent />
    </ProtectedRoute>
  );
}
