export type Role = "driver" | "admin";

export interface DriverProfile {
  license_number?: string;
  carrier_name?: string;
  main_office_address?: string;
  home_terminal_address?: string;
  truck_number?: string;
  trailer_number?: string;
  cycle_rule?: "70/8" | "60/7";
}

export interface User {
  id: number;
  username: string;
  email: string;
  first_name: string;
  last_name: string;
  role: Role;
  profile?: DriverProfile;
}

export interface Stop {
  type: "current" | "pickup" | "dropoff" | "fuel" | "rest";
  label: string;
  lat: number;
  lng: number;
  time?: string;
  duration_hours?: number;
}

export interface Trip {
  id: number;
  driver: number;
  driver_name: string;
  current_location: string;
  pickup_location: string;
  dropoff_location: string;
  current_cycle_used_hrs: number;
  current_lat: number | null;
  current_lng: number | null;
  pickup_lat: number | null;
  pickup_lng: number | null;
  dropoff_lat: number | null;
  dropoff_lng: number | null;
  route_geometry: [number, number][] | null;
  total_distance_miles: number | null;
  total_drive_duration_hours: number | null;
  route_is_approximate: boolean;
  stops: Stop[];
  status: "pending" | "scheduled" | "failed";
  error_message: string;
  created_at: string;
  daily_log_ids: number[];
}

export interface DailySegment {
  status: "OFF_DUTY" | "SLEEPER_BERTH" | "DRIVING" | "ON_DUTY_NOT_DRIVING";
  start: string;
  end: string;
  start_hour: number;
  end_hour: number;
  hours: number;
  label: string;
}

export interface DailyLog {
  id: number;
  trip: number;
  date: string;
  day_index: number;
  segments: DailySegment[];
  totals: Record<string, number>;
  remarks: { time: string; label: string; status: string }[];
  total_miles_today: number;
  cycle_used_at_end: number;
  svg: string;
}
