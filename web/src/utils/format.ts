import type { BudgetBand } from "../api/types";

export function formatCost(cost: number | null | undefined): string {
  if (cost === null || cost === undefined) return "n/a";
  return `₹${Number(cost).toLocaleString("en-IN")} for two`;
}

export function formatRating(rating: number | null | undefined): string {
  if (rating === null || rating === undefined) return "n/a";
  return Number(rating).toFixed(1);
}

export function budgetLabel(band: BudgetBand | null | undefined): string | null {
  if (!band) return null;
  const map: Record<BudgetBand, string> = {
    low: "Low",
    medium: "Medium",
    high: "High",
  };
  return map[band] || band;
}
