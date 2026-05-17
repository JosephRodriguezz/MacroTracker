export type HealthStatus = "ok";

export interface HealthResponse {
  status: HealthStatus;
  database: HealthStatus;
}

export type SourceType =
  | "verified_official"
  | "scraped_official"
  | "estimated"
  | "user_submitted"
  | "unknown";

export type ReviewStatus = "pending" | "approved" | "rejected" | "needs_changes";

export type AdminActionType = "edit" | "approve" | "reject";

export type UserReportStatus = "open" | "reviewed" | "resolved" | "dismissed";

export type UserReportType = "incorrect_calories" | "incorrect_macros" | "other";

export interface RestaurantSourceMetadata {
  confidence_score: string | number;
  source_types: SourceType[];
  source_urls: string[];
}

export interface RestaurantSummary {
  id: string;
  name: string;
  normalized_name: string;
  cuisine_type: string | null;
  website_url: string | null;
  yelp_id: string | null;
  google_place_id: string | null;
  osm_id: string | null;
  confidence_score: string | number;
  metadata: RestaurantSourceMetadata;
  location_count: number;
  created_at: string;
  updated_at: string;
}

export type RestaurantDetail = RestaurantSummary;

export interface RestaurantLocation {
  id: string;
  restaurant_id: string;
  address: string;
  city: string;
  state: string;
  zip_code: string | null;
  latitude: string | number | null;
  longitude: string | number | null;
  phone: string | null;
  hours_json: Record<string, unknown> | null;
  created_at: string;
  updated_at: string;
}

export interface RestaurantSearchResponse {
  items: RestaurantSummary[];
  total: number;
  page: number;
  page_size: number;
  pages: number;
}

export interface MenuItemNutritionSummary {
  has_nutrition: boolean;
  calories: number | null;
  is_estimated: boolean | null;
  source_type: SourceType;
  source_url: string | null;
}

export interface MenuItem {
  id: string;
  restaurant_id: string;
  restaurant_name?: string | null;
  name: string;
  normalized_name: string;
  description: string | null;
  category: string | null;
  price_cents: number | null;
  source_type: SourceType;
  source_url: string | null;
  confidence_score: string | number;
  is_active: boolean;
  nutrition_summary: MenuItemNutritionSummary;
  created_at: string;
  updated_at: string;
}

export interface NutritionDisplayMetadata {
  source_type: SourceType;
  is_estimated: boolean;
  label: string;
  warning: string | null;
  source_url: string | null;
  confidence_score: string | number;
}

export interface NutritionFact {
  id: string;
  menu_item_id: string;
  serving_size: string | null;
  calories: number | null;
  protein_g: string | number | null;
  carbs_g: string | number | null;
  fat_g: string | number | null;
  saturated_fat_g: string | number | null;
  trans_fat_g: string | number | null;
  fiber_g: string | number | null;
  sugar_g: string | number | null;
  sodium_mg: string | number | null;
  cholesterol_mg: string | number | null;
  is_estimated: boolean;
  source_url: string | null;
  verified_at: string | null;
  metadata: NutritionDisplayMetadata;
  created_at: string;
  updated_at: string;
}

export interface FoodLogTotals {
  calories: string | number;
  protein_g: string | number;
  carbs_g: string | number;
  fat_g: string | number;
  sodium_mg: string | number;
  fiber_g: string | number;
}

export interface FoodLogItem {
  id: string;
  food_log_id: string;
  menu_item_id: string;
  menu_item_name: string;
  restaurant_id: string | null;
  category: string | null;
  quantity: string | number;
  totals: FoodLogTotals;
  has_nutrition: boolean;
  source_type: SourceType | null;
  created_at: string;
  updated_at: string;
}

export interface FoodLogDay {
  id: string;
  log_date: string;
  totals: FoodLogTotals;
  items: FoodLogItem[];
  created_at: string;
  updated_at: string;
}

export interface SourcePage {
  id: string;
  restaurant_id: string | null;
  url: string;
  title: string | null;
  source_type: SourceType;
  content_hash: string | null;
  raw_content: string | null;
  fetched_at: string | null;
  created_at: string;
  updated_at: string;
}

export interface AdminActionLog {
  id: string;
  review_queue_item_id: string;
  admin_user_id: string | null;
  action: AdminActionType;
  notes: string | null;
  payload: Record<string, unknown> | null;
  created_at: string;
  updated_at: string;
}

export interface ReviewQueueNutrition {
  serving_size?: string | null;
  calories?: number | null;
  protein_g?: string | number | null;
  carbs_g?: string | number | null;
  fat_g?: string | number | null;
  saturated_fat_g?: string | number | null;
  trans_fat_g?: string | number | null;
  fiber_g?: string | number | null;
  sugar_g?: string | number | null;
  sodium_mg?: string | number | null;
  cholesterol_mg?: string | number | null;
  is_estimated?: boolean;
  source_url?: string | null;
}

export interface AdminReviewItem {
  id: string;
  source_page_id: string | null;
  scrape_job_id: string | null;
  menu_item_id: string | null;
  proposed_name: string | null;
  proposed_nutrition_json: ReviewQueueNutrition | null;
  raw_payload: Record<string, unknown> | null;
  source_type: SourceType;
  status: ReviewStatus;
  reviewer_user_id: string | null;
  reviewed_at: string | null;
  decision_notes: string | null;
  source_page: SourcePage | null;
  action_logs: AdminActionLog[];
  source_url: string | null;
  raw_source_text: string | null;
  extraction_confidence: string | number | null;
  restaurant_name: string | null;
  created_at: string;
  updated_at: string;
}

export interface AdminReviewQueueResponse {
  items: AdminReviewItem[];
  total: number;
  page: number;
  page_size: number;
  pages: number;
}

export interface AdminReviewDecisionPayload {
  proposed_name: string;
  category: string | null;
  description: string | null;
  price_cents: number | null;
  source_type: SourceType;
  confidence_score: string | number | null;
  proposed_nutrition: ReviewQueueNutrition;
  decision_notes: string | null;
  admin_user_id?: string | null;
}

export interface UserReport {
  id: string;
  user_id: string | null;
  menu_item_id: string;
  report_type: UserReportType | string;
  status: UserReportStatus;
  notes: string | null;
  menu_item_name: string;
  restaurant_name: string | null;
  current_calories: number | null;
  current_protein_g: string | number | null;
  current_carbs_g: string | number | null;
  current_fat_g: string | number | null;
  source_type: SourceType;
  created_at: string;
  updated_at: string;
}

export interface UserReportCreatePayload {
  report_type: UserReportType;
  notes: string | null;
}

export interface UserReportStatusUpdatePayload {
  status: UserReportStatus;
  notes: string | null;
}

export interface UserReportListResponse {
  items: UserReport[];
  total: number;
  page: number;
  page_size: number;
  pages: number;
}
