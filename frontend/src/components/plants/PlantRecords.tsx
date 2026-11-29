"use client";

import { useCallback, useEffect, useState } from "react";
import { Droplets, Leaf, Trash2 } from "lucide-react";
import {
  airvanaService,
  localDateString,
} from "@/services/airvanaService";
import type { PlantRecord, Room } from "@/types/airvana";

function addDays(dateString: string, days: number): string {
  const date = new Date(`${dateString}T00:00:00Z`);
  date.setUTCDate(date.getUTCDate() + days);
  return date.toISOString().slice(0, 10);
}

export function PlantRecords() {
  const [records, setRecords] = useState<PlantRecord[]>([]);
  const [rooms, setRooms] = useState<Room[]>([]);
  const [name, setName] = useState("");
  const [species, setSpecies] = useState("");
  const [roomId, setRoomId] = useState("");
  const [lightLevel, setLightLevel] = useState<
    "low" | "indirect" | "bright"
  >("indirect");
  const [lastWatered, setLastWatered] = useState("");
  const [nextReview, setNextReview] = useState("");
  const [notes, setNotes] = useState("");
  const [loading, setLoading] = useState(true);
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const load = useCallback(async () => {
    setError(null);
    try {
      const [savedPlants, savedRooms] = await Promise.all([
        airvanaService.listPlantRecords(),
        airvanaService.listRooms(),
      ]);
      setRecords(savedPlants);
      setRooms(savedRooms);
    } catch (err) {
      setError(
        err instanceof Error
          ? err.message
          : "Could not load your saved plants."
      );
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    void load();
  }, [load]);

  const handleAdd = async () => {
    if (!name.trim() || saving) return;
    setSaving(true);
    setError(null);
    try {
      await airvanaService.createPlantRecord({
        name: name.trim(),
        species: species.trim() || null,
        room_id: roomId || null,
        light_level: lightLevel,
        last_watered: lastWatered || null,
        next_review: nextReview || null,
        notes: notes.trim() || null,
      });
      setName("");
      setSpecies("");
      setRoomId("");
      setLightLevel("indirect");
      setLastWatered("");
      setNextReview("");
      setNotes("");
      await load();
    } catch (err) {
      setError(
        err instanceof Error ? err.message : "Could not save this plant."
      );
    } finally {
      setSaving(false);
    }
  };

  const handleWater = async (record: PlantRecord) => {
    setError(null);
    try {
      const today = localDateString();
      await airvanaService.updatePlantRecord(record.id, {
        last_watered: today,
        next_review: addDays(today, 7),
      });
      await load();
    } catch (err) {
      setError(
        err instanceof Error ? err.message : "Could not update this plant."
      );
    }
  };

  const handleDelete = async (recordId: string) => {
    setError(null);
    try {
      await airvanaService.deletePlantRecord(recordId);
      await load();
    } catch (err) {
      setError(
        err instanceof Error ? err.message : "Could not remove this plant."
      );
    }
  };

  return (
    <div className="mt-6 border-t border-slate-200 pt-5">
      <div className="flex items-center gap-2 text-sm font-semibold text-slate-900">
        <Leaf aria-hidden="true" className="h-4 w-4 text-emerald-600" />
        My plants
      </div>
      <p className="mt-1 text-xs text-slate-500">
        Keep a simple record of each plant, where it lives, and its next review.
      </p>

      {error && (
        <div
          role="alert"
          aria-live="assertive"
          className="mt-3 rounded-xl border border-red-200 bg-red-50 px-3 py-2 text-xs text-red-700"
        >
          {error}
        </div>
      )}

      <div className="mt-4 grid gap-3 sm:grid-cols-2">
        <div>
          <label
            htmlFor="plant-record-name"
            className="block text-xs font-medium text-slate-600"
          >
            Plant name
          </label>
          <input
            id="plant-record-name"
            type="text"
            value={name}
            onChange={(event) => setName(event.target.value)}
            placeholder="e.g. Snake plant"
            className="mt-1 w-full rounded-xl border border-slate-300 bg-white px-3 py-2.5 text-sm shadow-sm outline-none transition placeholder:text-slate-400 focus:border-emerald-400 focus:ring-2 focus:ring-emerald-100"
          />
        </div>
        <div>
          <label
            htmlFor="plant-record-species"
            className="block text-xs font-medium text-slate-600"
          >
            Species (optional)
          </label>
          <input
            id="plant-record-species"
            type="text"
            value={species}
            onChange={(event) => setSpecies(event.target.value)}
            placeholder="e.g. Dracaena trifasciata"
            className="mt-1 w-full rounded-xl border border-slate-300 bg-white px-3 py-2.5 text-sm shadow-sm outline-none transition placeholder:text-slate-400 focus:border-emerald-400 focus:ring-2 focus:ring-emerald-100"
          />
        </div>
        <div>
          <label
            htmlFor="plant-record-room"
            className="block text-xs font-medium text-slate-600"
          >
            Room
          </label>
          <select
            id="plant-record-room"
            value={roomId}
            onChange={(event) => setRoomId(event.target.value)}
            className="mt-1 w-full rounded-xl border border-slate-300 bg-white px-3 py-2.5 text-sm shadow-sm outline-none transition focus:border-emerald-400 focus:ring-2 focus:ring-emerald-100"
          >
            <option value="">Unassigned</option>
            {rooms.map((room) => (
              <option key={room.id} value={room.id}>
                {room.name}
              </option>
            ))}
          </select>
        </div>
        <div>
          <label
            htmlFor="plant-record-light"
            className="block text-xs font-medium text-slate-600"
          >
            Light
          </label>
          <select
            id="plant-record-light"
            value={lightLevel}
            onChange={(event) =>
              setLightLevel(event.target.value as "low" | "indirect" | "bright")
            }
            className="mt-1 w-full rounded-xl border border-slate-300 bg-white px-3 py-2.5 text-sm shadow-sm outline-none transition focus:border-emerald-400 focus:ring-2 focus:ring-emerald-100"
          >
            <option value="low">Low</option>
            <option value="indirect">Indirect</option>
            <option value="bright">Bright</option>
          </select>
        </div>
        <div>
          <label
            htmlFor="plant-record-watered"
            className="block text-xs font-medium text-slate-600"
          >
            Last watered
          </label>
          <input
            id="plant-record-watered"
            type="date"
            value={lastWatered}
            onChange={(event) => setLastWatered(event.target.value)}
            className="mt-1 w-full rounded-xl border border-slate-300 bg-white px-3 py-2.5 text-sm shadow-sm outline-none transition focus:border-emerald-400 focus:ring-2 focus:ring-emerald-100"
          />
        </div>
        <div>
          <label
            htmlFor="plant-record-review"
            className="block text-xs font-medium text-slate-600"
          >
            Next review
          </label>
          <input
            id="plant-record-review"
            type="date"
            value={nextReview}
            onChange={(event) => setNextReview(event.target.value)}
            className="mt-1 w-full rounded-xl border border-slate-300 bg-white px-3 py-2.5 text-sm shadow-sm outline-none transition focus:border-emerald-400 focus:ring-2 focus:ring-emerald-100"
          />
        </div>
        <div className="sm:col-span-2">
          <label
            htmlFor="plant-record-notes"
            className="block text-xs font-medium text-slate-600"
          >
            Notes (optional)
          </label>
          <input
            id="plant-record-notes"
            type="text"
            value={notes}
            onChange={(event) => setNotes(event.target.value)}
            placeholder="e.g. Water only when soil is dry"
            className="mt-1 w-full rounded-xl border border-slate-300 bg-white px-3 py-2.5 text-sm shadow-sm outline-none transition placeholder:text-slate-400 focus:border-emerald-400 focus:ring-2 focus:ring-emerald-100"
          />
        </div>
      </div>

      <button
        type="button"
        aria-busy={saving}
        disabled={saving || !name.trim()}
        onClick={() => void handleAdd()}
        className="mt-3 inline-flex items-center gap-2 rounded-xl bg-emerald-600 px-4 py-2 text-sm font-semibold text-white shadow-sm transition hover:bg-emerald-700 disabled:cursor-not-allowed disabled:opacity-60"
      >
        <PlusIcon />
        {saving ? "Saving..." : "Add plant"}
      </button>

      {loading ? (
        <p role="status" aria-live="polite" className="mt-3 text-xs text-slate-500">
          Loading saved plants...
        </p>
      ) : records.length === 0 ? (
        <p className="mt-3 text-xs text-slate-500">No plants saved yet.</p>
      ) : (
        <ul className="mt-4 space-y-2">
          {records.map((record) => {
            const roomName = rooms.find((room) => room.id === record.room_id)?.name;
            return (
              <li
                key={record.id}
                className="rounded-xl border border-slate-200 bg-slate-50 px-3 py-2.5"
              >
                <div className="flex flex-wrap items-center justify-between gap-2">
                  <div>
                    <p className="text-sm font-medium text-slate-900">
                      {record.name}
                    </p>
                    <p className="text-xs text-slate-500">
                      {[
                        record.species,
                        roomName,
                        `${record.light_level} light`,
                      ]
                        .filter(Boolean)
                        .join(" · ")}
                    </p>
                  </div>
                  <div className="flex items-center gap-2">
                    <button
                      type="button"
                      aria-label={`Mark ${record.name} watered`}
                      onClick={() => void handleWater(record)}
                      className="inline-flex items-center gap-1 rounded-lg border border-emerald-200 bg-white px-2.5 py-1.5 text-xs font-medium text-emerald-700 transition hover:bg-emerald-50"
                    >
                      <Droplets aria-hidden="true" className="h-3.5 w-3.5" />
                      Mark watered
                    </button>
                    <button
                      type="button"
                      aria-label={`Remove ${record.name}`}
                      onClick={() => void handleDelete(record.id)}
                      className="inline-flex items-center rounded-lg border border-slate-200 bg-white px-2 py-1.5 text-xs font-medium text-slate-600 transition hover:bg-slate-100"
                    >
                      <Trash2 aria-hidden="true" className="h-3.5 w-3.5" />
                    </button>
                  </div>
                </div>
                <p className="mt-1 text-xs text-slate-600">
                  Last watered: {record.last_watered ?? "not recorded"} · Next
                  review: {record.next_review ?? "not scheduled"}
                </p>
                {record.notes && (
                  <p className="mt-1 text-xs text-slate-500">{record.notes}</p>
                )}
              </li>
            );
          })}
        </ul>
      )}
    </div>
  );
}

function PlusIcon() {
  return <Leaf aria-hidden="true" className="h-4 w-4" />;
}
