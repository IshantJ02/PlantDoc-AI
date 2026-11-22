// PlantDoc AI — Dashboard

import { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import { Plus, ArrowRight, AlertTriangle } from 'lucide-react';
import { diagnosisApi } from '../lib/api';
import { formatDiagnosisId, formatDate, severityLabel, severityClass } from '../lib/utils';
import { useAuth } from '../features/auth/AuthProvider';
import type { DashboardStats } from '../types';

export default function Dashboard() {
  const { user } = useAuth();
  const [stats, setStats] = useState<DashboardStats | null>(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    diagnosisApi.dashboardStats()
      .then(setStats)
      .catch(() => {})
      .finally(() => setLoading(false));
  }, []);

  if (loading) {
    return (
      <div className="p-8">
        <div className="animate-pulse-subtle text-sm text-[var(--color-text-tertiary)]">Loading dashboard...</div>
      </div>
    );
  }

  return (
    <div className="p-8 max-w-5xl">
      {/* Header */}
      <div className="mb-10">
        <p className="label-technical mb-2">Overview</p>
        <h1 className="heading-editorial text-3xl mb-2">
          Good {new Date().getHours() < 12 ? 'morning' : new Date().getHours() < 17 ? 'afternoon' : 'evening'}, {user?.full_name || user?.username}
        </h1>
        {stats && !stats.is_production_model && (
          <div className="mt-3 flex items-center gap-2 text-xs text-[var(--color-amber)] bg-[var(--color-amber-light)] px-3 py-2 rounded-md w-fit">
            <AlertTriangle size={14} />
            <span>Development model provider active. Predictions are simulated.</span>
          </div>
        )}
      </div>

      {/* New Diagnosis CTA */}
      <Link
        to="/app/diagnose"
        className="flex items-center justify-between p-6 surface-elevated mb-10 group hover:border-[var(--color-botanical)] transition-colors"
      >
        <div className="flex items-center gap-4">
          <div className="w-12 h-12 rounded-lg bg-[var(--color-botanical-light)] flex items-center justify-center">
            <Plus size={22} className="text-[var(--color-botanical)]" />
          </div>
          <div>
            <h2 className="font-semibold text-[var(--color-text-primary)]">New Diagnosis</h2>
            <p className="text-sm text-[var(--color-text-secondary)]">Upload a leaf image to begin analysis</p>
          </div>
        </div>
        <ArrowRight size={20} className="text-[var(--color-text-tertiary)] group-hover:text-[var(--color-botanical)] transition-colors" />
      </Link>

      {/* Stats */}
      {stats && (
        <>
          <div className="grid grid-cols-2 md:grid-cols-4 gap-px bg-[var(--color-border)] border border-[var(--color-border)] rounded-lg overflow-hidden mb-10">
            {[
              { label: 'Total Diagnoses', value: stats.total_diagnoses },
              { label: 'Healthy', value: stats.healthy_count },
              { label: 'Diseased', value: stats.diseased_count },
              { label: 'Supported Crops', value: stats.supported_crops },
            ].map(({ label, value }) => (
              <div key={label} className="bg-[var(--color-bg-surface)] p-5">
                <p className="label-technical text-[10px] mb-2">{label}</p>
                <p className="font-mono text-2xl font-semibold text-[var(--color-text-primary)]">{value}</p>
              </div>
            ))}
          </div>

          {/* Recent diagnoses */}
          <div className="mb-6">
            <div className="flex items-center justify-between mb-4">
              <p className="label-technical">Recent Diagnoses</p>
              <Link to="/app/history" className="text-xs text-[var(--color-text-secondary)] hover:text-[var(--color-text-primary)]">
                View all
              </Link>
            </div>

            {stats.recent_diagnoses.length === 0 ? (
              <div className="surface p-8 text-center">
                <p className="text-sm text-[var(--color-text-secondary)] mb-1">No diagnoses yet</p>
                <p className="text-xs text-[var(--color-text-tertiary)]">Your diagnostic history will appear here.</p>
              </div>
            ) : (
              <div className="border border-[var(--color-border)] rounded-lg overflow-hidden">
                <table className="w-full text-sm">
                  <thead>
                    <tr className="bg-[var(--color-bg-secondary)] text-left">
                      <th className="px-4 py-2.5 label-technical text-[10px] font-medium">ID</th>
                      <th className="px-4 py-2.5 label-technical text-[10px] font-medium">Crop</th>
                      <th className="px-4 py-2.5 label-technical text-[10px] font-medium">Disease</th>
                      <th className="px-4 py-2.5 label-technical text-[10px] font-medium">Severity</th>
                      <th className="px-4 py-2.5 label-technical text-[10px] font-medium">Date</th>
                    </tr>
                  </thead>
                  <tbody>
                    {stats.recent_diagnoses.map((d) => (
                      <tr key={d.id} className="border-t border-[var(--color-border)] hover:bg-[var(--color-bg-secondary)]/50">
                        <td className="px-4 py-3">
                          <Link to={`/app/diagnosis/${d.id}`} className="font-mono text-xs text-[var(--color-botanical)] hover:underline">
                            {formatDiagnosisId(d.diagnosis_number)}
                          </Link>
                        </td>
                        <td className="px-4 py-3 text-[var(--color-text-primary)]">{d.crop_name || '—'}</td>
                        <td className="px-4 py-3 text-[var(--color-text-primary)]">{d.disease_name || '—'}</td>
                        <td className="px-4 py-3">
                          <span className={`inline-block px-2 py-0.5 rounded text-xs font-medium ${severityClass(d.severity_category)}`}>
                            {severityLabel(d.severity_category)}
                          </span>
                        </td>
                        <td className="px-4 py-3 text-xs text-[var(--color-text-secondary)]">
                          {formatDate(d.created_at)}
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            )}
          </div>
        </>
      )}
    </div>
  );
}
