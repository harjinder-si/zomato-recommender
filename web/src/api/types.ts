export type BudgetBand = "low" | "medium" | "high";

export type RecommendationMode = "ai" | "fallback" | "empty";

export interface UserPreferences {
  location: string;
  budget: BudgetBand;
  cuisine?: string;
  min_rating: number;
  additional_preferences?: string;
  top_k?: number;
}

export interface RankedRecommendation {
  id: string;
  name: string;
  location: string;
  cuisines: string[];
  rating: number | null;
  cost_for_two: number | null;
  budget_band: BudgetBand | null;
  rank: number;
  explanation: string | null;
}

export interface RecommendationResult {
  mode: RecommendationMode;
  preferences: UserPreferences;
  total_matches: number;
  returned: number;
  top_k: number;
  recommendations: RankedRecommendation[];
  summary: string | null;
  message: string | null;
}

export interface HealthResponse {
  status: string;
  phase: number;
  llm_enabled: boolean;
  llm_provider: string | null;
  llm_model: string | null;
  llm_api_key_set: boolean;
  default_top_k: number;
  max_candidates: number;
}

export interface MetaResponse {
  locations: string[];
}

export type LlmStatus =
  | { kind: "loading"; label: string }
  | { kind: "on"; label: string }
  | { kind: "off"; label: string };
