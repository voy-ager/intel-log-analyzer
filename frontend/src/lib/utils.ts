import { clsx, type ClassValue } from "clsx";
import { twMerge } from "tailwind-merge";

export function cn(...inputs: ClassValue[]) {
  return twMerge(clsx(inputs));
}

export function severityClass(severity: string) {
  const map: Record<string, string> = {
    critical: "severity-critical",
    high: "severity-high",
    medium: "severity-medium",
    low: "severity-low",
  };
  return map[severity.toLowerCase()] || "severity-medium";
}

export function confidenceColor(label: string) {
  if (label === "High") return "#34d399";
  if (label === "Medium") return "#fbbf24";
  return "#f87171";
}

export function formatDate(iso: string) {
  return new Date(iso).toLocaleString("en-US", {
    month: "short", day: "numeric",
    hour: "2-digit", minute: "2-digit",
  });
}