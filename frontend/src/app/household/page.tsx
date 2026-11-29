"use client";

import { FormEvent, ReactNode, useCallback, useEffect, useState } from "react";
import {
  ArrowLeft,
  Check,
  DoorOpen,
  MapPin,
  Plus,
  Search,
  Trash2,
  Users,
  Wind,
} from "lucide-react";
import type { LucideIcon } from "lucide-react";
import { ProtectedRoute } from "@/components/auth/ProtectedRoute";
import { airvanaService } from "@/services/airvanaService";
import type {
  AgeGroup,
  AqiStandard,
  CitySearchResult,
  Device,
  DeviceType,
  FamilyMember,
  Room,
  WindowDirection,
} from "@/types/airvana";

type SectionKey = "location" | "family" | "rooms" | "ventilation";

const SECTIONS: Array<{ key: SectionKey; label: string; icon: LucideIcon }> = [
  { key: "location", label: "Location", icon: MapPin },
  { key: "family", label: "Family", icon: Users },
  { key: "rooms", label: "Rooms", icon: DoorOpen },
  { key: "ventilation", label: "Ventilation", icon: Wind },
];

const fieldClass =
  "w-full rounded-xl border border-slate-300 bg-white px-3 py-2 text-sm text-slate-900 outline-none transition focus:border-emerald-400 focus:ring-2 focus:ring-emerald-100";
const primaryButtonClass =
  "inline-flex w-full items-center justify-center gap-1.5 rounded-xl bg-emerald-600 px-4 py-2.5 text-sm font-semibold text-white transition hover:bg-emerald-700 disabled:cursor-not-allowed disabled:opacity-60 sm:w-auto";
const secondaryButtonClass =
  "inline-flex w-full items-center justify-center gap-1.5 rounded-xl border border-slate-300 bg-white px-4 py-2.5 text-sm font-medium text-slate-700 transition hover:bg-slate-50 sm:w-auto";

function SectionCard({
  icon: Icon,
  step,
  title,
  description,
  ready,
  actionLabel,
  onAction,
  actionDisabled,
  showAction = true,
  hero = false,
  className = "",
  children,
}: {
  icon: LucideIcon;
  step: number;
  title: string;
  description: string;
  ready: boolean;
  actionLabel: string;
  onAction: () => void;
  actionDisabled?: boolean;
  showAction?: boolean;
  hero?: boolean;
  className?: string;
  children: ReactNode;
}) {
  return (
    <section
      className={`relative overflow-hidden rounded-3xl p-5 transition-shadow sm:p-6 ${
        hero
          ? "bg-gradient-to-br from-emerald-50 via-white to-teal-50 text-slate-900 shadow-sm ring-1 ring-emerald-100"
          : "bg-white text-slate-900 shadow-sm ring-1 ring-slate-200 hover:shadow-md"
      } ${className}`}
    >
      {hero && (
        <span className="pointer-events-none absolute -right-20 -top-24 h-56 w-56 rounded-full bg-emerald-200/40 blur-3xl" />
      )}
      <div className="relative">
        <div className="flex items-start justify-between gap-3">
          <div className="flex min-w-0 items-start gap-3">
            <span
              className={`flex h-10 w-10 shrink-0 items-center justify-center rounded-2xl ${
                hero
                  ? "bg-emerald-100 text-emerald-700 ring-1 ring-emerald-100"
                  : "bg-emerald-50 text-emerald-700"
              }`}
            >
              <Icon className="h-4 w-4" />
            </span>
            <div className="min-w-0">
              <p
                className={`text-[10px] font-semibold uppercase tracking-[0.14em] ${
                  hero ? "text-emerald-600" : "text-slate-400"
                }`}
              >
                Step {step}
              </p>
              <h2 className="mt-0.5 text-base font-semibold text-slate-900 sm:text-lg">
                {title}
              </h2>
              <p
                className={`mt-1 text-xs leading-relaxed ${
                  hero ? "text-slate-600" : "text-slate-500"
                }`}
              >
                {description}
              </p>
            </div>
          </div>
          <span
            className={`inline-flex shrink-0 items-center gap-1 rounded-full px-2.5 py-1 text-[11px] font-semibold ring-1 ${
              ready
                ? hero
                  ? "bg-emerald-100 text-emerald-800 ring-emerald-200"
                  : "bg-emerald-50 text-emerald-700 ring-emerald-100"
                : hero
                  ? "bg-white text-amber-700 ring-amber-200"
                  : "bg-amber-50 text-amber-800 ring-amber-200"
            }`}
          >
            {ready && <Check className="h-3 w-3" />}
            {ready ? "Ready" : "To do"}
          </span>
        </div>

        <div className="mt-5">{children}</div>

        {showAction && (
          <button
            type="button"
            onClick={onAction}
            disabled={actionDisabled}
            className={`mt-5 inline-flex w-full items-center justify-center gap-1.5 rounded-xl px-4 py-2.5 text-xs font-semibold transition disabled:cursor-not-allowed disabled:opacity-50 sm:w-auto ${
              hero
                ? "bg-emerald-600 text-white hover:bg-emerald-700"
                : "bg-slate-900 text-white hover:bg-slate-800"
            }`}
          >
            <Plus className="h-4 w-4" />
            {actionLabel}
          </button>
        )}
      </div>
    </section>
  );
}

function StageHeader({ title, onBack }: { title: string; onBack: () => void }) {
  return (
    <div className="flex items-center justify-between gap-2">
      <p className="text-sm font-semibold">{title}</p>
      <button
        type="button"
        onClick={onBack}
        className="inline-flex items-center gap-1 text-xs font-medium text-slate-500 transition hover:text-slate-900"
      >
        <ArrowLeft className="h-3.5 w-3.5" />
        Back
      </button>
    </div>
  );
}

function EmptyState({ text }: { text: string }) {
  return (
    <div className="rounded-2xl border border-dashed border-slate-300 bg-slate-50/80 px-4 py-6 text-center text-xs text-slate-500">
      {text}
    </div>
  );
}

function HouseholdContent() {
  const [loading, setLoading] = useState(true);
  const [saving, setSaving] = useState(false);
  const [openForm, setOpenForm] = useState<SectionKey | null>(null);
  const [error, setError] = useState<string | null>(null);

  const [configured, setConfigured] = useState(false);
  const [location, setLocation] = useState("");
  const [latitude, setLatitude] = useState<number | null>(null);
  const [longitude, setLongitude] = useState<number | null>(null);
  const [aqiStandard, setAqiStandard] = useState<AqiStandard>("indian_cpcb");
  const [householdSize, setHouseholdSize] = useState(2);
  const [budget, setBudget] = useState("moderate");
  const [outdoorHours, setOutdoorHours] = useState(2);
  const [notificationsEnabled, setNotificationsEnabled] = useState(true);

  const [cityResults, setCityResults] = useState<CitySearchResult[]>([]);
  const [searchingCities, setSearchingCities] = useState(false);

  const [members, setMembers] = useState<FamilyMember[]>([]);
  const [memberName, setMemberName] = useState("");
  const [memberAgeGroup, setMemberAgeGroup] = useState<AgeGroup>("adult");
  const [memberActivities, setMemberActivities] = useState("commute");
  const [memberWindow, setMemberWindow] = useState("");
  const [memberNotes, setMemberNotes] = useState("");

  const [rooms, setRooms] = useState<Room[]>([]);
  const [roomName, setRoomName] = useState("");
  const [roomType, setRoomType] = useState("bedroom");
  const [windowDirection, setWindowDirection] =
    useState<WindowDirection>("east");
  const [hasPurifier, setHasPurifier] = useState(false);
  const [hasExhaust, setHasExhaust] = useState(false);

  const [devices, setDevices] = useState<Device[]>([]);
  const [deviceType, setDeviceType] = useState<DeviceType>("air_purifier");
  const [deviceRoomId, setDeviceRoomId] = useState("");
  const [deviceBrandModel, setDeviceBrandModel] = useState("");
  const [deviceIntervalDays, setDeviceIntervalDays] = useState("");

  const loadAll = useCallback(async () => {
    try {
      const [bundle, roomList, deviceList] = await Promise.all([
        airvanaService.getOnboardingProfile(),
        airvanaService.listRooms(),
        airvanaService.listDevices(),
      ]);
      setConfigured(bundle.configured);
      setMembers(bundle.members);
      setRooms(roomList);
      setDevices(deviceList);
      if (bundle.household) {
        const h = bundle.household;
        setLocation(h.location);
        setLatitude(h.latitude);
        setLongitude(h.longitude);
        setAqiStandard(h.aqi_standard);
        setHouseholdSize(h.household_size);
        setBudget(h.preferences_json?.budget || "moderate");
        setOutdoorHours(h.preferences_json?.typical_outdoor_hours ?? 2);
        setNotificationsEnabled(
          h.preferences_json?.notifications_enabled ?? true
        );
      }
    } catch (err) {
      setError(
        err instanceof Error ? err.message : "Could not load your home setup."
      );
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    void loadAll();
  }, [loadAll]);

  const sectionReady: Record<SectionKey, boolean> = {
    location: configured,
    family: members.length > 0,
    rooms: rooms.length > 0,
    ventilation: devices.length > 0,
  };
  const readyCount = Object.values(sectionReady).filter(Boolean).length;

  const openSection = (key: SectionKey) => {
    setError(null);
    setCityResults([]);
    setOpenForm(key);
  };

  const closeForm = () => {
    setError(null);
    setCityResults([]);
    setOpenForm(null);
  };

  const handleCitySearch = async () => {
    if (location.trim().length < 2) return;
    setSearchingCities(true);
    try {
      const results = await airvanaService.searchCities(location.trim());
      setCityResults(results);
    } catch {
      setCityResults([]);
    } finally {
      setSearchingCities(false);
    }
  };

  const handleSaveHousehold = async (e: FormEvent) => {
    e.preventDefault();
    setSaving(true);
    setError(null);
    try {
      const saved = await airvanaService.saveHouseholdProfile({
        location: location.trim(),
        latitude,
        longitude,
        aqi_standard: aqiStandard,
        household_size: householdSize,
        preferences: {
          budget,
          language: "en",
          notifications_enabled: notificationsEnabled,
          typical_outdoor_hours: outdoorHours,
        },
      });
      setConfigured(true);
      setLocation(saved.location);
      setLatitude(saved.latitude);
      setLongitude(saved.longitude);
      closeForm();
    } catch (err) {
      setError(
        err instanceof Error
          ? err.message
          : "Unable to save household profile."
      );
    } finally {
      setSaving(false);
    }
  };

  const handleAddMember = async (e: FormEvent) => {
    e.preventDefault();
    if (!memberName.trim()) return;
    setError(null);
    try {
      const created = await airvanaService.addFamilyMember({
        display_name: memberName.trim(),
        age_group: memberAgeGroup,
        routine: {
          activities: memberActivities
            .split(",")
            .map((s) => s.trim())
            .filter(Boolean),
          outdoor_window: memberWindow.trim() || undefined,
        },
        considerations: {
          notes: memberNotes.trim() || undefined,
        },
      });
      setMembers((prev) => [...prev, created]);
      setMemberName("");
      setMemberWindow("");
      setMemberNotes("");
      closeForm();
    } catch (err) {
      setError(
        err instanceof Error ? err.message : "Could not add family member."
      );
    }
  };

  const handleDeleteMember = async (memberId: string) => {
    await airvanaService.deleteFamilyMember(memberId);
    setMembers((prev) => prev.filter((m) => m.id !== memberId));
  };

  const handleAddRoom = async (e: FormEvent) => {
    e.preventDefault();
    if (!roomName.trim()) return;
    setError(null);
    try {
      const created = await airvanaService.addRoom({
        name: roomName.trim(),
        room_type: roomType,
        details: {
          window_direction: windowDirection,
          has_purifier: hasPurifier,
          has_exhaust: hasExhaust,
        },
      });
      setRooms((prev) => [...prev, created]);
      setRoomName("");
      setHasPurifier(false);
      setHasExhaust(false);
      closeForm();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Could not add room.");
    }
  };

  const handleDeleteRoom = async (roomId: string) => {
    await airvanaService.deleteRoom(roomId);
    setRooms((prev) => prev.filter((r) => r.id !== roomId));
  };

  const handleAddDevice = async (e: FormEvent) => {
    e.preventDefault();
    setError(null);
    try {
      const created = await airvanaService.addDevice({
        room_id: deviceRoomId || null,
        device_type: deviceType,
        brand_model: deviceBrandModel.trim() || undefined,
        manufacturer_guidance: {
          recommended_interval_days: deviceIntervalDays
            ? Number(deviceIntervalDays)
            : null,
        },
      });
      setDevices((prev) => [...prev, created]);
      setDeviceBrandModel("");
      setDeviceIntervalDays("");
      closeForm();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Could not add device.");
    }
  };

  const handleDeleteDevice = async (deviceId: string) => {
    await airvanaService.deleteDevice(deviceId);
    setDevices((prev) => prev.filter((d) => d.id !== deviceId));
  };

  if (loading) {
    return (
      <div className="mx-auto max-w-5xl px-4 py-10 text-sm text-slate-500">
        Loading your home setup...
      </div>
    );
  }

  return (
    <div className="mx-auto max-w-6xl space-y-5 px-3 py-6 sm:space-y-6 sm:px-6 sm:py-8">
      <div className="flex flex-wrap items-end justify-between gap-4">
        <div>
          <p className="text-[11px] font-semibold uppercase tracking-[0.16em] text-emerald-600">
            Home setup
          </p>
          <h1 className="mt-1 text-2xl font-bold tracking-tight text-slate-900 sm:text-3xl">
            Make Airvana yours.
          </h1>
          <p className="mt-1.5 max-w-xl text-sm leading-relaxed text-slate-600">
            Four quick stages. Add what you know, skip the rest, and come back
            anytime.
          </p>
        </div>
        <div className="w-full max-w-xs">
          <div className="mb-1.5 flex items-center justify-between text-xs text-slate-600">
            <span className="font-medium">Setup progress</span>
            <span>{readyCount} of 4 ready</span>
          </div>
          <div className="h-1.5 overflow-hidden rounded-full bg-slate-200">
            <div
              className="h-full rounded-full bg-emerald-400 transition-all duration-300"
              style={{ width: `${readyCount * 25}%` }}
            />
          </div>
        </div>
      </div>

      <div className="overflow-hidden rounded-2xl bg-white p-2 shadow-sm ring-1 ring-slate-200">
        <div className="flex gap-1.5 overflow-x-auto">
          {SECTIONS.map((section, index) => {
            const Icon = section.icon;
            const active = openForm === section.key;
            const done = sectionReady[section.key];
            const disabled = section.key !== "location" && !configured;
            return (
              <button
                key={section.key}
                type="button"
                disabled={disabled}
                onClick={() => openSection(section.key)}
                className={`flex min-w-max flex-1 items-center gap-2 rounded-xl px-3 py-2 text-xs font-medium transition disabled:cursor-not-allowed disabled:opacity-50 ${
                  active
                    ? "bg-emerald-600 text-white"
                    : done
                      ? "bg-emerald-50 text-emerald-700"
                      : "text-slate-600 hover:bg-slate-50"
                }`}
              >
                <span
                  className={`flex h-6 w-6 shrink-0 items-center justify-center rounded-full text-[10px] font-semibold ${
                      active
                        ? "bg-white/20 text-white"
                        : done
                          ? "bg-emerald-500 text-white"
                          : "bg-slate-200 text-slate-600"
                  }`}
                >
                  {done ? <Check className="h-3.5 w-3.5" /> : index + 1}
                </span>
                {section.label}
                <Icon className="h-3.5 w-3.5 opacity-60" />
              </button>
            );
          })}
        </div>
      </div>

      {error && (
        <div className="rounded-xl border border-red-200 bg-red-50 px-4 py-3 text-sm text-red-700">
          {error}
        </div>
      )}

      <div className="grid gap-4 lg:grid-cols-12">
        <SectionCard
          icon={MapPin}
          step={1}
          title="Location"
          description="Where you are and which air-quality scale to use."
          ready={configured}
          actionLabel={configured ? "Edit location" : "Add location"}
          onAction={() => openSection("location")}
          showAction={openForm !== "location"}
          hero
          className="lg:col-span-7"
        >
          {openForm === "location" ? (
            <div className="rounded-2xl bg-white p-4 text-slate-900 shadow-lg shadow-emerald-900/10">
              <StageHeader
                title={configured ? "Edit location" : "Add location"}
                onBack={closeForm}
              />
              <form onSubmit={handleSaveHousehold} className="mt-3 grid gap-3">
                <div>
                  <label className="block text-xs font-medium text-slate-600">
                    City or location
                  </label>
                  <div className="mt-1 flex gap-2">
                    <input
                      type="text"
                      required
                      value={location}
                      onChange={(e) => {
                        setLocation(e.target.value);
                        setLatitude(null);
                        setLongitude(null);
                      }}
                      aria-label="City or location"
                      placeholder="e.g., Bengaluru, Delhi, London"
                      className={fieldClass}
                    />
                    <button
                      type="button"
                      aria-label={searchingCities ? "Searching cities" : "Find city"}
                      onClick={() => void handleCitySearch()}
                      disabled={searchingCities || location.trim().length < 2}
                      className="inline-flex shrink-0 items-center justify-center gap-1.5 rounded-xl border border-slate-300 bg-white px-3 text-xs font-medium text-slate-700 hover:bg-slate-50 disabled:opacity-50"
                    >
                      <Search className="h-4 w-4" />
                      <span className="hidden sm:inline">
                        {searchingCities ? "Searching..." : "Find city"}
                      </span>
                    </button>
                  </div>
                  {latitude !== null && longitude !== null && (
                    <p className="mt-1 flex items-center gap-1 text-xs text-emerald-700">
                      <MapPin className="h-3.5 w-3.5" />
                      Pinned ({latitude.toFixed(2)}, {longitude.toFixed(2)})
                    </p>
                  )}
                  {cityResults.length > 0 && (
                    <div className="mt-2 max-h-36 overflow-y-auto rounded-xl border border-slate-200 bg-slate-50">
                      {cityResults.map((c, idx) => (
                        <button
                          key={idx}
                          type="button"
                          onClick={() => {
                            setLocation(c.display_name);
                            setLatitude(c.latitude);
                            setLongitude(c.longitude);
                            setCityResults([]);
                          }}
                          className="flex w-full items-center justify-between gap-2 px-3 py-2 text-left text-xs hover:bg-emerald-50"
                        >
                          <span className="truncate font-medium text-slate-800">
                            {c.display_name}
                          </span>
                          <span className="shrink-0 text-slate-500">Select</span>
                        </button>
                      ))}
                    </div>
                  )}
                </div>

                <div className="grid gap-3 sm:grid-cols-2">
                  <div>
                    <label htmlFor="aqi-standard" className="block text-xs font-medium text-slate-600">
                      Air-quality scale
                    </label>
                    <select
                      id="aqi-standard"
                      value={aqiStandard}
                      onChange={(e) =>
                        setAqiStandard(e.target.value as AqiStandard)
                      }
                      className={`${fieldClass} mt-1`}
                    >
                      <option value="indian_cpcb">Indian AQI (CPCB)</option>
                      <option value="us_epa">US AQI (EPA)</option>
                    </select>
                  </div>
                  <div>
                    <label htmlFor="household-size" className="block text-xs font-medium text-slate-600">
                      Household size
                    </label>
                    <input
                      id="household-size"
                      type="number"
                      min={1}
                      max={30}
                      value={householdSize}
                      onChange={(e) =>
                        setHouseholdSize(Number(e.target.value) || 1)
                      }
                      className={`${fieldClass} mt-1`}
                    />
                  </div>
                  <div>
                    <label htmlFor="outdoor-hours" className="block text-xs font-medium text-slate-600">
                      Daily outdoor hours
                    </label>
                    <input
                      id="outdoor-hours"
                      type="number"
                      min={0}
                      max={24}
                      step={0.5}
                      value={outdoorHours}
                      onChange={(e) =>
                        setOutdoorHours(Number(e.target.value) || 0)
                      }
                      className={`${fieldClass} mt-1`}
                    />
                  </div>
                  <div>
                    <label htmlFor="improvement-budget" className="block text-xs font-medium text-slate-600">
                      Improvement budget
                    </label>
                    <select
                      id="improvement-budget"
                      value={budget}
                      onChange={(e) => setBudget(e.target.value)}
                      className={`${fieldClass} mt-1`}
                    >
                      <option value="low">Low-cost / DIY first</option>
                      <option value="moderate">Moderate</option>
                      <option value="flexible">Flexible</option>
                    </select>
                  </div>
                </div>

                <label className="inline-flex items-center gap-2 text-xs text-slate-700">
                  <input
                    type="checkbox"
                    checked={notificationsEnabled}
                    onChange={(e) => setNotificationsEnabled(e.target.checked)}
                    className="h-4 w-4 rounded border-slate-300 text-emerald-600"
                  />
                  Show maintenance due reminders
                </label>

                <div className="flex flex-col gap-2 sm:flex-row">
                  <button
                    type="submit"
                    disabled={saving}
                    className={primaryButtonClass}
                  >
                    {saving ? "Saving..." : "Save location"}
                  </button>
                  <button
                    type="button"
                    onClick={closeForm}
                    className={secondaryButtonClass}
                  >
                    Cancel
                  </button>
                </div>
              </form>
            </div>
          ) : (
            <div className="rounded-2xl bg-white/80 p-4 ring-1 ring-emerald-100">
              <div className="flex flex-wrap items-baseline justify-between gap-2">
                <p className="truncate text-lg font-semibold text-slate-900">
                  {location || "Location not set"}
                </p>
                <span className="rounded-full bg-emerald-50 px-2.5 py-1 text-[11px] font-medium text-emerald-700 ring-1 ring-emerald-100">
                  {aqiStandard === "indian_cpcb" ? "Indian CPCB" : "US EPA"}
                </span>
              </div>
              <div className="mt-4 grid gap-3 border-t border-slate-100 pt-3 text-xs text-slate-600 sm:grid-cols-3 sm:gap-0">
                <div className="sm:pr-3">
                  <p className="text-[10px] uppercase tracking-wide text-emerald-600">
                    Household
                  </p>
                  <p className="mt-0.5 font-medium text-slate-900">
                    {householdSize} people
                  </p>
                </div>
                <div className="sm:border-l sm:border-slate-100 sm:px-3">
                  <p className="text-[10px] uppercase tracking-wide text-emerald-600">
                    Outdoor time
                  </p>
                  <p className="mt-0.5 font-medium text-slate-900">
                    {outdoorHours} hrs/day
                  </p>
                </div>
                <div className="sm:border-l sm:border-slate-100 sm:pl-3">
                  <p className="text-[10px] uppercase tracking-wide text-emerald-600">
                    Reminders
                  </p>
                  <p className="mt-0.5 font-medium text-slate-900">
                    {notificationsEnabled ? "On" : "Off"}
                  </p>
                </div>
              </div>
              {latitude !== null && longitude !== null && (
                <p className="mt-3 text-[11px] text-slate-500">
                  Coordinates pinned ({latitude.toFixed(2)}, {longitude.toFixed(2)})
                </p>
              )}
            </div>
          )}
        </SectionCard>

        <SectionCard
          icon={Users}
          step={2}
          title="Family"
          description="People, routines, and sensitivities."
          ready={members.length > 0}
          actionLabel="Add member"
          onAction={() => openSection("family")}
          actionDisabled={!configured}
          showAction={openForm !== "family"}
          className="lg:col-span-5"
        >
          {openForm === "family" ? (
            <>
              <StageHeader title="Add family member" onBack={closeForm} />
              <form onSubmit={handleAddMember} className="mt-3 grid gap-3">
                <div className="grid gap-3 sm:grid-cols-2">
                  <input
                    type="text"
                    required
                    value={memberName}
                    onChange={(e) => setMemberName(e.target.value)}
                    aria-label="Member name or label"
                    placeholder="Name or label"
                    className={fieldClass}
                  />
                  <select
                    aria-label="Member age group"
                    value={memberAgeGroup}
                    onChange={(e) =>
                      setMemberAgeGroup(e.target.value as AgeGroup)
                    }
                    className={fieldClass}
                  >
                    <option value="infant">Infant</option>
                    <option value="child">Child</option>
                    <option value="teen">Teen</option>
                    <option value="adult">Adult</option>
                    <option value="senior">Older adult</option>
                  </select>
                  <input
                    type="text"
                    value={memberActivities}
                    onChange={(e) => setMemberActivities(e.target.value)}
                    aria-label="Member routines"
                    placeholder="Routines (commute, school, run)"
                    className={fieldClass}
                  />
                  <input
                    type="text"
                    value={memberWindow}
                    onChange={(e) => setMemberWindow(e.target.value)}
                    aria-label="Outdoor time window"
                    placeholder="Outdoor time (e.g., 7–8 AM)"
                    className={fieldClass}
                  />
                </div>
                <input
                  type="text"
                  value={memberNotes}
                  onChange={(e) => setMemberNotes(e.target.value)}
                  aria-label="Optional notes or sensitivities"
                  placeholder="Optional notes or sensitivities"
                  className={fieldClass}
                />
                <div className="flex flex-col gap-2 sm:flex-row">
                  <button type="submit" className={primaryButtonClass}>
                    <Plus className="h-4 w-4" />
                    Add member
                  </button>
                  <button
                    type="button"
                    onClick={closeForm}
                    className={secondaryButtonClass}
                  >
                    Cancel
                  </button>
                </div>
              </form>
            </>
          ) : members.length > 0 ? (
            <div className="divide-y divide-slate-100 rounded-2xl bg-slate-50/80 px-4">
              {members.map((m) => (
                <div
                  key={m.id}
                  className="flex items-start justify-between gap-3 py-3"
                >
                  <div className="min-w-0">
                    <p className="text-sm font-semibold text-slate-900">
                      {m.display_name}{" "}
                      <span className="text-xs font-normal text-slate-500">
                        · {m.age_group}
                      </span>
                    </p>
                    <p className="mt-0.5 break-words text-xs leading-relaxed text-slate-600">
                      {(m.routine_json?.activities || []).join(", ") || "No routine"}
                      {m.routine_json?.outdoor_window
                        ? ` · ${m.routine_json.outdoor_window}`
                        : ""}
                      {m.considerations_json?.notes
                        ? ` · ${m.considerations_json.notes}`
                        : ""}
                    </p>
                  </div>
                  <button
                    type="button"
                    onClick={() => handleDeleteMember(m.id)}
                    aria-label={`Remove ${m.display_name}`}
                    className="shrink-0 rounded-lg p-1.5 text-slate-400 hover:bg-red-50 hover:text-red-600"
                  >
                    <Trash2 className="h-4 w-4" />
                  </button>
                </div>
              ))}
            </div>
          ) : (
            <EmptyState
              text={
                configured
                  ? "No family members yet. Add someone to personalize guidance."
                  : "Save your location first to add family members."
              }
            />
          )}
        </SectionCard>

        <SectionCard
          icon={DoorOpen}
          step={3}
          title="Rooms"
          description="Your spaces and how they ventilate."
          ready={rooms.length > 0}
          actionLabel="Add room"
          onAction={() => openSection("rooms")}
          actionDisabled={!configured}
          showAction={openForm !== "rooms"}
          className="lg:col-span-5"
        >
          {openForm === "rooms" ? (
            <>
              <StageHeader title="Add room" onBack={closeForm} />
              <form onSubmit={handleAddRoom} className="mt-3 grid gap-3">
                <div className="grid gap-3 sm:grid-cols-2">
                  <input
                    type="text"
                    required
                    value={roomName}
                    onChange={(e) => setRoomName(e.target.value)}
                    aria-label="Room name"
                    placeholder="Room name"
                    className={fieldClass}
                  />
                  <select
                    aria-label="Room type"
                    value={roomType}
                    onChange={(e) => setRoomType(e.target.value)}
                    className={fieldClass}
                  >
                    <option value="bedroom">Bedroom</option>
                    <option value="living_room">Living Room</option>
                    <option value="kitchen">Kitchen</option>
                    <option value="study">Study</option>
                    <option value="balcony">Balcony</option>
                    <option value="other">Other</option>
                  </select>
                </div>
                <select
                  aria-label="Window direction"
                  value={windowDirection}
                  onChange={(e) =>
                    setWindowDirection(e.target.value as WindowDirection)
                  }
                  className={fieldClass}
                >
                  <option value="unknown">Window direction: Unknown</option>
                  <option value="north">North-facing</option>
                  <option value="south">South-facing</option>
                  <option value="east">East-facing</option>
                  <option value="west">West-facing</option>
                </select>
                <div className="flex flex-wrap gap-4 text-xs text-slate-700">
                  <label className="inline-flex items-center gap-1.5">
                    <input
                      type="checkbox"
                      checked={hasPurifier}
                      onChange={(e) => setHasPurifier(e.target.checked)}
                      className="h-4 w-4 rounded border-slate-300 text-emerald-600"
                    />
                    Air purifier
                  </label>
                  <label className="inline-flex items-center gap-1.5">
                    <input
                      type="checkbox"
                      checked={hasExhaust}
                      onChange={(e) => setHasExhaust(e.target.checked)}
                      className="h-4 w-4 rounded border-slate-300 text-emerald-600"
                    />
                    Exhaust fan
                  </label>
                </div>
                <div className="flex flex-col gap-2 sm:flex-row">
                  <button type="submit" className={primaryButtonClass}>
                    <Plus className="h-4 w-4" />
                    Add room
                  </button>
                  <button
                    type="button"
                    onClick={closeForm}
                    className={secondaryButtonClass}
                  >
                    Cancel
                  </button>
                </div>
              </form>
            </>
          ) : rooms.length > 0 ? (
            <div className="divide-y divide-slate-100 rounded-2xl bg-slate-50/80 px-4">
              {rooms.map((r) => (
                <div
                  key={r.id}
                  className="flex items-start justify-between gap-3 py-3"
                >
                  <div className="min-w-0">
                    <p className="text-sm font-semibold text-slate-900">
                      {r.name}
                    </p>
                    <p className="mt-0.5 break-words text-xs text-slate-600">
                      {r.room_type.replace("_", " ")} · Window:{" "}
                      {r.confirmed_details_json?.window_direction || "unknown"}
                      {r.confirmed_details_json?.has_purifier
                        ? " · Purifier"
                        : ""}
                      {r.confirmed_details_json?.has_exhaust
                        ? " · Exhaust"
                        : ""}
                    </p>
                  </div>
                  <button
                    type="button"
                    onClick={() => handleDeleteRoom(r.id)}
                    aria-label={`Remove ${r.name}`}
                    className="shrink-0 rounded-lg p-1.5 text-slate-400 hover:bg-red-50 hover:text-red-600"
                  >
                    <Trash2 className="h-4 w-4" />
                  </button>
                </div>
              ))}
            </div>
          ) : (
            <EmptyState
              text={
                configured
                  ? "No rooms yet. Add a room to organize devices and reminders."
                  : "Save your location first to add rooms."
              }
            />
          )}
        </SectionCard>

        <SectionCard
          icon={Wind}
          step={4}
          title="Ventilation"
          description="Purifiers, fans, chimneys, and filter intervals."
          ready={devices.length > 0}
          actionLabel="Add appliance"
          onAction={() => openSection("ventilation")}
          actionDisabled={!configured}
          showAction={openForm !== "ventilation"}
          className="lg:col-span-7"
        >
          {openForm === "ventilation" ? (
            <>
              <StageHeader title="Add appliance" onBack={closeForm} />
              <form onSubmit={handleAddDevice} className="mt-3 grid gap-3">
                <div className="grid gap-3 sm:grid-cols-2">
                  <select
                    aria-label="Appliance type"
                    value={deviceType}
                    onChange={(e) => setDeviceType(e.target.value as DeviceType)}
                    className={fieldClass}
                  >
                    <option value="air_purifier">Air purifier</option>
                    <option value="kitchen_chimney">Kitchen chimney</option>
                    <option value="ac">Air conditioner</option>
                    <option value="exhaust_fan">Exhaust fan</option>
                    <option value="humidifier">Humidifier</option>
                  </select>
                  <select
                    aria-label="Appliance room"
                    value={deviceRoomId}
                    onChange={(e) => setDeviceRoomId(e.target.value)}
                    className={fieldClass}
                  >
                    <option value="">Whole home / unassigned</option>
                    {rooms.map((r) => (
                      <option key={r.id} value={r.id}>
                        {r.name}
                      </option>
                    ))}
                  </select>
                  <input
                    type="text"
                    value={deviceBrandModel}
                    onChange={(e) => setDeviceBrandModel(e.target.value)}
                    aria-label="Appliance brand and model"
                    placeholder="Brand & model (optional)"
                    className={fieldClass}
                  />
                  <input
                    type="number"
                    min={1}
                    max={1095}
                    value={deviceIntervalDays}
                    onChange={(e) => setDeviceIntervalDays(e.target.value)}
                    aria-label="Filter or cleaning interval in days"
                    placeholder="Filter/clean days (optional)"
                    className={fieldClass}
                  />
                </div>
                <div className="flex flex-col gap-2 sm:flex-row">
                  <button type="submit" className={primaryButtonClass}>
                    <Plus className="h-4 w-4" />
                    Add appliance
                  </button>
                  <button
                    type="button"
                    onClick={closeForm}
                    className={secondaryButtonClass}
                  >
                    Cancel
                  </button>
                </div>
              </form>
            </>
          ) : devices.length > 0 ? (
            <div className="divide-y divide-slate-100 rounded-2xl bg-slate-50/80 px-4">
              {devices.map((d) => {
                const room = rooms.find((r) => r.id === d.room_id);
                return (
                  <div
                    key={d.id}
                    className="flex items-start justify-between gap-3 py-3"
                  >
                    <div className="min-w-0">
                      <p className="text-sm font-semibold capitalize text-slate-900">
                        {d.device_type.replace("_", " ")}
                        {d.brand_model ? ` — ${d.brand_model}` : ""}
                      </p>
                      <p className="mt-0.5 text-xs text-slate-600">
                        {room ? room.name : "Unassigned"}
                        {d.manufacturer_guidance_json?.recommended_interval_days
                          ? ` · Every ${d.manufacturer_guidance_json.recommended_interval_days} days`
                          : ""}
                      </p>
                    </div>
                    <button
                      type="button"
                      onClick={() => handleDeleteDevice(d.id)}
                      aria-label={`Remove ${d.device_type.replace("_", " ")}`}
                      className="shrink-0 rounded-lg p-1.5 text-slate-400 hover:bg-red-50 hover:text-red-600"
                    >
                      <Trash2 className="h-4 w-4" />
                    </button>
                  </div>
                );
              })}
            </div>
          ) : (
            <EmptyState
              text={
                configured
                  ? "No appliances yet. Add purifiers, fans, or chimneys here."
                  : "Save your location first to add appliances."
              }
            />
          )}
        </SectionCard>
      </div>
    </div>
  );
}

export default function HouseholdPage() {
  return (
    <ProtectedRoute>
      <HouseholdContent />
    </ProtectedRoute>
  );
}
