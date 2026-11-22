// PlantDoc AI — Admin Overview Page

import { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import { adminApi } from '../../lib/api';
import type { AdminStats, ModelPerformance } from '../../types';

export default function AdminOverview() {
  const [stats, setStats] = useState<AdminStats | null>(null);
  const [model, setModel] = useState<ModelPerformance | null>(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    Promise.all([adminApi.stats(), adminApi.modelPerformance()])
      .then(([s, m]) => { setStats(s); setModel(m); })
      .catch(() => {})
      .finally(() => setLoading(false));
  }, []);

  if (loading) return <div className="p-8 text-sm text-[var(--color-text-tertiary)] animate-pulse-subtle">Loading admin data...</div>;
  if (!stats) return <div className="p-8 text-sm text-[var(--color-text-secondary)]">Failed to load admin statistics.</div>;

  return (
    <div className="p-8 max-w-5xl">
      <p className="label-technical mb-2">Administration</p>
      <h1 className="heading-editorial text-3xl mb-8">System overview</h1>

      {/* Stats grid */}
      <div className="grid grid-cols-2 md:grid-cols-4 gap-px bg-[var(--color-border)] border border-[var(--color-border)] rounded-lg overflow-hidden mb-8">
        {[
          { label: 'Total Users', value: stats.total_users },
          { label: 'Total Diagnoses', value: stats.total_diagnoses },
          { label: 'Today', value: stats.diagnoses_today },
          { label: 'This Week', value: stats.diagnoses_this_week },
          { label: 'Healthy', value: stats.total_healthy },
          { label: 'Diseased', value: stats.total_diseased },
          { label: 'Feedback', value: stats.total_feedback },
          { label: 'Correct Feedback', value: stats.feedback_correct },
        ].map(({ label, value }) => (
          <div key={label} className="bg-[var(--color-bg-surface)] p-4">
            <p className="label-technical text-[10px] mb-1.5">{label}</p>
            <p className="font-mono text-xl font-semibold">{value}</p>
          </div>
        ))}
      </div>

      {/* Key info */}
      <div className="grid grid-cols-1 md:grid-cols-2 gap-6 mb-8">
        <div className="surface p-5">
          <p className="label-technical text-[10px] mb-2">Most Diagnosed Crop</p>
          <p className="text-lg font-medium">{stats.most_diagnosed_crop || '—'}</p>
        </div>
        <div className="surface p-5">
          <p className="label-technical text-[10px] mb-2">Most Common Disease</p>
          <p className="text-lg font-medium">{stats.most_common_disease || '—'}</p>
        </div>
      </div>

      {/* Model performance */}
      <div className="surface p-5 mb-8">
        <p className="label-technical text-[10px] mb-4">Model Performance</p>
        {model && model.evaluation_available ? (
          <div className="grid grid-cols-2 md:grid-cols-4 gap-4">
            {[
              { label: 'Accuracy', value: model.accuracy },
              { label: 'Precision', value: model.precision_score },
              { label: 'Recall', value: model.recall },
              { label: 'F1 Score', value: model.f1 },
            ].map(({ label, value }) => (
              <div key={label}>
                <p className="text-xs text-[var(--color-text-tertiary)] mb-1">{label}</p>
                <p className="font-mono text-lg font-semibold">
                  {value != null ? `${(value * 100).toFixed(1)}%` : '—'}
                </p>
              </div>
            ))}
          </div>
        ) : (
          <div className="text-center py-6">
            <p className="text-sm text-[var(--color-text-secondary)]">Evaluation not available</p>
            <p className="text-xs text-[var(--color-text-tertiary)] mt-1">
              Model evaluation metrics will appear here once training and evaluation are completed.
            </p>
          </div>
        )}
        <div className="mt-4 pt-4 border-t border-[var(--color-border)] flex gap-6 text-xs text-[var(--color-text-tertiary)]">
          <span>Provider: <span className="font-mono">{stats.active_model_provider}</span></span>
          {model && <span>Version: <span className="font-mono">{model.version}</span></span>}
          {model?.architecture && <span>Architecture: <span className="font-mono">{model.architecture}</span></span>}
        </div>
      </div>

      {/* Quick links */}
      <div className="flex flex-wrap gap-3">
        <Link to="/app/admin/users" className="btn btn-secondary btn-sm">Manage Users</Link>
        <Link to="/app/admin/feedback" className="btn btn-secondary btn-sm">Review Feedback</Link>
        <Link to="/app/admin/diagnoses" className="btn btn-secondary btn-sm">All Diagnoses</Link>
      </div>
    </div>
  );
}
