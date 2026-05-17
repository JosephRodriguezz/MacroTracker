import type { SourceType } from "@satx-calorie/shared";

const sourceTypeLabels: Record<SourceType, string> = {
  verified_official: "Verified official",
  scraped_official: "Scraped official",
  estimated: "Estimated",
  user_submitted: "User submitted",
  unknown: "Unknown",
};

export function formatConfidence(value: number | string): string {
  const numericValue = Number(value);
  if (Number.isNaN(numericValue)) {
    return "Unknown";
  }
  return `${Math.round(numericValue * 100)}%`;
}

export function formatSourceType(sourceType: SourceType): string {
  return sourceTypeLabels[sourceType];
}

export function formatAmount(value: number | string | null, unit = ""): string {
  if (value === null) {
    return "Not available";
  }
  const numericValue = Number(value);
  if (Number.isNaN(numericValue)) {
    return "Not available";
  }
  return `${numericValue.toLocaleString(undefined, { maximumFractionDigits: 1 })}${unit}`;
}

export function formatCalories(value: number | null): string {
  if (value === null) {
    return "Not available";
  }
  return `${value.toLocaleString()} cal`;
}

export function sourceBadgeClass(sourceType: SourceType, isEstimated?: boolean | null): string {
  if (isEstimated || sourceType === "estimated") {
    return "border-amber-300 bg-amber-50 text-amber-900";
  }
  if (sourceType === "verified_official") {
    return "border-emerald-300 bg-emerald-50 text-emerald-900";
  }
  return "border-slate-300 bg-slate-100 text-slate-800";
}
