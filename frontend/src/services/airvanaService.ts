import { apiRequest } from "@/services/apiClient";
import type {
  AgeGroup,
  AqiOverview,
  AqiStandard,
  CitySearchResult,
  DailyPlan,
  DailyPlanToday,
  Device,
  DeviceType,
  FamilyMember,
  HomeScan,
  Household,
  HouseholdPreferences,
  MaintenanceDefaultItem,
  MaintenanceHistoryItem,
  MaintenanceListResponse,
  MaintenanceSuggestionResponse,
  MaintenanceTask,
  MaskAdvice,
  OnboardingBundle,
  PlantRecord,
  PlantSuggestionResponse,
  Room,
  WindowDirection,
} from "@/types/airvana";

export function localDateString(): string {
  const now = new Date();
  return new Date(now.getTime() - now.getTimezoneOffset() * 60_000)
    .toISOString()
    .slice(0, 10);
}

export const airvanaService = {
  // Onboarding & Household
  getOnboardingProfile(): Promise<OnboardingBundle> {
    return apiRequest<OnboardingBundle>("/api/onboarding/profile");
  },

  saveHouseholdProfile(payload: {
    location: string;
    latitude?: number | null;
    longitude?: number | null;
    aqi_standard: AqiStandard;
    household_size: number;
    preferences: HouseholdPreferences;
  }): Promise<Household> {
    return apiRequest<Household>("/api/onboarding/profile", {
      method: "PUT",
      body: JSON.stringify(payload),
    });
  },

  searchCities(query: string): Promise<CitySearchResult[]> {
    return apiRequest<CitySearchResult[]>(
      `/api/onboarding/cities?q=${encodeURIComponent(query)}`
    );
  },

  addFamilyMember(payload: {
    display_name: string;
    age_group: AgeGroup;
    routine: { activities: string[]; outdoor_window?: string; notes?: string };
    considerations: { notes?: string };
  }): Promise<FamilyMember> {
    return apiRequest<FamilyMember>("/api/onboarding/members", {
      method: "POST",
      body: JSON.stringify(payload),
    });
  },

  deleteFamilyMember(memberId: string): Promise<void> {
    return apiRequest<void>(`/api/onboarding/members/${memberId}`, {
      method: "DELETE",
    });
  },

  // Rooms & Devices
  listRooms(): Promise<Room[]> {
    return apiRequest<Room[]>("/api/rooms");
  },

  addRoom(payload: {
    name: string;
    room_type: string;
    details: {
      window_direction: WindowDirection;
      has_purifier: boolean;
      has_exhaust: boolean;
      notes?: string;
    };
  }): Promise<Room> {
    return apiRequest<Room>("/api/rooms", {
      method: "POST",
      body: JSON.stringify(payload),
    });
  },

  deleteRoom(roomId: string): Promise<void> {
    return apiRequest<void>(`/api/rooms/${roomId}`, { method: "DELETE" });
  },

  listDevices(): Promise<Device[]> {
    return apiRequest<Device[]>("/api/rooms/devices");
  },

  addDevice(payload: {
    room_id?: string | null;
    device_type: DeviceType;
    brand_model?: string;
    manufacturer_guidance: {
      recommended_interval_days?: number | null;
      notes?: string;
    };
  }): Promise<Device> {
    return apiRequest<Device>("/api/rooms/devices", {
      method: "POST",
      body: JSON.stringify(payload),
    });
  },

  deleteDevice(deviceId: string): Promise<void> {
    return apiRequest<void>(`/api/rooms/devices/${deviceId}`, {
      method: "DELETE",
    });
  },

  analyzeHomeScan(file: File, roomHint?: string): Promise<HomeScan> {
    const body = new FormData();
    body.append("file", file);
    if (roomHint?.trim()) {
      body.append("room_hint", roomHint.trim());
    }
    return apiRequest<HomeScan>("/api/home-scan/analyze", {
      method: "POST",
      body,
    });
  },

  listHomeScans(): Promise<HomeScan[]> {
    return apiRequest<HomeScan[]>("/api/home-scan");
  },

  listPlantRecords(): Promise<PlantRecord[]> {
    return apiRequest<PlantRecord[]>("/api/plants/records");
  },

  createPlantRecord(payload: {
    room_id?: string | null;
    name: string;
    species?: string | null;
    light_level: "low" | "indirect" | "bright";
    last_watered?: string | null;
    next_review?: string | null;
    notes?: string | null;
  }): Promise<PlantRecord> {
    return apiRequest<PlantRecord>("/api/plants/records", {
      method: "POST",
      body: JSON.stringify(payload),
    });
  },

  updatePlantRecord(
    recordId: string,
    payload: {
      room_id?: string | null;
      name?: string;
      species?: string | null;
      light_level?: "low" | "indirect" | "bright";
      last_watered?: string | null;
      next_review?: string | null;
      notes?: string | null;
    }
  ): Promise<PlantRecord> {
    return apiRequest<PlantRecord>(`/api/plants/records/${recordId}`, {
      method: "PATCH",
      body: JSON.stringify(payload),
    });
  },

  deletePlantRecord(recordId: string): Promise<void> {
    return apiRequest<void>(`/api/plants/records/${recordId}`, {
      method: "DELETE",
    });
  },

  // Air Quality & Weather
  getLatestAqi(): Promise<AqiOverview> {
    return apiRequest<AqiOverview>("/api/aqi/latest");
  },

  refreshAqi(force = false): Promise<AqiOverview> {
    return apiRequest<AqiOverview>(`/api/aqi/refresh?force=${force}`, {
      method: "POST",
    });
  },

  switchAqiStandard(aqiStandard: AqiStandard): Promise<AqiOverview> {
    return apiRequest<AqiOverview>("/api/aqi/standard", {
      method: "PATCH",
      body: JSON.stringify({ aqi_standard: aqiStandard }),
    });
  },

  // Maintenance
  getMaintenanceDefaults(): Promise<MaintenanceDefaultItem[]> {
    return apiRequest<MaintenanceDefaultItem[]>("/api/maintenance/defaults");
  },

  listMaintenanceTasks(
    statusFilter?: string
  ): Promise<MaintenanceListResponse> {
    const query = statusFilter
      ? `?status=${encodeURIComponent(statusFilter)}`
      : "";
    return apiRequest<MaintenanceListResponse>(`/api/maintenance${query}`);
  },

  suggestMaintenanceTasks(text: string): Promise<MaintenanceSuggestionResponse> {
    return apiRequest<MaintenanceSuggestionResponse>("/api/maintenance/suggest", {
      method: "POST",
      body: JSON.stringify({ text }),
    });
  },

  suggestPlantCare(question: string): Promise<PlantSuggestionResponse> {
    return apiRequest<PlantSuggestionResponse>("/api/plants/suggest", {
      method: "POST",
      body: JSON.stringify({ question }),
    });
  },

  createMaintenanceTask(payload: {
    task_type: string;
    title?: string;
    room_id?: string | null;
    device_id?: string | null;
    interval_days?: number;
    last_completed_at?: string;
    notes?: string;
  }): Promise<MaintenanceTask> {
    return apiRequest<MaintenanceTask>("/api/maintenance", {
      method: "POST",
      body: JSON.stringify(payload),
    });
  },

  updateMaintenanceTask(
    taskId: string,
    payload: {
      title?: string;
      interval_days?: number;
      last_completed_at?: string;
      notes?: string;
    }
  ): Promise<MaintenanceTask> {
    return apiRequest<MaintenanceTask>(`/api/maintenance/${taskId}`, {
      method: "PATCH",
      body: JSON.stringify(payload),
    });
  },

  completeMaintenanceTask(
    taskId: string,
    notes?: string
  ): Promise<MaintenanceTask> {
    return apiRequest<MaintenanceTask>(`/api/maintenance/${taskId}/complete`, {
      method: "POST",
      body: JSON.stringify({ notes: notes || undefined }),
    });
  },

  deleteMaintenanceTask(taskId: string): Promise<void> {
    return apiRequest<void>(`/api/maintenance/${taskId}`, { method: "DELETE" });
  },

  listMaintenanceHistory(): Promise<MaintenanceHistoryItem[]> {
    return apiRequest<MaintenanceHistoryItem[]>("/api/maintenance/history");
  },

  // Mask Advisor
  getMaskAdvice(
    activity: "commute" | "exercise" | "errands",
    hasFacialHair: boolean
  ): Promise<MaskAdvice> {
    return apiRequest<MaskAdvice>(
      `/api/masks/advice?activity=${encodeURIComponent(activity)}&has_facial_hair=${hasFacialHair}`
    );
  },

  getTodayPlan(date = localDateString()): Promise<DailyPlanToday> {
    return apiRequest<DailyPlanToday>(
      `/api/plans/today?date=${encodeURIComponent(date)}`
    );
  },

  generateDailyPlan(date = localDateString()): Promise<DailyPlan> {
    return apiRequest<DailyPlan>("/api/plans/generate", {
      method: "POST",
      body: JSON.stringify({ date }),
    });
  },
};
