export interface LostFoundItem {
  id: number;
  item_code: string;
  item_type: "lost" | "found";
  title: string;
  category: string;
  brand: string;
  color: string;
  description: string;
  location_name: string;
  latitude: number;
  longitude: number;
  event_timestamp: string;
  image_url: string;
  image_signature?: {
    ahash?: string;
    dhash?: string;
    mean_rgb?: number[];
    dominant_color?: string;
  };
  has_secret_clues?: boolean;
  reporter_name: string;
  reporter_email: string;
  status: string;
  created_at: string;
}

export interface MatchRecord {
  id: number;
  match_code: string;
  lost_item_id: number;
  found_item_id: number;
  image_similarity: number;
  text_similarity: number;
  location_score: number;
  timestamp_score: number;
  overall_score: number;
  status: "suggested" | "verifying" | "verified" | "rejected" | "recovered";
  explanation: string;
  lost_code: string;
  lost_title: string;
  lost_location: string;
  lost_image: string;
  lost_rgb?: number[];
  lost_dominant_color?: string;
  owner_name: string;
  lost_time: string;
  found_code: string;
  found_title: string;
  found_location: string;
  found_image: string;
  found_rgb?: number[];
  found_dominant_color?: string;
  finder_name: string;
  found_time: string;
  distance_km?: number;
  shared_keywords?: string[];
  has_demo_hint?: boolean;
  questions?: string[];
  answers?: string[];
  verification_score?: number;
  verdict?: string;
  ai_reasoning?: string;
  pickup_code?: string;
  handoff_location?: string;
  handoff_status?: string;
}

export interface AgentLog {
  id: number;
  workflow_run_id: string;
  agent_name: string;
  agent_role: string;
  status: string;
  summary: string;
  duration_ms: number;
  created_at: string;
}

export interface NotificationRecord {
  id: number;
  recipient_email: string;
  category: string;
  severity: string;
  title: string;
  message: string;
  match_id: number | null;
  is_read: number;
  created_at: string;
}
