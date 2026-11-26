// PlantDoc AI — Utility Functions

import { clsx, type ClassValue } from 'clsx';

export function cn(...inputs: ClassValue[]) {
  return clsx(inputs);
}

export function formatConfidence(value: number | null | undefined): string {
  if (value == null) return '—';
  return `${(value * 100).toFixed(1)}%`;
}

export function formatPercentage(value: number | null | undefined): string {
  if (value == null) return '—';
  return `${value.toFixed(1)}%`;
}

export function formatSeparationMargin(
  gap: number | null | undefined,
  primary?: number | null,
  secondary?: number | null
): string {
  let val = gap;
  if (val == null && primary != null && secondary != null) {
    val = primary - secondary;
  }
  if (val == null) return '—';
  // If val is stored as a decimal <= 1.0 (e.g. 0.148), scale to percentage points (14.8).
  // If val is already in percentage points (e.g. 14.8), use directly.
  const points = Math.abs(val) <= 1.0 ? Math.abs(val) * 100 : Math.abs(val);
  return `${points.toFixed(1)} percentage points`;
}

export function formatDiagnosisId(num: number): string {
  return `PD-${String(num).padStart(6, '0')}`;
}

export function formatDate(iso: string): string {
  return new Date(iso).toLocaleDateString('en-US', {
    year: 'numeric',
    month: 'short',
    day: 'numeric',
  });
}

export function formatDateTime(iso: string): string {
  return new Date(iso).toLocaleString('en-US', {
    year: 'numeric',
    month: 'short',
    day: 'numeric',
    hour: '2-digit',
    minute: '2-digit',
  });
}

export function severityLabel(category: string | null | undefined): string {
  if (!category) return '—';
  const labels: Record<string, string> = {
    healthy_very_mild: 'Healthy',
    mild: 'Mild',
    moderate: 'Moderate',
    severe: 'Severe',
  };
  return labels[category] ?? category;
}

export function severityClass(category: string | null | undefined): string {
  if (!category) return '';
  const classes: Record<string, string> = {
    healthy_very_mild: 'severity-healthy',
    mild: 'severity-mild',
    moderate: 'severity-moderate',
    severe: 'severity-severe',
  };
  return classes[category] ?? '';
}

export function getArtifactUrl(fileUrl: string): string {
  if (!fileUrl) return '';
  // Handle absolute URLs
  if (fileUrl.startsWith('http://') || fileUrl.startsWith('https://')) {
    return fileUrl;
  }
  // Use configured backend base URL in production if present
  const apiUrl = (import.meta as any).env?.VITE_API_BASE_URL || (import.meta as any).env?.VITE_API_URL;
  if (apiUrl) {
    const cleanBase = apiUrl.replace(/\/+$/, '');
    const cleanPath = fileUrl.startsWith('/') ? fileUrl : `/${fileUrl}`;
    return `${cleanBase}${cleanPath}`;
  }
  return fileUrl;
}
