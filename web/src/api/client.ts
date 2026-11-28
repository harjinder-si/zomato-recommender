import type {
  HealthResponse,
  MetaResponse,
  RecommendationResult,
  UserPreferences,
} from "./types";

/** Empty in local dev (Vite proxy); Railway URL in production builds. */
const API_BASE = String(import.meta.env.VITE_API_BASE_URL ?? "").replace(/\/$/, "");

function apiUrl(path: string): string {
  return `${API_BASE}${path}`;
}

export class ApiError extends Error {
  status: number;

  constructor(message: string, status: number) {
    super(message);
    this.name = "ApiError";
    this.status = status;
  }
}

function validationMessage(detail: unknown): string {
  if (typeof detail === "string") return detail;
  if (Array.isArray(detail)) {
    return detail
      .map((d: { loc?: unknown[]; msg?: string }) => {
        const loc = Array.isArray(d.loc)
          ? d.loc.filter((x) => x !== "body").join(".")
          : "";
        return (loc ? `${loc}: ` : "") + (d.msg || "Invalid value");
      })
      .join("; ");
  }
  return "Invalid preferences.";
}

export async function fetchHealth(): Promise<HealthResponse> {
  const response = await fetch(apiUrl("/health"));
  if (!response.ok) throw new Error("health failed");
  return response.json() as Promise<HealthResponse>;
}

export async function fetchMeta(): Promise<MetaResponse> {
  const response = await fetch(apiUrl("/api/meta"));
  if (!response.ok) throw new Error("meta failed");
  return response.json() as Promise<MetaResponse>;
}

export async function recommend(
  preferences: UserPreferences,
): Promise<RecommendationResult> {
  const response = await fetch(apiUrl("/api/recommend"), {
    method: "POST",
    headers: {
      "Content-Type": "application/json",
      Accept: "application/json",
    },
    body: JSON.stringify(preferences),
  });

  const body = (await response.json()) as RecommendationResult & {
    detail?: unknown;
  };

  if (!response.ok) {
    throw new ApiError(validationMessage(body.detail), response.status);
  }

  return body;
}
