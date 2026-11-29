export type AqiStandard = "indian_cpcb" | "us_epa";
export type AgeGroup = "infant" | "child" | "teen" | "adult" | "senior";
export type WindowDirection = "north" | "south" | "east" | "west" | "unknown";
export type DeviceType =
  | "air_purifier"
  | "kitchen_chimney"
  | "ac"
  | "exhaust_fan"
  | "humidifier";

export interface HouseholdPreferences {
  budget: string;
  language: string;
  notifications_enabled: boolean;
  typical_outdoor_hours: number;
}

export interface Household {
  id: string;
  owner_user_id: string;
  location: string;
  latitude: number | null;
  longitude: number | null;
  aqi_standard: AqiStandard;
  household_size: number;
  preferences_json: HouseholdPreferences;
  created_at: string;
  updated_at: string;
}

export interface FamilyMember {
  id: string;
  household_id: string;
  display_name: string;
  age_group: AgeGroup;
  routine_json: {
    activities?: string[];
    outdoor_window?: string | null;
    notes?: string | null;
  };
  considerations_json: {
    notes?: string | null;
  };
  created_at: string;
  updated_at: string;
}

export interface OnboardingBundle {
  configured: boolean;
  household: Household | null;
  members: FamilyMember[];
}

export interface CitySearchResult {
  name: string;
  admin1: string | null;
  country: string | null;
  latitude: number;
  longitude: number;
  display_name: string;
}

export interface Room {
  id: string;
  household_id: string;
  name: string;
  room_type: string;
  confirmed_details_json: {
    window_direction?: WindowDirection;
    has_purifier?: boolean;
    has_exhaust?: boolean;
    notes?: string | null;
  };
  created_at: string;
  updated_at: string;
}

export interface Device {
  id: string;
  household_id: string;
  room_id: string | null;
  device_type: DeviceType;
  brand_model: string | null;
  manufacturer_guidance_json: {
    recommended_interval_days?: number | null;
    notes?: string | null;
  };
  created_at: string;
  updated_at: string;
}

export interface RoomObservation {
  label: string;
  value: string;
  confidence: number;
}

export interface HomeScan {
  id: string;
  household_id: string;
  room_label: string;
  observations: RoomObservation[];
  needs_confirmation: string[];
  source: "gemini" | "fallback";
  image_retained: boolean;
  created_at: string;
}

export interface PlantRecord {
  id: string;
  household_id: string;
  room_id: string | null;
  name: string;
  species: string | null;
  light_level: "low" | "indirect" | "bright";
  last_watered: string | null;
  next_review: string | null;
  notes: string | null;
  created_at: string;
  updated_at: string;
}

export interface AqiSnapshot {
  id: string;
  household_id: string;
  aqi_value: number;
  aqi_standard: AqiStandard;
  category: string;
  main_pollutant: string;
  pollutants_json: Record<string, number | null>;
  weather_json: {
    temperature_c?: number | null;
    humidity_pct?: number | null;
    wind_kmh?: number | null;
    precipitation_mm?: number | null;
    weather_code?: number | null;
  };
  forecast_json: Array<{
    time: string;
    aqi: number;
    category: string;
  }>;
  source: string;
  observed_at: string;
  fetched_at: string;
  change_from_previous: number | null;
  is_material_change: boolean;
}

export interface BestOutdoorWindow {
  start_time: string;
  end_time: string;
  estimated_aqi: number;
  category: string;
}

export interface AqiOverview {
  configured: boolean;
  location: string | null;
  aqi_standard: AqiStandard;
  aqi_standard_label: string;
  explanation: string | null;
  best_outdoor_windows: BestOutdoorWindow[];
  snapshot: AqiSnapshot | null;
  stale_notice: string | null;
}

export interface MaintenanceDefaultItem {
  task_type: string;
  label: string;
  default_interval_days: number;
  guidance: string;
}

export interface MaintenanceSuggestion {
  task_type: string;
  title: string;
  interval_days: number;
  notes: string | null;
  room_id: string | null;
  device_id: string | null;
  reason: string | null;
}

export interface MaintenanceSuggestionResponse {
  suggestions: MaintenanceSuggestion[];
  provider: "gemini" | "fallback";
  notice: string | null;
}

export interface PlantTaskSuggestion {
  task_type: string;
  title: string;
  interval_days: number;
  notes: string;
}

export interface PlantSuggestionResponse {
  answer: string;
  provider: "gemini" | "fallback";
  notice: string | null;
  task_suggestion: PlantTaskSuggestion | null;
}

export interface MaintenanceTask {
  id: string;
  household_id: string;
  room_id: string | null;
  device_id: string | null;
  task_type: string;
  title: string;
  last_completed_at: string;
  interval_days: number;
  next_due_at: string;
  status: "overdue" | "due" | "upcoming";
  notes: string | null;
  is_active: boolean;
  created_at: string;
  updated_at: string;
}

export interface MaintenanceListResponse {
  tasks: MaintenanceTask[];
  overdue_count: number;
  due_count: number;
  upcoming_count: number;
}

export interface MaintenanceHistoryItem {
  id: string;
  task_id: string;
  household_id: string;
  completed_at: string;
  notes: string | null;
  created_at: string;
}

export interface MaskAdvice {
  activity: string;
  has_facial_hair: boolean;
  primary_concern_type: string;
  main_pollutant: string | null;
  aqi_value: number | null;
  aqi_standard: string | null;
  aqi_standard_label: string | null;
  category: string | null;
  source: string | null;
  observed_at: string | null;
  headline: string;
  summary: string;
  recommended_options: string[];
  fit_and_use_checklist: Array<{ title: string; detail: string }>;
  limitations_and_safety: string[];
  medical_disclaimer: string;
}

export type DailyPlanPriority = "high" | "normal" | "low";
export type DailyPlanCategory =
  | "air_quality"
  | "outdoor_activity"
  | "mask_guidance"
  | "ventilation"
  | "maintenance"
  | "household_routine";
export type DailyPlanSource =
  | "live_aqi"
  | "saved_profile"
  | "maintenance_calendar"
  | "user_observation"
  | "estimate";

export interface DailyPlanRecommendation {
  category: DailyPlanCategory;
  priority: DailyPlanPriority;
  action: string;
  reason: string;
  source: DailyPlanSource;
}

export interface DailyPlan {
  id: string;
  household_id: string;
  plan_date: string;
  summary: string;
  recommendations: DailyPlanRecommendation[];
  provider: "gemini" | "fallback" | string;
  notice: string | null;
  stale_notice: string | null;
  context_version: string | null;
  trigger_reason: string;
  created_at: string;
  updated_at: string;
}

export interface DailyPlanToday {
  configured: boolean;
  plan: DailyPlan | null;
}
